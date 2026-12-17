"""Loopback-only graph workbench. Read-only knowledge inspection, explicit local rebuild.

The UI is single-user. A random launch token mitigates cross-origin requests, not
other processes running as the same user. It is not enterprise authorization.
"""
import argparse
import json
import mimetypes
import secrets
import threading
import time
import webbrowser
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from .audit import verify
from .common import Invalid, atomic_json, read_json, digest
from .engine import Engine
from .index import build
from . import __version__

STATIC=Path(__file__).with_name('static')
MAX_NODES=180
MAX_EDGES=260


def progress_writer(state):
    path=Path(state)/'progress.json'
    def emit(stage,documents,counts,sample):
        atomic_json(path,{'stage':stage,'documents':documents,'predicates':counts,'sample':sample if isinstance(sample,dict) else {'nodes':[],'edges':sample[:120]},'updated':time.time()})
    return emit


def read_optional(path,default):
    try: return read_json(path)
    except (OSError,ValueError): return default


def node_record(e,id):
    row=e.db.execute('SELECT id,kind,label FROM candidate_nodes WHERE id=? UNION ALL SELECT id,kind,label FROM nodes WHERE id=? LIMIT 1',(id,id)).fetchone()
    return dict(row) if row else {'id':id,'kind':'reference','label':id}


def graph(e,layer='domain',focus='',query='',basis='all',limit=140):
    limit=max(10,min(int(limit),MAX_NODES));nodes={};edges=[];truncated=False
    def n(id,kind=None,label=None,**meta):
        if id in nodes:return True
        if len(nodes)>=limit:return False
        nodes[id]={'id':id,'kind':kind,'label':label,**meta} if kind else node_record(e,id)
        return True
    def edge(id,src,pred,dst,basis,**meta):
        nonlocal truncated
        if len(edges)>=MAX_EDGES or len(nodes)+len({i for i in [src,dst] if i not in nodes})>limit:
            truncated=True;return False
        if n(src) and n(dst):edges.append({'id':id,'src':src,'dst':dst,'predicate':pred,'basis':basis,**meta});return True
        return False
    if layer=='domain':
        sqls=[];args=[];matched=[]
        if basis in {'all','review_declared','navigation'}:
            clause='basis=?' if basis!='all' else '1=1'
            sqls.append('SELECT id,src,predicate,dst,basis,passage_id FROM edges WHERE '+clause)
            if basis!='all':args.append(basis)
        if basis in {'all','candidate'}:
            sqls.append("SELECT id,src,predicate,dst,'candidate' AS basis,passage_id FROM candidate_edges")
        if not sqls:raise Invalid('Unknown graph basis')
        if query and not focus:
            rows=e.db.execute("""SELECT id FROM (SELECT id,label,kind FROM nodes UNION ALL SELECT id,label,kind FROM candidate_nodes) WHERE instr(lower(label),lower(?))>0 OR instr(lower(id),lower(?))>0 OR lower(kind)=lower(?) ORDER BY id LIMIT ?""",(query,query,query,limit+1)).fetchall()
            matched=[r[0] for r in rows[:limit]]
            if len(rows)>limit:truncated=True
        if focus:matched=[focus]
        for id in matched:n(id)
        q='SELECT * FROM ('+' UNION ALL '.join(sqls)+') AS combined'
        if matched:
            placeholders=','.join('?'*len(matched));q+=' WHERE src IN ('+placeholders+') OR dst IN ('+placeholders+')';args.extend(matched+matched)
        elif query:return {'snapshot':e.snapshot,'layer':layer,'nodes':[],'edges':[],'truncated':False,'focus':'','notice':'No matching nodes. Try a document path, identifier, or class.'}
        q+=" ORDER BY CASE basis WHEN 'review_declared' THEN 0 WHEN 'candidate' THEN 1 ELSE 2 END, CASE WHEN predicate IN ('HAS_TOPIC','MENTIONS_CANDIDATE','MENTIONS','DEFINED_IN') THEN 1 ELSE 0 END,predicate,src,dst,id LIMIT ?"
        rows=e.db.execute(q,(*args,MAX_EDGES+1)).fetchall()
        for r in rows:
            edge(r['id'],r['src'],r['predicate'],r['dst'],r['basis'],passage_id=r['passage_id'])
        if len(rows)>MAX_EDGES:truncated=True
        if not matched and not edges:
            for r in e.db.execute('SELECT id,kind,label FROM nodes ORDER BY id LIMIT ?',(limit+1,)):
                if not n(r['id'],r['kind'],r['label']):truncated=True;break
    elif layer=='evidence':
        # Reify each assertion as a node; never confuse a citation with truth.
        rows=[]
        for table in ('edges','candidate_edges'):
            q=f"SELECT x.id,x.src,x.predicate,x.dst,x.passage_id,d.id AS doc_id,d.path,d.sha256,d.source_class,p.start_line,p.end_line,"+ ("x.basis" if table=='edges' else "'candidate' AS basis")+f" FROM {table} x JOIN passages p ON p.id=x.passage_id JOIN documents d ON d.id=p.doc_id WHERE 1=1"
            args=[]
            if focus:
                f=focus.removeprefix('assertion:').removeprefix('passage:')
                q+=' AND (x.id=? OR x.passage_id=? OR d.id=? OR x.src=? OR x.dst=?)';args=[f]*5
            elif query:q+=' AND (instr(lower(d.path),lower(?))>0 OR instr(lower(x.predicate),lower(?))>0)';args=[query,query]
            q+=" ORDER BY CASE basis WHEN 'review_declared' THEN 0 WHEN 'candidate' THEN 1 ELSE 2 END,x.id LIMIT ?";rows.extend(e.db.execute(q,(*args,limit)).fetchall())
        rows.sort(key=lambda r:({'review_declared':0,'candidate':1,'navigation':2}.get(r['basis'],3),r['id']))
        for r in rows:
            a='assertion:'+r['id'];p='passage:'+r['passage_id'];d=r['doc_id'];v='version:'+r['sha256'];x='extractor:'+r['basis']
            expected={a,p,d,v,x,r['src'],r['dst']}
            if len(nodes)+len(expected-set(nodes))>limit or len(edges)+6>MAX_EDGES:truncated=True;break
            n(a,'assertion',r['predicate'],basis=r['basis'],edge_id=r['id']);n(p,'passage',f"Lines {r['start_line']}–{r['end_line']}",passage_id=r['passage_id']);n(d,'document',r['path'],source_class=r['source_class']);n(v,'version','SHA '+r['sha256'][:12],sha256=r['sha256']);n(x,'extractor',r['basis'])
            for left,pred,right in [(a,'SUBJECT',r['src']),(a,'OBJECT',r['dst']),(a,'ANCHORED_IN',p),(p,'PART_OF',d),(d,'CAPTURED_AS',v),(a,'GENERATED_BY',x)]:
                edge(digest([left,pred,right]),left,pred,right,r['basis'],passage_id=r['passage_id'])
        # Isolated documents have provenance even without edges.
        if not nodes:
            q='SELECT id,path,sha256,source_class FROM documents';args=[]
            if focus:q+=' WHERE id=?';args=[focus]
            elif query:q+=' WHERE instr(lower(path),lower(?))>0';args=[query]
            for r in e.db.execute(q+' ORDER BY path LIMIT ?',(*args,limit)):
                if len(nodes)+2>limit:truncated=True;break
                n(r['id'],'document',r['path'],source_class=r['source_class']);v='version:'+r['sha256'];n(v,'version','SHA '+r['sha256'][:12],sha256=r['sha256']);edge(digest([r['id'],v]),r['id'],'CAPTURED_AS',v,'mechanical')
    else: raise Invalid('Unknown graph layer')
    # Deduplicate reified evidence connectors.
    edges=list({r['id']:r for r in edges}.values())
    return {'snapshot':e.snapshot,'layer':layer,'nodes':list(nodes.values()),'edges':edges,'truncated':truncated,'focus':focus,'notice':'Bounded graph view, not a full inventory.'}


def run_list(state,limit=60):
    folder=Path(state)/'runs';out=[]
    for p in sorted(folder.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:limit]:
        try:
            r=read_json(p); rid=r.pop('run_id');
            if rid!=p.stem or digest(r)!=rid:continue
            out.append({'id':rid,'snapshot':r['snapshot'],'status':r['status'],'kind':r.get('kind','reviewed_contract'),'params':r['params'],'mtime':p.stat().st_mtime})
        except (ValueError,KeyError,OSError):continue
    return out


def run_graph(e,run_id):
    r=e.run(run_id);nodes={};edges=[];truncated=False
    def n(id,kind,label,**other):
        nonlocal truncated
        if id not in nodes and len(nodes)>=MAX_NODES:truncated=True;return False
        nodes[id]={'id':id,'kind':kind,'label':label,**other};return True
    def add(src,pred,dst,basis,**other):
        nonlocal truncated
        if src in nodes and dst in nodes and len(edges)<MAX_EDGES:edges.append({'id':digest([src,pred,dst]),'src':src,'dst':dst,'predicate':pred,'basis':basis,**other})
        else:truncated=True
    root='run:'+run_id;n(root,'investigation',r.get('kind','reviewed contract'),status=r['status'],blockers=r.get('blockers',[]),run_id=run_id)
    seed=r['params'].get('seed') or r.get('resolved_seed')
    if seed:
        sn=node_record(e,seed);n(seed,sn['kind'],sn['label']);add(root,'STARTS_AT',seed,'mechanical')
    for name,route in r.get('routes',{}).items():
        id='route:'+name;n(id,'route',name,status=route['status'],dead_ends=route.get('dead_end_count',0),truncated=route.get('truncated',False));add(root,'REQUIRES',id,'mechanical')
        for index,path in enumerate(route['paths']):
            if index>=3:truncated=True;break
            prev=id
            for hop,eid in enumerate(path):
                step=f'step:{name}:{index}:{hop}';n(step,'step',f'{hop+1}. {route["required_predicates"][hop]}',edge_id=eid);add(prev,'NEXT',step,'mechanical');prev=step
                matched=next((x for x in r['edges'] if x['id']==eid),None)
                if matched:
                    dst=node_record(e,matched['dst']);n(dst['id'],dst['kind'],dst['label']);add(step,'REACHES',dst['id'],matched['basis'],passage_id=matched['passage_id'])
    for ed in r['edges']:
        for side in ('src','dst'):
            x=node_record(e,ed[side]);n(x['id'],x['kind'],x['label'])
        add(ed['src'],ed['predicate'],ed['dst'],ed['basis'],edge_id=ed['id'],passage_id=ed['passage_id'])
    for check in r.get('checks',[]):
        id='check:'+check['id'];n(id,'route','Check: '+check['id'],status='TRUNCATED' if check['truncated'] else 'SEARCH_RECORDED');add(root,'REQUIRES_CHECK',id,'mechanical')
        for pid in check['passage_ids']:
            p='passage:'+pid;ev=e.db.execute('SELECT d.path,p.start_line FROM passages p JOIN documents d ON d.id=p.doc_id WHERE p.id=?',(pid,)).fetchone()
            if ev:n(p,'passage',ev['path']+':'+str(ev['start_line']),passage_id=pid);add(id,'RETRIEVED',p,'candidate',passage_id=pid)
    for i,check in enumerate(r.get('fallback_searches',[])):
        id='fallback:'+str(i);n(id,'route','Lexical rescue '+str(i+1),status='CANDIDATE_ONLY');add(root,'SEARCHED',id,'mechanical')
        for pid in check['passage_ids']:
            p='passage:'+pid;ev=e.db.execute('SELECT d.path,p.start_line,p.end_line FROM passages p JOIN documents d ON d.id=p.doc_id WHERE p.id=?',(pid,)).fetchone()
            if ev:n(p,'passage',ev['path']+':'+str(ev['start_line']),passage_id=pid);add(id,'RETRIEVED',p,'candidate',passage_id=pid)
    return {'snapshot':e.snapshot,'layer':'investigation','nodes':list(nodes.values()),'edges':edges,'truncated':truncated,'run':r}


def detail(e,id):
    if not id or len(id)>1000:raise Invalid('Invalid node or edge ID')
    if id.startswith('passage:'):return e.evidence(id[8:])
    if id.startswith('doc:'):
        row=e.db.execute('SELECT id,path,title,source_class,sha256,length(content) AS chars FROM documents WHERE id=?',(id,)).fetchone()
        if row:return {**dict(row),'passages':[dict(x) for x in e.db.execute('SELECT id,start_line,end_line,substr(body,1,160) AS preview FROM passages WHERE doc_id=? ORDER BY start_char LIMIT 100',(id,))]}
    target=id.removeprefix('assertion:')
    for table in ('candidate_edges','edges'):
        row=e.db.execute(f'SELECT * FROM {table} WHERE id=?',(target,)).fetchone()
        if row:return {'assertion':dict(row),'basis':'candidate' if table=='candidate_edges' else row['basis'],'evidence':e.evidence(row['passage_id'])}
    return node_record(e,id)


def serve_studio(state,kb=None,overlay=None,manifest=None,port=8765,open_browser=True):
    state=Path(state).resolve()
    if kb and (not Path(kb).is_dir() or state.is_relative_to(Path(kb).resolve())):raise Invalid('Knowledge directory must exist and state must be outside it')
    state.mkdir(parents=True,exist_ok=True);token=secrets.token_urlsafe(32);lock=threading.Lock()
    def rebuild():
        if not kb:return False
        if not lock.acquire(False):return False
        def worker():
            try:build(kb,state,overlay,manifest,progress=progress_writer(state))
            except Exception as exc: atomic_json(state/'progress.json',{'stage':'failed','error':str(exc),'updated':time.time()})
            finally:lock.release()
        threading.Thread(target=worker,daemon=True).start();return True
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,status,data,mime='application/json'):
            if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode('utf-8')
            self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'self'; connect-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(data)
        def allowed(self):
            return self.headers.get('Host')==f'127.0.0.1:{server.server_port}' and self.headers.get('Origin') in (None,f'http://127.0.0.1:{server.server_port}')
        def do_GET(self):
            if not self.allowed():self.reply(403,{'error':'Host or origin rejected'});return
            u=urlsplit(self.path);q=parse_qs(u.query);get=lambda k,d='':q.get(k,[d])[0]
            if u.path in ('/','/app.js','/style.css'):
                filename={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[u.path];self.reply(200,(STATIC/filename).read_bytes(),mimetypes.guess_type(filename)[0]+'; charset=utf-8');return
            if not secrets.compare_digest(self.headers.get('X-GKIF-Token',''),token):self.reply(403,{'error':'Launch token required'});return
            try:
                if u.path=='/api/status':
                    current=read_optional(state/'current.json',{});progress=read_optional(state/'progress.json',{'stage':'idle'});self.reply(200,{'version':__version__,'current':current,'progress':progress,'building':lock.locked() or (state/'index.lock').exists(),'mount_enabled':bool(kb),'runs':run_list(state,20),'audit':verify(state)});return
                if u.path=='/api/runs':self.reply(200,run_list(state));return
                if u.path=='/api/snapshots':
                    self.reply(200,[p.stem for p in sorted((state/'snapshots').glob('*.sqlite'),key=lambda x:x.stat().st_mtime,reverse=True)[:100]]);return
                if u.path=='/api/activity':
                    import sqlite3
                    path=state/'audit.sqlite';out=[]
                    if path.exists():
                        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:out=[json.loads(r[0]) for r in db.execute('SELECT payload FROM events ORDER BY seq DESC LIMIT 60')]
                    self.reply(200,out);return
                with closing(Engine(state,get('snapshot') or None)) as e:
                    if u.path=='/api/catalog':out={**e.catalog(),'status':e.status()}
                    elif u.path=='/api/graph':out=graph(e,get('layer','domain'),get('focus'),get('query'),get('basis','all'),get('limit','140'))
                    elif u.path=='/api/detail':out=detail(e,get('id'))
                    elif u.path=='/api/run':out=run_graph(e,get('id'))
                    elif u.path=='/api/search':out=e.search(get('query'),20)
                    elif u.path=='/api/quality':out=e.quality()
                    elif u.path=='/api/proposals':out=e.proposals(100)
                    elif u.path=='/api/compare':out=e.compare(get('prior'))
                    elif u.path=='/api/snapshots':out=[p.stem for p in sorted((state/'snapshots').glob('*.sqlite'),key=lambda x:x.stat().st_mtime,reverse=True)[:100]]
                    else:self.reply(404,{'error':'Unknown endpoint'});return
                self.reply(200,out)
            except (Invalid,OSError,ValueError,KeyError,TypeError) as exc:self.reply(400,{'error':str(exc)})
        def do_POST(self):
            if not self.allowed() or not secrets.compare_digest(self.headers.get('X-GKIF-Token',''),token):self.reply(403,{'error':'Access rejected'});return
            if self.path=='/api/rebuild':self.reply(200,{'started':rebuild()});return
            self.reply(404,{'error':'Unknown endpoint'})
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    url=f'http://127.0.0.1:{server.server_port}/#token={token}'
    print('GKIF Studio: '+url,flush=True)
    print('Local, single-user viewer. Keep the token private. Press Ctrl+C to stop.',flush=True)
    if kb:rebuild()
    if open_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
