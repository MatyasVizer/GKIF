"""Depth and fan-out stress tests with a deterministic 12-hop typed topology."""
import argparse
import hashlib
import json
import statistics
import tempfile
import time
from contextlib import closing
from pathlib import Path

from gkif.engine import Engine
from gkif.index import build


def run(chains=1000,depth=12,cases=50):
    with tempfile.TemporaryDirectory(prefix='gkif-deep-') as tmp:
        root=Path(tmp);kb=root/'kb';kb.mkdir();manifest={};entities=[];rels=[]
        def add_edge(src,dst,path):
            quote=f'{src} flows to {dst}.';raw=(f'# {src}\n\n'+quote+'\n').encode();(kb/path).write_bytes(raw);h=hashlib.sha256(raw).hexdigest();manifest[path]=h
            rels.append({'src':src,'dst':dst,'predicate':'FLOW_TO','path':path,'quote':quote,'sha256':h,'reviewer':'synthetic','valid_from':'2026-01-01','recorded_at':'2026-01-01'})
        for c in range(chains):
            nodes=[f'component:C{c:05d}-{i:02d}' for i in range(depth+1)]
            entities.extend({'id':n,'kind':'component','label':n} for n in nodes)
            for i,(a,b) in enumerate(zip(nodes,nodes[1:])): add_edge(a,b,f'{c:05d}-{i:02d}.md')
        # Add a deliberately incomplete competing branch on chain 0.
        entities.append({'id':'component:DEAD','kind':'component','label':'Dead end'})
        add_edge('component:C00000-00','component:DEAD','dead.md')
        overlay={'source_classes':[{'glob':'*.md','class':'original'}],'ontology':{'FLOW_TO':['component','component']},'entities':entities,'relationships':rels,'contracts':{'deep_trace':{'seed_kind':'component','routes':{'lineage':['FLOW_TO']*depth}}}}
        o=root/'overlay.json';m=root/'manifest.json';o.write_text(json.dumps(overlay));m.write_text(json.dumps(manifest));state=root/'state'
        start=time.perf_counter();r=build(kb,state,o,m);seconds=time.perf_counter()-start;assert r['critical_issues']==0
        times=[];accepted=0
        with closing(Engine(state)) as e:
            # Include nonzero chains only in positive cohort; branch/missing tests separate.
            n=min(cases,chains-1)
            for c in range(1,n+1):
                t=time.perf_counter();res=e.investigate('deep_trace',f'component:C{c:05d}-00','2026-06-01');times.append((time.perf_counter()-t)*1000)
                accepted+=res['status']=='READY_FOR_HUMAN_REVIEW' and len(res['edges'])==depth
            negative=e.investigate('deep_trace','component:C00000-00','2026-06-01')
            budget=e.investigate('deep_trace','component:C00001-00','2026-06-01',max_expansions=4)
        return {'documents':r['indexed_documents'],'typed_edges':r['typed_edges'],'chains':chains,'depth':depth,'positive_cases':n,'positive_cases_complete':accepted,'median_ms':round(statistics.median(times),3),'index_seconds':round(seconds,3),'incomplete_competing_branch_status':negative['routes']['lineage']['status'],'budget_limited_status':budget['status'],'note':'Synthetic disjoint chains with known typed edges; not a benchmark of Copilot or unstructured extraction.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--chains',type=int,default=1000);p.add_argument('--depth',type=int,default=12);p.add_argument('--cases',type=int,default=50);p.add_argument('--output');a=p.parse_args()
    if a.chains<2 or not 1<=a.depth<=12 or a.cases<1: p.error('chains >=2, depth 1-12, cases >=1 required')
    report=run(a.chains,a.depth,a.cases);s=json.dumps(report,indent=2);print(s)
    if a.output: Path(a.output).write_text(s+'\n')
