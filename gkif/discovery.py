"""Deterministic candidate ontology induction. Never grants authority to a candidate.

This adapter uses a small controlled grammar and exact identifiers. It does not
perform general natural-language understanding or authenticate identities.
"""
import re
from collections import Counter, deque
from urllib.parse import urlsplit
from .common import Invalid, atomic_json, bounded, digest, text

VERSION = 'candidate-rules-2'
ID = r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,99}'
KINDS = {'application','service','component','deployment','change','repository','runbook','incident','team','control','environment','log','api','database','business_function'}
PATTERNS = [
 ('AFFECTS','incident','service',rf'(?:Incident )?(INC-[0-9]+) affects (?:[A-Za-z0-9_-]+ )?service ({ID})'),
 ('DEPLOYED_AS','service','deployment',rf'Service ({ID}) is deployed as (?:release|deployment) ({ID})'),
 ('CONTAINS_CHANGE','deployment','change',rf'(?:Release|Deployment) ({ID}) contains change ({ID})'),
 ('IMPLEMENTED_IN','change','repository',rf'Change ({ID}) is implemented in repository ({ID})'),
 ('DOCUMENTED_BY','service','runbook',rf'Service ({ID}) is documented by runbook ({ID})'),
 ('DEPENDS_ON','service','service',rf'Service ({ID}) depends on service ({ID})'),
 ('OWNED_BY','service','team',rf'Service ({ID}) is owned by team ({ID})'),
 ('OBSERVED_IN','incident','log',rf'Incident ({ID}) is observed in log ({ID})'),
 ('USES_DATABASE','service','database',rf'Service ({ID}) uses database ({ID})'),
 ('EXPOSES_API','service','api',rf'Service ({ID}) exposes API ({ID})'),
 ('CONTAINS_SERVICE','application','service',rf'Application ({ID}) contains service ({ID})'),
 ('HAS_COMPONENT','service','component',rf'Service ({ID}) contains component ({ID})'),
 ('RUNS_IN','deployment','environment',rf'Deployment ({ID}) runs in environment ({ID})'),
 ('IMPLEMENTS_CONTROL','service','control',rf'Service ({ID}) implements control ({ID})'),
 ('SUPPORTS_FUNCTION','application','business_function',rf'Application ({ID}) supports business function ({ID})'),
]
# Entire sentence only. The final punctuation is stripped before matching.
RULES = [(pred, a, b, re.compile(p, re.IGNORECASE | re.ASCII)) for pred,a,b,p in PATTERNS]
DECL = re.compile(r'^('+'|'.join(sorted(KINDS))+r')\s*:\s*('+ID+r')$',re.I)
TYPED = re.compile(r'^('+ '|'.join(sorted(KINDS))+r')\s+('+ID+r')$',re.I)
WIKI = re.compile(r'\[\[([^\[\]|#\n]{1,250})(?:#[^\]\n]*)?(?:\|[^\]\n]*)?\]\]')
URL = re.compile(r'https?://[^\s<>\])\"\']{1,500}')
SCHEMA = '''
CREATE TABLE candidate_nodes(id TEXT PRIMARY KEY,kind TEXT NOT NULL,label TEXT NOT NULL);
CREATE TABLE candidate_edges(id TEXT PRIMARY KEY,src TEXT,predicate TEXT,dst TEXT,rule TEXT,passage_id TEXT,quote TEXT);
CREATE INDEX candidate_from ON candidate_edges(src,predicate,dst,id);
CREATE INDEX candidate_to ON candidate_edges(dst,predicate,src,id);
CREATE INDEX candidate_label ON candidate_nodes(label COLLATE NOCASE);
CREATE INDEX candidate_passage ON candidate_edges(passage_id);
'''
TYPED_RELATIONS={**{x[0]:[x[1],x[2]] for x in PATTERNS},'HAS_RUNBOOK_TEXT':['runbook','document']}
ROUTES={'incident_lineage':{'seed_kind':'incident','routes':{'change_lineage':['AFFECTS','DEPLOYED_AS','CONTAINS_CHANGE','IMPLEMENTED_IN'],'runbook':['AFFECTS','DOCUMENTED_BY','HAS_RUNBOOK_TEXT']}},'service_context':{'seed_kind':'service','routes':{'dependency':['DEPENDS_ON'],'owner':['OWNED_BY'],'runbook':['DOCUMENTED_BY']}}}


def candidate_id(kind,label):
    # Preserve case and namespace. Do not equate name variants or make fuzzy merges.
    return 'cand:'+kind+':'+digest(label)[:32]


def populate(db, progress=None):
    db.executescript(SCHEMA)
    counts=Counter(); samples=[]; seen_docs=0
    def node(kind,label):
        id=candidate_id(kind,label)
        db.execute('INSERT OR IGNORE INTO candidate_nodes VALUES (?,?,?)',(id,kind,label))
        return id
    def edge(src,pred,dst,rule,pid,quote):
        values=(src,pred,dst,rule,pid,quote); eid=digest([VERSION,*values])
        cur=db.execute('INSERT OR IGNORE INTO candidate_edges VALUES (?,?,?,?,?,?,?)',(eid,*values))
        if cur.rowcount:
            counts[pred]+=1
            if len(samples)<120: samples.append({'id':eid,'src':src,'predicate':pred,'dst':dst,'basis':'candidate','passage_id':pid})
    # Exact line anchors in the indexed normalized text. Fenced code is skipped.
    # Each document can contain multiple passages and multi-line fences.
    for doc, title, content in db.execute('SELECT id,title,content FROM documents ORDER BY id'):
        seen_docs+=1; fence=None
        # First-pass declarations never establish identity across upstream systems.
        for pid,body,start,end in db.execute('SELECT id,body,start_char,end_char FROM passages WHERE doc_id=? ORDER BY start_char',(doc,)):
            # Skip cut lines: a chunk boundary is not a sentence boundary.
            if start and content[start-1]!='\n': body=body.split('\n',1)[1] if '\n' in body else ''
            if end<len(content) and content[end-1]!='\n': body=body.rsplit('\n',1)[0] if '\n' in body else ''
            for raw in body.splitlines():
                line=raw.strip()
                if re.match(r'^(`{3,}|~{3,})',line):
                    marker=line[0]
                    if fence is None: fence=marker
                    elif fence==marker: fence=None
                    continue
                if fence or not line or line.startswith('>') or raw.startswith(('    ','\t')): continue
                heading=re.fullmatch(r'#{1,6}\s+(.+?)\s*#*',line)
                if heading:
                    label=heading.group(1).strip()
                    decl=TYPED.fullmatch(label)
                    # Generic headings such as "Incident summary" are topics, not entity IDs.
                    typed=decl and any(ch.isdigit() or ch in '-_.:/' for ch in decl[2])
                    if typed:
                        kind=decl[1].lower();cid=node(kind,decl[2]);edge(doc,'DECLARES_CANDIDATE',cid,'typed_heading',pid,line)
                        if kind=='runbook':edge(cid,'HAS_RUNBOOK_TEXT',doc,'typed_heading',pid,line)
                    elif 1<len(label)<=100 and label.casefold() not in {'overview','summary','notes','details','description','references','contents','history'} and not re.fullmatch(r'[A-Z][A-Z0-9]{1,14}-[0-9]+',label):
                        edge(doc,'HAS_TOPIC',node('topic',label.casefold()),'heading',pid,line)
                decl=DECL.fullmatch(line)
                if decl: edge(doc,'DECLARES_CANDIDATE',node(decl[1].lower(),decl[2]),'typed_field',pid,line)
                # Avoid inline examples, partial lines and compound sentences. Conservative grammar.
                sentence=line[:-1] if line.endswith('.') else line
                for pred,a,b,pattern in RULES:
                    m=pattern.fullmatch(sentence)
                    if m:
                        left=node(a,m[1]); right=node(b,m[2]);edge(left,pred,right,'controlled_sentence',pid,line)
                        edge(doc,'MENTIONS_CANDIDATE',left,'controlled_sentence',pid,line)
                        edge(doc,'MENTIONS_CANDIDATE',right,'controlled_sentence',pid,line)
                        break
                for m in WIKI.finditer(line):
                    target=m[1].strip().casefold()
                    matches=db.execute("SELECT n.id FROM aliases a JOIN nodes n ON n.id=a.node_id WHERE a.alias=? AND n.kind='document' ORDER BY n.id LIMIT 2",(target,)).fetchall()
                    if len(matches)==1: edge(doc,'WIKI_LINK',matches[0][0],'exact_wikilink',pid,m[0])
                    else: edge(doc,'UNRESOLVED_REFERENCE',node('reference',m[1].strip()),'ambiguous_or_missing_wikilink',pid,m[0])
                for m in URL.finditer(line):
                    url=m[0].rstrip('.,;')
                    try:
                        u=urlsplit(url)
                        if not u.hostname or u.username or u.password: continue
                    except ValueError: continue
                    # No requests. Do not expose query strings in graph labels.
                    label=u.scheme+'://'+u.netloc+u.path
                    edge(doc,'REFERENCES_URL',node('external_reference',label),'literal_url',pid,url)
        if progress and (seen_docs==1 or seen_docs%50==0):
            ids=sorted({x for edge in samples for x in (edge['src'],edge['dst'])})
            nodes=[]
            for id in ids[:180]:
                row=db.execute('SELECT id,kind,label FROM candidate_nodes WHERE id=? UNION ALL SELECT id,kind,label FROM nodes WHERE id=? LIMIT 1',(id,id)).fetchone()
                if row:nodes.append(dict(zip(('id','kind','label'),row)))
            preview_ids={n['id'] for n in nodes}
            progress('discovering',seen_docs,dict(counts),{'nodes':nodes,'edges':[e for e in samples if e['src'] in preview_ids and e['dst'] in preview_ids]})
    return {'version':VERSION,'nodes':db.execute('SELECT count(*) FROM candidate_nodes').fetchone()[0], 'edges':sum(counts.values()),'predicates':dict(sorted(counts.items()))}


def catalog(engine):
    db=engine.db
    return {'snapshot':engine.snapshot,'discovery':engine.meta['discovery'],
      'candidate_classes':[{'kind':k,'count':n} for k,n in db.execute('SELECT kind,count(*) FROM candidate_nodes GROUP BY kind ORDER BY kind')],
      'reviewed_schema':engine.meta['ontology'],'candidate_schema':TYPED_RELATIONS,
      'candidate_templates':ROUTES,'notice':'Candidate schema is a fixed grammar plus observed classes and counts; not an automatically validated ontology.'}


def _get(engine,id):
    return engine.db.execute('SELECT id,kind,label FROM candidate_nodes WHERE id=? UNION ALL SELECT id,kind,label FROM nodes WHERE id=? LIMIT 1',(id,id)).fetchone()


def matches(engine,query,limit=20,kind=None):
    text(query,'query',500);bounded(limit,1,50,'limit')
    sql='SELECT id,kind,label FROM candidate_nodes WHERE (label=? COLLATE NOCASE OR id=?)';args=[query.strip(),query.strip()]
    if kind is not None:text(kind,'kind',50);sql+=' AND kind=?';args.append(kind)
    rows=engine.db.execute(sql+' ORDER BY kind,id LIMIT ?',(*args,limit+1)).fetchall()
    return {'snapshot':engine.snapshot,'matches':[dict(r) for r in rows[:limit]],'ambiguous':len(rows)>1,'truncated':len(rows)>limit,'notice':'Literal candidates; identity is not verified.'}


def compact(row):
    return {**dict(row),'basis':'candidate'}


def _save(engine,result):
    id=digest(result);result['run_id']=id;atomic_json(engine.state/'runs'/(id+'.json'),result);return result


def explore(engine,seed,depth=3,max_edges=80):
    text(seed,'seed',1000); bounded(depth,1,12,'depth');bounded(max_edges,1,200,'max_edges')
    if not _get(engine,seed): raise Invalid('Unknown candidate or document seed')
    q=deque([(seed,0,[])]);seen={seed};edges={};visits=[];truncated=False
    while q:
        node,d,path=q.popleft();visits.append({'node':node,'depth':d,'path':path})
        if d>=depth: continue
        for field in ('src','dst'):
            rows=engine.db.execute(f'SELECT * FROM candidate_edges WHERE {field}=? ORDER BY predicate,src,dst,id LIMIT ?',(node,max_edges+1)).fetchall()
            if len(rows)>max_edges: truncated=True
            for row in rows:
                e=compact(row); id=e['id']
                if id not in edges:
                    if len(edges)>=max_edges: truncated=True;break
                    edges[id]=e
                other=e['dst'] if field=='src' else e['src']
                if other not in seen:seen.add(other);q.append((other,d+1,path+[id]))
    return _save(engine,{'kind':'candidate_exploration','snapshot':engine.snapshot,'params':{'seed':seed,'depth':depth,'max_edges':max_edges},'nodes':visits,'edges':list(edges.values()),'truncated':truncated,'status':'NAVIGATION_ONLY','notice':'Candidate edges do not establish facts or temporal validity. Truncation includes only queried neighborhoods.'})


def trace(engine,template,seed,max_expansions=200):
    bounded(max_expansions,1,1000,'max_expansions');text(seed,'seed',1000);text(template,'template',80)
    cfg=ROUTES.get(template); n=_get(engine,seed)
    if not cfg or not n or n['kind']!=cfg['seed_kind'] or not seed.startswith('cand:'): raise Invalid('Template or seed is incompatible')
    routes={};edges={};used=0;blockers=['candidate_identity_and_semantics_unverified','candidate_time_validity_unknown']
    for name,preds in sorted(cfg['routes'].items()):
        frontier=[(seed,[])]; dead=0; truncated=False
        for pred in preds:
            nxt=[]
            for node,path in frontier:
                if used>=max_expansions:truncated=True;break
                used+=1; remaining=max_expansions-used
                rows=engine.db.execute('SELECT * FROM candidate_edges WHERE src=? AND predicate=? ORDER BY dst,id LIMIT ?',(node,pred,remaining+1)).fetchall()
                if len(rows)>remaining:truncated=True
                if not rows:dead+=1
                for row in rows[:remaining]:
                    e=compact(row); edges[e['id']]=e;used+=1;nxt.append((e['dst'],path+[e['id']]))
            frontier=nxt
            if not frontier:break
        paths=[path for _,path in frontier if len(path)==len(preds)]
        state='BUDGET_EXHAUSTED' if truncated else 'AMBIGUOUS' if len(paths)>1 else 'INCOMPLETE_BRANCH' if paths and dead else 'CANDIDATE_PATH_FOUND' if paths else 'MISSING'
        routes[name]={'required_predicates':preds,'paths':paths[:10],'status':state,'truncated':truncated,'complete_paths_found':len(paths),'dead_end_count':dead}
        if state!='CANDIDATE_PATH_FOUND':blockers.append(name+':'+state.lower())
    return _save(engine,{'kind':'candidate_trace','snapshot':engine.snapshot,'params':{'template':template,'seed':seed,'max_expansions':max_expansions},'routes':routes,'edges':list(edges.values()),'expansions':used,'blockers':blockers,'status':'NAVIGATION_ONLY','notice':'Template coverage is a candidate result, never reviewed readiness.'})

# Hybrid retrieval preserves the graph's explicit missing-route status. Lexical
# rescue returns candidates, never fills a missing edge or grants readiness.
INCIDENT_KEY=re.compile(r'\bINC-\d+\b',re.I)
FALLBACK_ID=re.compile(r'\b(?:[A-Z]{1,14}-\d+|[A-Za-z][A-Za-z0-9_-]*\d[A-Za-z0-9_-]*)\b')


def assist(engine,query,max_expansions=200,max_searches=5,search_limit=10):
    text(query,'query',1000);bounded(max_expansions,1,1000,'max_expansions');bounded(max_searches,1,8,'max_searches');bounded(search_limit,1,20,'search_limit')
    keys=list(dict.fromkeys(m[0] for m in INCIDENT_KEY.finditer(query)))
    resolved=[];seed=None;trace_result=None
    if len(keys)==1:
        m=matches(engine,keys[0],kind='incident');resolved=m['matches']
        if len(resolved)==1 and not m['truncated']:
            seed=resolved[0]['id'];trace_result=trace(engine,'incident_lineage',seed,max_expansions)
    complete=bool(trace_result and all(r['status']=='CANDIDATE_PATH_FOUND' for r in trace_result['routes'].values()))
    edges=trace_result['edges'] if trace_result else [];graph_passages=sorted({x['passage_id'] for x in edges});fallback={};calls=[]
    if not complete:
        queue=[];seen=set()
        def enqueue(q):
            if q and q not in seen and len(seen)<100:seen.add(q);queue.append(q)
        # Prefer specific literal IDs already reached; then original query and discovered identifiers.
        for ed in edges:
            for id in (ed['src'],ed['dst']):
                n=_get(engine,id)
                if n and FALLBACK_ID.fullmatch(n['label']):enqueue(n['label'])
        enqueue(query)
        while queue and len(calls)<max_searches:
            q=queue.pop(0);result=engine.search(q,search_limit);calls.append({'query':q,'truncated':result['truncated'],'passage_ids':[x['id'] for x in result['hits']]})
            for hit in result['hits']:
                pid=hit['id']
                if pid not in fallback:
                    fallback[pid]=hit
                    for literal in sorted(set(FALLBACK_ID.findall(engine.evidence(pid)['body']))):enqueue(literal)
    blockers=['candidate_identity_and_semantics_unverified','candidate_time_validity_unknown']
    if not complete:blockers.append('graph_routes_incomplete_or_unresolved')
    return _save(engine,{'kind':'hybrid_assistance','snapshot':engine.snapshot,'params':{'query':query,'max_expansions':max_expansions,'max_searches':max_searches,'search_limit':search_limit},'resolved_seed':seed,'candidate_seed_matches':resolved,'trace_run_id':trace_result['run_id'] if trace_result else None,'routes':trace_result['routes'] if trace_result else {},'edges':edges,'graph_passage_ids':graph_passages,'fallback_hits':list(fallback.values()),'fallback_searches':calls,'candidate_routes_complete':complete,'blockers':blockers,'status':'NAVIGATION_ONLY','notice':'Fallback retrieval is bounded and not graph completion. No evidence is reviewed or approved.'})
