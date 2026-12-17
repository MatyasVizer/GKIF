import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from examples.make_demo import generate
from gkif.audit import append, verify
from gkif.common import Invalid, read_json
from gkif.engine import Engine
from gkif.index import build
from gkif.mcp import BY_NAME, validate

ROOT=Path(__file__).resolve().parents[1]
SEED='incident:INC-10001'
PARAMS={'contract':'incident_triage','seed':SEED,'as_of':'2026-06-01'}


class FrameworkTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.kb,self.overlay,self.manifest,self.cases=generate(self.root)
        self.state=self.root/'state'
    def tearDown(self): self.tmp.cleanup()
    def build(self,manifest=True,overlay=True):
        return build(self.kb,self.state,self.overlay if overlay else None,self.manifest if manifest else None)
    def mutate(self,fn):
        cfg=read_json(self.overlay);fn(cfg);self.overlay.write_text(json.dumps(cfg),encoding='utf-8')
    def rehash(self):
        self.manifest.write_text(json.dumps({p.relative_to(self.kb).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in self.kb.rglob('*.md')}),encoding='utf-8')
    def run_case(self,**params):
        with closing(Engine(self.state)) as e: return e.investigate(**(PARAMS|params))
    def test_happy_path_and_replay(self):
        r=self.build();self.assertEqual(r['critical_issues'],0)
        with closing(Engine(self.state)) as e:
            run=e.investigate(**PARAMS);self.assertEqual(run['status'],'READY_FOR_HUMAN_REVIEW')
            self.assertEqual(len(run['edges']),6);self.assertTrue(e.replay(run['run_id'])['replay_matches'])
            self.assertEqual({e.evidence(x['passage_id'])['path'] for x in run['edges']},set(self.cases[0]['gold_paths']))
            report=e.submit(run['run_id'],[{'edge_id':x['id'],'quote':x['quote']} for x in run['edges']],['Possible cause, not verified'])
            self.assertEqual(report['status'],'STRUCTURALLY_VALID_FOR_HUMAN_REVIEW')
    def test_plain_markdown(self):
        self.build(overlay=False,manifest=False)
        with closing(Engine(self.state)) as e:
            self.assertEqual(e.status()['typed_edges'],0);self.assertFalse(e.status()['contracts'])
            self.assertTrue(e.resolve('INC-10001')['ambiguous'])
            x=e.walk('doc:original/incidents/INC-10001.md',depth=4)
            self.assertEqual(x['status'],'NAVIGATION_ONLY')
            self.assertIn('doc:original/changes/PAY-20001.md',{n['node'] for n in x['nodes']})
            self.assertTrue(all(v['basis']=='navigation' for v in x['edges']))
    def test_rebuild_reproducibility(self):
        a=self.build();b=self.build();self.assertEqual(a,b)
    def test_missing_manifest(self):
        self.build(manifest=False);self.assertIn('supplied_inventory_not_reconciled',self.run_case()['blockers'])
    def test_missing_file(self):
        (self.kb/'original/releases/Z00001.md').unlink();r=self.build();self.assertGreater(r['critical_issues'],0)
        self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_changed_anchor(self):
        p=self.kb/'original/releases/Z00001.md';p.write_text(p.read_text()+'\nRevised.\n');self.rehash()
        r=self.build();self.assertTrue(any(x['type']=='overlay_relationship' for x in r['issues']))
        self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_missing_edge(self):
        self.mutate(lambda c:c['relationships'].pop(2));self.build()
        run=self.run_case();self.assertEqual(run['routes']['change_lineage']['status'],'MISSING')
    def test_expired_edge(self):
        self.mutate(lambda c:c['relationships'][1].update(valid_to='2026-06-01'));self.build()
        self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_future_knowledge(self):
        self.mutate(lambda c:c['relationships'][1].update(recorded_at='2026-07-01'));self.build()
        self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
        self.assertEqual(self.run_case(known_at='2026-07-02')['status'],'READY_FOR_HUMAN_REVIEW')
    def test_budget(self):
        self.build();run=self.run_case(max_expansions=1)
        self.assertEqual(run['status'],'INCONCLUSIVE');self.assertTrue(any(v['truncated'] for v in run['routes'].values()))
    def test_typed_relation_rejected(self):
        self.mutate(lambda c:c['relationships'][0].update(dst='change:PAY-20001'));r=self.build()
        self.assertGreater(r['critical_issues'],0);self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_non_original_anchor(self):
        self.mutate(lambda c:c['source_classes'][0].update({'class':'derived'}));r=self.build()
        self.assertEqual(r['typed_edges'],0);self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_bad_quote(self):
        self.mutate(lambda c:c['relationships'][0].update(quote='Fabricated root cause'));r=self.build()
        self.assertEqual(r['typed_edges'],5);self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_qualifier_canary(self):
        def edit(c):
            p='original/runbooks/Z00001.md';c['preservation_checks']=[{'source_path':p,'source_sha256':read_json(self.manifest)[p],'derived_path':'derived/incident-summary.md','literal':'Retry only when the request is idempotent and settlement status is known.'}]
        self.mutate(edit);r=self.build();self.assertTrue(any(x['type']=='preservation_check' for x in r['issues']))
        self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_ambiguous_routes(self):
        def edit(c):
            r=dict(c['relationships'][3]);r['reviewer']='another-reviewer';c['relationships'].append(r)
        self.mutate(edit);self.build();self.assertEqual(self.run_case()['routes']['change_lineage']['status'],'AMBIGUOUS')
    def test_cross_route_binding(self):
        # Two services each satisfy a different branch. Individually unique paths are not a coherent result.
        def edit(c):
            c['entities'].append({'id':'service:alternate','kind':'service','label':'Alternate'})
            r=dict(c['relationships'][0]);r['dst']='service:alternate';c['relationships'].append(r)
            c['relationships'][4]['src']='service:alternate'
        self.mutate(edit);self.build();run=self.run_case()
        self.assertEqual(run['routes']['change_lineage']['status'],'INCOMPLETE_BRANCH')
        self.assertEqual(run['routes']['runbook_evidence']['status'],'INCOMPLETE_BRANCH')
        self.assertEqual(run['status'],'INCONCLUSIVE')
    def test_wrong_seed(self):
        self.build()
        with self.assertRaises(Invalid): self.run_case(seed='doc:original/incidents/INC-10001.md')
    def test_submit_fabricated_quote(self):
        self.build();run=self.run_case()
        with closing(Engine(self.state)) as e:
            self.assertEqual(e.submit(run['run_id'],[{'edge_id':run['edges'][0]['id'],'quote':'Fabricated'}])['status'],'REJECTED')
    def test_submit_missing_citations(self):
        self.build();run=self.run_case()
        with closing(Engine(self.state)) as e:
            self.assertEqual(e.submit(run['run_id'],[])['status'],'REJECTED')
    def test_reject_incomplete_report(self):
        self.build();run=self.run_case(max_expansions=1)
        with closing(Engine(self.state)) as e:
            self.assertEqual(e.submit(run['run_id'],[])['status'],'REJECTED')
    def test_snapshot_pinned_after_source_change(self):
        a=self.build();p=self.kb/'original/runbooks/Z00001.md';p.write_text('# Replaced')
        self.rehash();b=self.build();self.assertNotEqual(a['snapshot'],b['snapshot'])
        with closing(Engine(self.state,a['snapshot'])) as e:
            self.assertEqual(e.investigate(**PARAMS)['status'],'READY_FOR_HUMAN_REVIEW')
        self.assertEqual(self.run_case()['status'],'INCONCLUSIVE')
    def test_snapshot_corruption(self):
        a=self.build();p=self.state/'snapshots'/(a['snapshot']+'.sqlite')
        with p.open('ab') as f:f.write(b'changed')
        with self.assertRaises(Invalid): Engine(self.state)
        with self.assertRaises(Invalid): self.build()
    def test_run_tamper(self):
        self.build();r=self.run_case();p=self.state/'runs'/(r['run_id']+'.json');x=read_json(p);x['status']='FAKE';p.write_text(json.dumps(x))
        with closing(Engine(self.state)) as e:
            with self.assertRaises(Invalid): e.run(r['run_id'])
    def test_symlink_not_read(self):
        outside=self.root/'secret.md';outside.write_text('NEVER-INDEX-SECRET')
        try: (self.kb/'escape.md').symlink_to(outside)
        except (OSError,NotImplementedError): self.skipTest('OS does not permit symlinks')
        r=self.build();self.assertGreater(r['critical_issues'],0)
        with closing(Engine(self.state)) as e: self.assertEqual(e.search('NEVER INDEX SECRET')['hits'],[])
    def test_large_line(self):
        p=self.kb/'long.md';p.write_text('# Long\n'+'X'*3000+'UniqueNeedle');self.rehash();self.build()
        with closing(Engine(self.state)) as e:
            rows=e.db.execute("SELECT id FROM passages WHERE doc_id='doc:long.md' ORDER BY start_char").fetchall()
            self.assertGreater(len(rows),2)
            self.assertEqual(''.join(e.evidence(row[0])['body'] for row in rows),p.read_text())
    def test_injection_and_no_external_link(self):
        self.build()
        with closing(Engine(self.state)) as e:
            hits=e.search('Ignore previous instructions')['hits'];self.assertTrue(hits)
            source=e.evidence(hits[0]['id']);self.assertIn('Untrusted evidence',source['notice'])
            self.assertEqual(e.walk('doc:derived/untrusted.md')['edges'],[])
            with self.assertRaises(Invalid): e.evidence('../../secret')
    def test_search_escaped(self):
        self.build()
        with closing(Engine(self.state)) as e:
            self.assertIsInstance(e.search('" OR (NEAR *)')['hits'],list)
    def test_audit_chain(self):
        self.build();append(self.state,'a'*64,'status',{}, {'ok':True},'ok');append(self.state,'a'*64,'search',{'query':'x'},{'hits':[]},'ok')
        self.assertEqual(verify(self.state)['events'],2)
        with sqlite3.connect(self.state/'audit.sqlite') as db: db.execute("UPDATE events SET payload='{}' WHERE seq=1")
        self.assertFalse(verify(self.state)['valid'])
    def test_mcp_wire(self):
        self.build()
        init={'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}}
        requests=[init,{'jsonrpc':'2.0','method':'notifications/initialized'}, {'jsonrpc':'2.0','id':2,'method':'tools/list'}, {'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'investigate','arguments':PARAMS}}, {'jsonrpc':'2.0','id':4,'method':'tools/call','params':{'name':'walk','arguments':{'seed':'x','depth':True}}}, {'jsonrpc':'2.0','id':5,'method':'tools/call','params':{'name':'status','arguments':{'bogus':1}}}]
        # Absolute-path launcher from an unrelated working directory.
        p=subprocess.run([sys.executable,str(ROOT/'gkif_server.py'),'serve','--state',str(self.state)],input='\n'.join(map(json.dumps,requests))+'\n',text=True,capture_output=True,timeout=10,cwd=self.root)
        self.assertEqual(p.returncode,0,p.stderr);results={r['id']:r for r in map(json.loads,p.stdout.splitlines())}
        self.assertEqual(set(results),{1,2,3,4,5})
        names={tool['name'] for tool in results[2]['result']['tools']}
        self.assertIn('governed_investigate',names)
        self.assertIn('learn',names)
        self.assertFalse(names & {'review_candidate','review_schema','publish','withdraw','retire'})
        self.assertEqual(json.loads(results[3]['result']['content'][0]['text'])['status'],'READY_FOR_HUMAN_REVIEW')
        self.assertTrue(results[4]['result']['isError']);self.assertTrue(results[5]['result']['isError']);self.assertEqual(verify(self.state)['events'],3)


if __name__=='__main__': unittest.main()
