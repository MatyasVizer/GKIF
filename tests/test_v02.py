import json, tempfile, subprocess, sys, unittest, urllib.request, urllib.error, time
from pathlib import Path
from contextlib import closing
from examples.make_demo import generate
from gkif.index import build
from gkif.engine import Engine
from gkif.common import Invalid,read_json,atomic_json
from gkif.review import export_overlay
from gkif.studio import graph,run_graph,detail,run_list
from gkif.audit import verify

ROOT=Path(__file__).resolve().parents[1]
class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.kb,self.overlay,self.manifest,self.cases=generate(self.root,1,1);self.state=self.root/'state'
    def tearDown(self):self.tmp.cleanup()
    def build(self,reviewed=False,**kw):return build(self.kb,self.state,self.overlay if reviewed else None,self.manifest if reviewed else None,**kw)
    def seed(self,e):return e.candidates('INC-10001',kind='incident')['matches'][0]['id']
    def test_auto_discovery_without_overlay(self):
        r=self.build();self.assertGreater(r['discovery']['edges'],0);self.assertEqual(r['typed_edges'],0)
        with closing(Engine(self.state)) as e:
            self.assertEqual(e.catalog()['candidate_schema']['AFFECTS'],['incident','service']);self.assertEqual(len(e.candidates('INC-10001',kind='incident')['matches']),1)
            result=e.trace('incident_lineage',self.seed(e));self.assertEqual(result['status'],'NAVIGATION_ONLY');self.assertTrue(all(v['status']=='CANDIDATE_PATH_FOUND' for v in result['routes'].values()));self.assertTrue(e.replay(result['run_id'])['replay_matches'])
            self.assertEqual(e.submit(result['run_id'],[])['status'],'REJECTED')
            self.assertFalse(e.status()['contracts'])
    def test_candidate_walk_replay(self):
        self.build()
        with closing(Engine(self.state)) as e:
            result=e.explore(self.seed(e),depth=4);self.assertTrue(result['edges']);self.assertTrue(e.replay(result['run_id'])['replay_matches']);self.assertEqual(result['status'],'NAVIGATION_ONLY')
    def test_hybrid_rescue_is_not_graph_completion(self):
        p=self.kb/'original/services/Z00001.md';p.write_text(p.read_text().replace('Service Z00001 is deployed as release Z00001.','The active release for service Z00001 is Z00001.'),encoding='utf-8');self.build()
        with closing(Engine(self.state)) as e:
            r=e.assist('Investigate INC-10001');self.assertEqual(r['status'],'NAVIGATION_ONLY');self.assertFalse(r['candidate_routes_complete']);self.assertTrue(r['fallback_hits']);self.assertTrue(e.replay(r['run_id'])['replay_matches']);self.assertEqual(e.submit(r['run_id'],[])['status'],'REJECTED')
            self.assertTrue(run_graph(e,r['run_id'])['nodes'])
    def test_arbitrary_text_assist_no_false_seed(self):
        self.build()
        with closing(Engine(self.state)) as e:
            r=e.assist('conditional retries');self.assertIsNone(r['resolved_seed']);self.assertTrue(r['fallback_hits']);self.assertEqual(r['status'],'NAVIGATION_ONLY');self.assertTrue(run_graph(e,r['run_id'])['nodes'])
    def test_candidate_budget(self):
        self.build()
        with closing(Engine(self.state)) as e:
            r=e.trace('incident_lineage',self.seed(e),max_expansions=1);self.assertTrue(any(v['truncated'] for v in r['routes'].values()));self.assertEqual(r['status'],'NAVIGATION_ONLY')
    def test_arbitrary_markdown_and_wikilink(self):
        (self.kb/'A.md').write_text('# Knowledge taxonomy\n[[B]]\nhttps://jira.example/browse/ABC-123?token=redacted\n',encoding='utf-8');(self.kb/'B.md').write_text('# Business notes\n',encoding='utf-8');self.build()
        with closing(Engine(self.state)) as e:
            g=e.explore('doc:A.md');self.assertTrue(any(x['predicate']=='WIKI_LINK' and x['dst']=='doc:B.md' for x in g['edges']));labels=[r[0] for r in e.db.execute("SELECT label FROM candidate_nodes WHERE kind='external_reference'")];self.assertTrue(labels);self.assertFalse(any('token=' in s for s in labels))
    def test_negated_quoted_and_code_not_positive(self):
        (self.kb/'negative.md').write_text('# Incident summary\nService BAD1 does not depend on service BAD2.\n> Service BAD1 depends on service BAD2.\n```text\nService BAD1 depends on service BAD2.\n```\n    Service BAD1 depends on service BAD2.\n',encoding='utf-8');self.build()
        with closing(Engine(self.state)) as e:
            self.assertFalse(e.candidates('BAD1',kind='service')['matches']);self.assertFalse(e.candidates('summary',kind='incident')['matches'])
    def test_ambiguity_no_fuzzy_identity_merge(self):
        (self.kb/'names.md').write_text('service: Alpha-1\nservice: alpha-1\n',encoding='utf-8');self.build()
        with closing(Engine(self.state)) as e:
            self.assertTrue(e.candidates('alpha-1',kind='service')['ambiguous']);self.assertEqual(len(e.candidates('alpha-1',kind='service')['matches']),2)
    def test_discovery_progress_preview(self):
        history=[];self.build(progress=lambda *p:history.append(p));self.assertEqual(history[0][0],'acquiring');self.assertEqual(history[-1][0],'published');self.assertTrue(any(p[0]=='discovering' and p[3]['nodes'] for p in history))
    def test_review_proposal_anchor_and_no_promotion(self):
        self.build(True)
        with closing(Engine(self.state)) as e:
            hit=e.search('idempotent')["hits"][0];ev=e.evidence(hit['id']);quote=ev['body'].strip().splitlines()[-1];status=e.status()
            p=e.propose(hit['id'],quote,'service','Z00001','RETRY_POLICY','control','conditional retries');self.assertEqual(p['status'],'UNREVIEWED');self.assertEqual(e.status(),status);self.assertEqual(e.proposals()['proposals'][0]['proposal_id'],p['proposal_id'])
            with self.assertRaises(Invalid):e.propose(hit['id'],'fabricated quote','service','Z00001','RETRY_POLICY','control','conditional retries')
            with self.assertRaises(Invalid):e.propose(hit['id'],quote,'service','Z00001','AFFECTS','control','wrong')
    def test_review_export_explicit_and_original_only(self):
        self.build(True)
        with closing(Engine(self.state)) as e:
            r=e.db.execute("SELECT id FROM candidate_edges WHERE predicate='AFFECTS'").fetchone()[0]
            base={'source_classes':[{'glob':'original/*','class':'original'},{'glob':'derived/*','class':'derived'}]}
            plan={'snapshot':e.snapshot,'reviewer':'test reviewer','decisions':[{'kind':'candidate','id':r,'decision':'accept','src_id':'incident:INC-10001','dst_id':'service:Z00001','valid_from':'2026-01-01','recorded_at':'2026-03-01'}]}
            overlay=export_overlay(e,base,plan);self.assertEqual(len(overlay['relationships']),1);self.assertEqual(e.status()['typed_edges'],6);self.assertNotIn('relationships',base)
            with self.assertRaises(Invalid):export_overlay(e,{},plan)
            plan['decisions'][0]['decision']='reject'
            with self.assertRaises(Invalid):export_overlay(e,base,plan)
    def test_snapshot_diff_and_quality(self):
        old=self.build()['snapshot'];(self.kb/'New.md').write_text('# New subject\n',encoding='utf-8');self.build()
        with closing(Engine(self.state)) as e:
            q=e.quality();self.assertEqual(q['source_classes']['unknown'],e.status()['documents']);self.assertEqual(q['candidate_anchors_missing'],0);self.assertEqual(e.compare(old)['added'],1)
    def test_qualifier_screen(self):
        self.build(True)
        with closing(Engine(self.state)) as e:
            a=e.db.execute("SELECT id FROM passages WHERE doc_id='doc:original/runbooks/Z00001.md' AND body LIKE '%idempotent%'").fetchone()[0];b=e.db.execute("SELECT id FROM passages WHERE doc_id='doc:derived/incident-summary.md'").fetchone()[0];r=e.compare_passages(a,b);self.assertEqual(r['status'],'REVIEW_REQUIRED');self.assertTrue(r['missing_literal_tokens']['qualifiers'])
    def test_writer_lock(self):
        self.state.mkdir();(self.state/'index.lock').write_text('123')
        with self.assertRaises(Invalid):self.build()
        self.assertTrue((self.state/'index.lock').exists())
    def test_graph_three_layers(self):
        self.build(True)
        with closing(Engine(self.state)) as e:
            run=e.investigate('incident_triage','incident:INC-10001','2026-06-01')
            for g in [graph(e,'domain'),graph(e,'evidence'),run_graph(e,run['run_id'])]:
                ids={x['id'] for x in g['nodes']};self.assertTrue(g['edges']);self.assertTrue(all(x['src'] in ids and x['dst'] in ids for x in g['edges']))
            self.assertTrue(any(x['kind']=='assertion' for x in graph(e,'evidence')['nodes']));edge=graph(e,'domain',basis='candidate')['edges'][0];self.assertIn('evidence',detail(e,edge['id']));self.assertTrue(run_list(self.state))
            self.assertEqual(graph(e,'domain',query='not_a_real_term')['nodes'],[])
    def test_http_server_real_loopback(self):
        self.build(True)
        p=subprocess.Popen([sys.executable,'-m','gkif','studio','--state',str(self.state),'--port','0','--no-browser'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=ROOT)
        try:
            url=p.stdout.readline().strip().split('GKIF Studio: ',1)[1];base,token=url.split('#token=');p.stdout.readline()
            def get(path,authorized=True,origin=None):
                headers={'X-GKIF-Token':token} if authorized else {}
                if origin:headers['Origin']=origin
                with urllib.request.urlopen(urllib.request.Request(base+path,headers=headers),timeout=5) as res:return res.read()
            self.assertIn(b'GKIF Studio',get('',False));self.assertIn(b'use strict',get('app.js',False))
            for endpoint in ('status','catalog','graph?layer=evidence','quality','proposals','snapshots','activity'):
                self.assertIsNotNone(json.loads(get('api/'+endpoint)))
            with self.assertRaises(urllib.error.HTTPError) as err:get('api/status',False)
            self.assertEqual(err.exception.code,403)
            with self.assertRaises(urllib.error.HTTPError) as err:get('api/status',True,'https://untrusted.example')
            self.assertEqual(err.exception.code,403)
        finally:p.terminate();p.wait(timeout=5);p.stdout.close();p.stderr.close()

class ContractsV2(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.kb,self.overlay,self.manifest,_=generate(self.root,1,0);self.state=self.root/'state'
    def tearDown(self):self.tmp.cleanup()
    def run_contract(self,change):
        cfg=read_json(self.overlay);change(cfg);atomic_json(self.overlay,cfg);build(self.kb,self.state,self.overlay,self.manifest)
        with closing(Engine(self.state)) as e:return e.investigate('incident_triage','incident:INC-10001','2026-06-01')
    def test_all_observed(self):
        def change(c):
            route=c['contracts']['incident_triage']['routes'];route['change_lineage']={'hops':route['change_lineage'],'cardinality':'all_observed'}
            r=dict(c['relationships'][3]);r['reviewer']='other declaration';c['relationships'].append(r)
        r=self.run_contract(change);self.assertEqual(r['routes']['change_lineage']['complete_paths_found'],2);self.assertEqual(r['status'],'READY_FOR_HUMAN_REVIEW')
    def test_at_least_does_not_count_duplicate_reviewer(self):
        def change(c):
            route=c['contracts']['incident_triage']['routes'];route['change_lineage']={'hops':route['change_lineage'],'cardinality':'at_least','min_paths':2}
            r=dict(c['relationships'][3]);r['reviewer']='other declaration';c['relationships'].append(r)
        r=self.run_contract(change);self.assertEqual(r['routes']['change_lineage']['complete_paths_found'],2);self.assertEqual(r['routes']['change_lineage']['distinct_entity_sequences'],1);self.assertEqual(r['status'],'INCONCLUSIVE')
    def test_at_least_not_enough(self):
        def change(c):
            route=c['contracts']['incident_triage']['routes'];route['change_lineage']={'hops':route['change_lineage'],'cardinality':'at_least','min_paths':2}
        r=self.run_contract(change);self.assertEqual(r['status'],'INCONCLUSIVE')
    def test_binding_and_countercheck_ack(self):
        def change(c):
            c['contracts']['incident_triage']['bindings']=[{'left_route':'change_lineage','left_hop':1,'right_route':'runbook_evidence','right_hop':1}]
            c['contracts']['incident_triage']['checks']=[{'id':'alternative','query':'root cause','limit':30}]
        r=self.run_contract(change);self.assertEqual(r['status'],'READY_FOR_HUMAN_REVIEW');self.assertTrue(r['checks'][0]['passage_ids'])
        with closing(Engine(self.state)) as e:
            findings=[{'edge_id':x['id'],'quote':x['quote']} for x in r['edges']]
            self.assertEqual(e.submit(r['run_id'],findings)['status'],'REJECTED');self.assertEqual(e.submit(r['run_id'],findings,checked_passages=r['checks'][0]['passage_ids'])['status'],'STRUCTURALLY_VALID_FOR_HUMAN_REVIEW')
    def test_check_result_truncation(self):
        r=self.run_contract(lambda c:c['contracts']['incident_triage'].update(checks=[{'id':'alternative','query':'service','limit':1}]))
        self.assertIn('check_result_limit_exhausted:alternative',r['blockers']);self.assertEqual(r['status'],'INCONCLUSIVE')
    def test_invalid_binding_rejected(self):
        with self.assertRaises(Invalid):self.run_contract(lambda c:c['contracts']['incident_triage'].update(bindings=[{'left_route':'change_lineage','left_hop':2,'right_route':'runbook_evidence','right_hop':1}]))
