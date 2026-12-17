"""Synthetic retrieval ablation. No LLM calls; no production performance claim."""
import argparse
import json
import platform
import random
import statistics
import tempfile
import time
from contextlib import closing
from pathlib import Path

from examples.make_demo import generate
from gkif.engine import Engine
from gkif.index import build


def percentile(values,p):
    ordered=sorted(values);return ordered[min(len(ordered)-1,int((len(ordered)-1)*p))]


def benchmark(chains,distractors,case_count):
    with tempfile.TemporaryDirectory(prefix='gkif-bench-') as tmp:
        root=Path(tmp);kb,overlay,manifest,cases=generate(root,chains,distractors)
        state=root/'state';t=time.perf_counter();index=build(kb,state,overlay,manifest);index_time=time.perf_counter()-t
        assert index['critical_issues']==0,index
        chosen=random.Random(44).sample(cases,min(case_count,len(cases)))
        results={m:[] for m in ['lexical_top_5','lexical_top_15','explicit_link_walk','typed_contract']}
        with closing(Engine(state)) as e:
            # Gold documents derive from the generator, not the retrieval output.
            for case in chosen:
                gold=set(case['gold_paths'])
                methods=['lexical_top_5','lexical_top_15','explicit_link_walk','typed_contract']
                random.Random(44+int(case['seed'].split('-')[-1])).shuffle(methods)
                for method in methods:
                    start=time.perf_counter()
                    if method.startswith('lexical'):
                        hits=e.search(case['query'],int(method.split('_')[-1]))['hits'];paths={h['path'] for h in hits};evidence_count=len(hits)
                    elif method=='explicit_link_walk':
                        # Navigation uses a known seed and only actual relative links. Fetch passages from visited docs;
                        # one per doc in this fixture. Not a claim or date gate.
                        result=e.walk(case['incident_doc'],depth=4,max_edges=60,predicates=['LINKS_TO'])
                        nodes=[n['node'] for n in result['nodes'] if n['node'].startswith('doc:')]
                        ids=[r[0] for node in nodes for r in e.db.execute('SELECT id FROM passages WHERE doc_id=? ORDER BY start_char LIMIT 1',(node,))]
                        paths={e.evidence(i)['path'] for i in ids};evidence_count=len(ids)
                    else:
                        result=e.investigate('incident_triage',case['seed'],case['as_of']);assert result['status']=='READY_FOR_HUMAN_REVIEW'
                        ids={x['passage_id'] for x in result['edges']};paths={e.evidence(i)['path'] for i in ids};evidence_count=len(ids)
                    elapsed=(time.perf_counter()-start)*1000
                    results[method].append({'recall':len(paths&gold)/len(gold),'all_hops':gold<=paths,'precision':len(paths&gold)/len(paths) if paths else 0,'passages':evidence_count,'ms':elapsed})
        metrics={m:{'mean_evidence_recall':round(statistics.mean(x['recall'] for x in rows),4),'all_evidence_hit_rate':round(statistics.mean(x['all_hops'] for x in rows),4),'mean_document_precision':round(statistics.mean(x['precision'] for x in rows),4),'mean_passages_returned':round(statistics.mean(x['passages'] for x in rows),2),'median_ms':round(statistics.median(x['ms'] for x in rows),3),'p95_ms':round(percentile([x['ms'] for x in rows],.95),3)} for m,rows in results.items()}
        return {'chains':chains,'distractors':distractors,'documents':index['indexed_documents'],'edges':index['edges'],'typed_edges':index['typed_edges'],'cases':len(chosen),'index_seconds':round(index_time,3),'snapshot_bytes':sum(p.stat().st_size for p in (state/'snapshots').glob('*.sqlite')),'methods':metrics}


def main():
    p=argparse.ArgumentParser();p.add_argument('--chains',type=int,nargs='+',default=[50,250,1000]);p.add_argument('--cases',type=int,default=50);p.add_argument('--distractors-per-chain',type=int,default=5);p.add_argument('--output');a=p.parse_args()
    if min(a.chains)<=0 or a.cases<=0 or a.distractors_per_chain<0: p.error('Positive chains/cases and nonnegative distractors required')
    report={'benchmark':'synthetic explicit-link and reviewed-overlay retrieval ablation','python':platform.python_version(),'platform':platform.platform(),'limitations':['Synthetic templated chains; gold relationships and explicit links supplied by generator; not a blinded retrieval benchmark.','Both graph methods receive resolved seed IDs, lexical baseline receives query text; seed resolution and ontology construction costs excluded.','Index wall time includes acquisition and graph compilation; query timings exclude process startup and MCP/Copilot overhead.','Typed contract includes run persistence and evidence integrity checks. No token, model accuracy, or Copilot cost measurements.','A small gold corpus with deterministic joins is intentionally favorable to graph methods; the results establish mechanics, not real-world superiority.'],'runs':[benchmark(n,n*a.distractors_per_chain,a.cases) for n in a.chains]}
    s=json.dumps(report,indent=2);print(s)
    if a.output: Path(a.output).write_text(s+'\n',encoding='utf-8')

if __name__=='__main__':main()
