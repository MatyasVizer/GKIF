"""No-overlay auto-discovery benchmark; same text query for every method.

This synthetic generator deliberately includes controlled syntax and paraphrase
shifts. It is not a Copilot benchmark. Report coverage of gold source documents,
not answer truth. The iterative baseline follows ticket and service-like literals.
"""
import argparse,json,random,re,statistics,tempfile,time
from pathlib import Path
from contextlib import closing
from examples.make_demo import generate
from gkif.engine import Engine
from gkif.index import build
from gkif.index import KEY

SEED=re.compile(r'\bINC-\d+\b')
LITERALS=re.compile(r'\b(?:[A-Z]{1,14}-\d+|Z\d{5})\b')

def get_paths(e,ids):return {e.evidence(i)['path'] for i in set(ids)}

def run(chains=1000,distractors=5000,case_count=50):
    with tempfile.TemporaryDirectory(prefix='gkif-auto-') as tmp:
        root=Path(tmp);kb,_,_,cases=generate(root,chains,distractors)
        # Every third chain receives a controlled grammar perturbation, keeping the truth but not the surface form.
        changed=set()
        for i,c in enumerate(cases):
            if i%3==1:
                path=kb/c['gold_paths'][1] # choose service file below by role
                path=next(kb/p for p in c['gold_paths'] if '/services/' in p)
                original=path.read_text();new=re.sub(r'Service (Z\d+) is deployed as release (Z\d+)\.',r'The active release for service \1 is \2.',original)
                if new!=original:path.write_text(new,encoding='utf-8');changed.add(c['seed'])
        start=time.perf_counter();index=build(kb,root/'state');seconds=time.perf_counter()-start
        rng=random.Random(44);selected=[]
        for cohort in (False,True):
            pool=[c for c in cases if (c['seed'] in changed)==cohort];selected.extend(rng.sample(pool,min(case_count,len(pool))))
        groups={};methods=['lexical_5','lexical_15','iterative_lexical','candidate_trace','hybrid_assist']
        with closing(Engine(root/'state')) as e:
            for case in selected:
                group='paraphrase_shift' if case['seed'] in changed else 'controlled_syntax';gold=set(case['gold_paths']);query=case['query'];key=SEED.search(query).group(0)
                order=methods.copy();rng.shuffle(order)
                for method in order:
                    t=time.perf_counter();paths=set();ops=0;complete=None
                    if method.startswith('lexical_'):
                        hits=e.search(query,int(method.split('_')[-1]))['hits'];paths={h['path'] for h in hits};ops=1
                    elif method=='iterative_lexical':
                        # Search original query, then use previously retrieved literal identifiers.
                        queue=[query];seen={query};ids=set()
                        while queue and ops<8:
                            q=queue.pop(0);hits=e.search(q,10)['hits'];ops+=1
                            for h in hits:
                                paths.add(h['path'])
                                if h['id'] in ids:continue
                                ids.add(h['id']);v=e.evidence(h['id'])
                                for lit in sorted(set(LITERALS.findall(v['body']))):
                                    if lit not in seen:seen.add(lit);queue.append(lit)
                    elif method=='hybrid_assist':
                        result=e.assist(query);paths=get_paths(e,result['graph_passage_ids']+[x['id'] for x in result['fallback_hits']]);complete=result['candidate_routes_complete'];ops=2+len(result['fallback_searches'])
                    else:
                        matches=e.candidates(key,kind='incident');ops=1
                        if len(matches['matches'])==1 and not matches['truncated']:
                            result=e.trace('incident_lineage',matches['matches'][0]['id']);ops+=1;paths=get_paths(e,[x['passage_id'] for x in result['edges']]);complete=all(v['status']=='CANDIDATE_PATH_FOUND' for v in result['routes'].values())
                        else:complete=False
                    elapsed=(time.perf_counter()-t)*1000
                    groups.setdefault(group,{}).setdefault(method,[]).append({'recall':len(paths&gold)/len(gold),'precision':len(paths&gold)/len(paths) if paths else 0,'all':gold<=paths,'ops':ops,'ms':elapsed,'complete':complete})
        results={}
        for g,ms in groups.items():
            results[g]={}
            for m,rows in ms.items():
                results[g][m]={'cases':len(rows),'mean_document_recall':round(statistics.mean(x['recall'] for x in rows),4),'all_evidence_rate':round(statistics.mean(x['all'] for x in rows),4),'mean_document_precision':round(statistics.mean(x['precision'] for x in rows),4),'mean_search_or_trace_calls':round(statistics.mean(x['ops'] for x in rows),3),'median_ms':round(statistics.median(x['ms'] for x in rows),3)}
                if m in {'candidate_trace','hybrid_assist'}:results[g][m]['all_candidate_routes_found']=round(statistics.mean(x['complete'] for x in rows),4)
        return {'documents':index['indexed_documents'],'candidate_nodes':index['discovery']['nodes'],'candidate_edges':index['discovery']['edges'],'index_seconds':round(seconds,3),'snapshot_bytes':sum(p.stat().st_size for p in (root/'state'/'snapshots').glob('*.sqlite')),'cohorts':results,'limitations':['Synthetic data and a known pattern family; candidate trace receives the same query and extracts an incident ID; no gold overlay is loaded.','Controlled syntax aligns with the extractor. Paraphrase shift alters one relation to an unsupported surface form while preserving its intended meaning.','All methods return candidate evidence only. Iterative lexical method is a deterministic heuristic, not native Copilot.','Times exclude Copilot, transport, human review and ontology engineering. Calls are algorithm calls, not token or premium-request counts.','Graph evidence may include incomplete branches; coverage alone does not establish a correct conclusion.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--chains',type=int,default=1000);p.add_argument('--distractors',type=int,default=5000);p.add_argument('--cases',type=int,default=50);p.add_argument('--output');a=p.parse_args();r=run(a.chains,a.distractors,a.cases);s=json.dumps(r,indent=2);print(s)
    if a.output:Path(a.output).write_text(s+'\n',encoding='utf-8')
