"""Read-only acquisition of Markdown; explicit, not semantic, graph extraction."""
import fnmatch
import os
import posixpath
import re
import sqlite3
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import __version__
from .discovery import populate, VERSION as DISCOVERY_VERSION
from .common import Invalid, atomic_json, canonical, digest, iso, read_json, sha, text

KEY = re.compile(r'(?<![A-Za-z0-9_-])([A-Z][A-Z0-9]{1,14}-[0-9]+)(?![A-Za-z0-9_-])')
LINK = re.compile(r'(?<!!)\[[^\]\n]+\]\(([^\s)]+)(?:\s+"[^"]*")?\)')
HEADER = re.compile(r'^#{1,6}\s+(.+)$')
SCHEMA = '''
CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE documents(id TEXT PRIMARY KEY,path TEXT UNIQUE,sha256 TEXT,source_class TEXT,title TEXT,content TEXT,raw BLOB);
CREATE TABLE passages(id TEXT PRIMARY KEY,doc_id TEXT,start_line INTEGER,end_line INTEGER,start_char INTEGER,end_char INTEGER,body TEXT,FOREIGN KEY(doc_id) REFERENCES documents(id));
CREATE VIRTUAL TABLE fts USING fts5(id UNINDEXED,body,title,path,tokenize='unicode61');
CREATE TABLE nodes(id TEXT PRIMARY KEY,kind TEXT,label TEXT);
CREATE TABLE aliases(alias TEXT,node_id TEXT,PRIMARY KEY(alias,node_id));
CREATE TABLE edges(id TEXT PRIMARY KEY,src TEXT,predicate TEXT,dst TEXT,basis TEXT,passage_id TEXT,quote TEXT,reviewer TEXT,valid_from TEXT,valid_to TEXT,recorded_at TEXT);
CREATE INDEX edge_from ON edges(src,predicate,dst,id);
CREATE INDEX edge_to ON edges(dst,predicate,src,id);
CREATE INDEX passage_doc ON passages(doc_id,start_line);
CREATE INDEX alias_lookup ON aliases(alias);
'''
DEFAULT_ONTOLOGY = {
    'AFFECTS': ['incident', 'service'], 'DEPLOYED_AS': ['service', 'deployment'],
    'CONTAINS_CHANGE': ['deployment', 'change'], 'IMPLEMENTED_IN': ['change', 'repository'],
    'DOCUMENTED_BY': ['service', 'runbook'], 'DEPENDS_ON': ['service', 'service'],
    'OWNED_BY': ['service', 'team'], 'OBSERVED_IN': ['incident', 'log'],
    'CONTRADICTS': ['claim', 'claim'], 'HAS_EVIDENCE': ['incident', 'document'],
}
NAV = {'LINKS_TO', 'MENTIONS', 'DEFINED_IN'}
MAX_FILE = 2 * 1024 * 1024
MAX_CHARS = 1400


def chunks(content):
    """Bounded, exact normalized character spans, including very long lines."""
    offset=0; block_start=0; block_line=1; last_line=1
    for number,line in enumerate(content.splitlines(keepends=True),1):
        if offset>block_start and (HEADER.match(line) or number-block_line>=24 or offset-block_start+len(line)>MAX_CHARS):
            yield block_line,last_line,block_start,offset,content[block_start:offset]
            block_start=offset;block_line=number
        cursor=0
        while len(line)-cursor>MAX_CHARS-(offset-block_start):
            take=MAX_CHARS-(offset-block_start)
            offset+=take;cursor+=take
            yield block_line,number,block_start,offset,content[block_start:offset]
            block_start=offset;block_line=number
        offset+=len(line)-cursor;last_line=number
    if offset>block_start:
        yield block_line,last_line,block_start,offset,content[block_start:offset]


def files(root):
    # Never follow symlinks/junctions; hidden paths are not part of this adapter.
    def walk_error(exc):
        raise Invalid('Cannot enumerate knowledge directory: '+str(exc))
    for folder, dirs, names in os.walk(root, followlinks=False,onerror=walk_error):
        base = Path(folder)
        def safe(p):
            return not p.is_symlink() and not getattr(p, 'is_junction', lambda: False)() and p.resolve().is_relative_to(root)
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and safe(base / d))
        for name in sorted(names):
            p = base / name
            if not name.startswith('.') and p.suffix.lower() in {'.md', '.markdown'}:
                yield p, safe(p) and p.is_file()


def source_class(path, rules):
    found = {r['class'] for r in rules if fnmatch.fnmatchcase(path, r['glob'])}
    if len(found) > 1:
        raise Invalid(f'conflicting source classifications: {path}')
    return next(iter(found), 'unknown')


def validate_overlay(overlay):
    if not isinstance(overlay, dict):
        raise Invalid('Overlay must be an object')
    allowed = {'source_classes', 'entities', 'relationships', 'ontology', 'contracts', 'preservation_checks'}
    if set(overlay) - allowed:
        raise Invalid('Unknown overlay keys')
    for name in ('source_classes','entities','relationships','preservation_checks'):
        if not isinstance(overlay.get(name, []), list):
            raise Invalid(f'{name} must be a list')
    for rule in overlay.get('source_classes', []):
        if not isinstance(rule, dict) or set(rule) != {'glob','class'} or rule['class'] not in {'original','derived','unknown'}:
            raise Invalid('Invalid source_classes rule')
        text(rule['glob'], 'glob')
    ontology = dict(DEFAULT_ONTOLOGY)
    extra = overlay.get('ontology', {})
    if not isinstance(extra, dict):
        raise Invalid('ontology must be an object')
    for pred, pair in extra.items():
        if not re.fullmatch(r'[A-Z][A-Z0-9_]{1,50}', pred) or pred in NAV or pred in ontology or not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(v,str) and re.fullmatch(r'[a-z][a-z0-9_]{1,40}', v) for v in pair):
            raise Invalid('Invalid or reserved ontology relation')
        ontology[pred] = pair
    contracts = overlay.get('contracts', {})
    if not isinstance(contracts, dict):
        raise Invalid('contracts must be an object')
    for name, contract in contracts.items():
        text(name,'contract name',80)
        if not isinstance(contract,dict) or not {'seed_kind','routes'}<=set(contract) or set(contract)-{'seed_kind','routes','bindings','checks'} or not isinstance(contract['routes'],dict) or not 1<=len(contract['routes'])<=10:
            raise Invalid(f'Invalid contract {name}')
        route_types={}
        for route_name, spec in contract['routes'].items():
            text(route_name,'route name',80)
            if isinstance(spec,dict):
                if set(spec)-{'hops','cardinality','min_paths'} or not {'hops','cardinality'}<=set(spec) or spec['cardinality'] not in {'exactly_one','all_observed','at_least'}:
                    raise Invalid('Invalid route cardinality')
                if spec['cardinality']=='at_least':
                    if type(spec.get('min_paths')) is not int or not 1<=spec['min_paths']<=20:raise Invalid('min_paths must be 1–20')
                elif 'min_paths' in spec:raise Invalid('min_paths is for at_least only')
                hops=spec['hops']
            else:hops=spec
            if not isinstance(hops,list) or not 1<=len(hops)<=12:raise Invalid('Contract route must contain 1-12 hops')
            current=contract['seed_kind'];kinds=[]
            for pred in hops:
                if pred not in ontology or ontology[pred][0]!=current:raise Invalid(f'Ill-typed route {name}/{route_name}: {pred}')
                current=ontology[pred][1];kinds.append(current)
            route_types[route_name]=kinds
        bindings=contract.get('bindings',[])
        if not isinstance(bindings,list) or len(bindings)>20:raise Invalid('Invalid bindings')
        for b in bindings:
            if not isinstance(b,dict) or set(b)!={'left_route','left_hop','right_route','right_hop'}:raise Invalid('Invalid binding schema')
            l,r=b['left_route'],b['right_route'];i,j=b['left_hop'],b['right_hop']
            if l not in route_types or r not in route_types or type(i) is not int or type(j) is not int or not 1<=i<=len(route_types[l]) or not 1<=j<=len(route_types[r]) or route_types[l][i-1]!=route_types[r][j-1]:raise Invalid('Binding endpoints must be existing same-type hop destinations')
        checks=contract.get('checks',[])
        if not isinstance(checks,list) or len(checks)>10:raise Invalid('Invalid checks')
        names=set()
        for c in checks:
            if not isinstance(c,dict) or set(c)!={'id','query','limit'}:raise Invalid('Invalid check schema')
            text(c['id'],'check ID',80);text(c['query'],'check query',500)
            if c['id'] in names or type(c['limit']) is not int or not 1<=c['limit']<=30:raise Invalid('Duplicate check ID or invalid result limit')
            names.add(c['id'])
    return ontology, contracts


def _build(kb, state, overlay_path=None, manifest_path=None, progress=None):
    root, state = Path(kb).resolve(), Path(state).resolve()
    if not root.is_dir() or state.is_relative_to(root):
        raise Invalid('Knowledge directory must exist and state must be outside it')
    overlay = read_json(overlay_path) if overlay_path else {}
    ontology, contracts = validate_overlay(overlay)
    expected = read_json(manifest_path) if manifest_path else None
    if expected is not None and (not isinstance(expected,dict) or not all(isinstance(k,str) and isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) for k,v in expected.items())):
        raise Invalid('Manifest must map relative paths to SHA-256 digests')
    snapshots = state / 'snapshots'
    snapshots.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=snapshots, suffix='.tmp')
    os.close(fd)
    tmp = Path(tmp_name)
    db = sqlite3.connect(tmp)
    issues, manifest = [], {}
    if progress: progress("acquiring",0,{},[])
    try:
        db.executescript(SCHEMA)
        def node(id, kind, label):
            db.execute('INSERT INTO nodes VALUES (?,?,?)', (id,kind,label))
            alias(id,id)
        def alias(a,id):
            db.execute('INSERT OR IGNORE INTO aliases VALUES (?,?)', (a.strip().casefold(),id))
        def edge(src,pred,dst,basis,pid,quote,reviewer=None,start=None,end=None,recorded=None):
            values = (src,pred,dst,basis,pid,quote,reviewer,start,end,recorded)
            db.execute('INSERT OR IGNORE INTO edges VALUES (?,?,?,?,?,?,?,?,?,?,?)',(digest(values),*values))
        # Acquire exactly once; indexing uses captured bytes, never live file reads afterwards.
        for p, safe in files(root):
            rel = p.relative_to(root).as_posix()
            try:
                if not safe:
                    raise Invalid('unsafe or nonregular path')
                with p.open('rb') as f:
                    raw = f.read(MAX_FILE + 1)
                if len(raw) > MAX_FILE:
                    raise Invalid('file too large')
                manifest[rel] = sha(raw)
                content = raw.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')
                if '\x00' in content:
                    raise Invalid('binary content')
                parts = list(chunks(content))
                title = next((m.group(1).strip() for line in content.splitlines() if (m:=HEADER.match(line))),p.stem)
                klass = source_class(rel,overlay.get('source_classes',[]))
                doc_id = 'doc:' + rel
                db.execute('INSERT INTO documents VALUES (?,?,?,?,?,?,?)',(doc_id,rel,manifest[rel],klass,title,content,raw))
                node(doc_id,'document',title)
                for a in (rel,p.stem,title):
                    alias(a,doc_id)
                for start,end,first,last,body in parts:
                    if not body.strip():
                        continue
                    pid = digest([doc_id,manifest[rel],first,last])
                    db.execute('INSERT INTO passages VALUES (?,?,?,?,?,?,?)',(pid,doc_id,start,end,first,last,body))
                    db.execute('INSERT INTO fts VALUES (?,?,?,?)',(pid,body,title,rel))
                if progress and (len(manifest)==1 or len(manifest)%50==0):
                    progress("acquiring",len(manifest),{},[])
            except (OSError, UnicodeError, Invalid) as e:
                issues.append({'type':'acquisition','path':rel,'reason':str(e)})
        if expected is not None:
            for rel in sorted(set(manifest)|set(expected)):
                if manifest.get(rel)!=expected.get(rel):
                    issues.append({'type':'manifest_mismatch','path':rel})
        if progress: progress("linking",len(manifest),{},[])
        # Document identifiers are navigational, not factual declarations.
        def identifier(key):
            eid = 'key:' + key
            if not db.execute('SELECT 1 FROM nodes WHERE id=?',(eid,)).fetchone():
                node(eid,'identifier',key)
                alias(key,eid)
            return eid
        for doc, rel, title in db.execute('SELECT id,path,title FROM documents ORDER BY id'):
            for key in sorted(set(KEY.findall(Path(rel).stem)+KEY.findall(title))):
                eid = identifier(key)
                row = db.execute('SELECT id,body FROM passages WHERE doc_id=? ORDER BY start_line,start_char LIMIT 1',(doc,)).fetchone()
                if row:
                    edge(eid,'DEFINED_IN',doc,'navigation',row[0],key)
        for pid,doc,body in db.execute('SELECT id,doc_id,body FROM passages ORDER BY doc_id,start_line,start_char'):
            for key in sorted(set(KEY.findall(body))):
                edge(doc,'MENTIONS',identifier(key),'navigation',pid,key)
            for dest in sorted(set(LINK.findall(body))):
                try:
                    u = urlsplit(dest)
                except ValueError:
                    continue
                if u.scheme or u.netloc or not u.path or u.path.startswith('/'):
                    continue
                path = posixpath.normpath(posixpath.join(posixpath.dirname(doc[4:]),unquote(u.path)))
                target = 'doc:' + path
                if db.execute('SELECT 1 FROM documents WHERE id=?',(target,)).fetchone():
                    edge(doc,'LINKS_TO',target,'navigation',pid,dest)
                elif path.lower().endswith(('.md','.markdown')):
                    issues.append({'type':'unresolved_link','path':doc[4:],'target':path})
        # Human-maintained overlay: validate structural type and evidence anchor, never assert semantic truth.
        for e in overlay.get('entities',[]):
            try:
                id = text(e['id'],'entity id',150)
                kind = text(e['kind'],'kind',50)
                label = text(e['label'],'label',200)
                if id.startswith(('doc:','key:')) or not re.fullmatch(r'[a-z][a-z0-9_]*:[A-Za-z0-9_.-]+',id) or kind != id.split(':')[0] or kind in {'document','identifier'}:
                    raise Invalid('invalid/reserved typed entity id')
                aliases = e.get('aliases',[])
                if not isinstance(aliases,list):
                    raise Invalid('aliases must be a list')
                for a in aliases:
                    text(a,'alias',200)
                node(id,kind,label)
                for a in [label,*aliases]:
                    alias(a,id)
            except (Invalid,KeyError,TypeError,sqlite3.IntegrityError) as e2:
                issues.append({'type':'overlay_entity','reason':str(e2)})
        for i,r in enumerate(overlay.get('relationships',[])):
            try:
                src,pred,dst = r['src'],r['predicate'],r['dst']
                kinds = [db.execute('SELECT kind FROM nodes WHERE id=?',(v,)).fetchone() for v in (src,dst)]
                if pred not in ontology or any(k is None for k in kinds) or [k[0] for k in kinds]!=ontology[pred]:
                    raise Invalid('relationship violates ontology')
                reviewer = text(r['reviewer'],'reviewer',200)
                start,recorded = iso(r['valid_from']),iso(r['recorded_at'])
                end = iso(r['valid_to']) if r.get('valid_to') else None
                if end and end<=start:
                    raise Invalid('invalid validity interval')
                path = text(r['path'],'path')
                quote = text(r['quote'],'quote',MAX_CHARS)
                row = db.execute('SELECT sha256,source_class FROM documents WHERE path=?',(path,)).fetchone()
                if not row or r['sha256']!=row[0] or row[1]!='original':
                    raise Invalid('missing, changed or non-original source anchor')
                anchors = [pid for pid,body in db.execute('SELECT id,body FROM passages WHERE doc_id=? ORDER BY start_line,start_char',('doc:'+path,)) if quote in body]
                if len(anchors)!=1 or db.execute('SELECT body FROM passages WHERE id=?',(anchors[0],)).fetchone()[0].count(quote)!=1:
                    raise Invalid('quote missing or ambiguous across passages')
                edge(src,pred,dst,'review_declared',anchors[0],quote,reviewer,start,end,recorded)
            except (Invalid,KeyError,TypeError,sqlite3.Error) as e:
                issues.append({'type':'overlay_relationship','index':i,'reason':str(e)})
        # Exact preservation canaries are deliberately not semantic equivalence tests.
        for i,c in enumerate(overlay.get('preservation_checks',[])):
            try:
                original=db.execute('SELECT content,sha256,source_class FROM documents WHERE path=?',(c['source_path'],)).fetchone()
                derived=db.execute('SELECT content,source_class FROM documents WHERE path=?',(c['derived_path'],)).fetchone()
                literal=text(c['literal'],'required literal',MAX_CHARS)
                if not original or original[1]!=c['source_sha256'] or original[2]!='original' or literal not in original[0]:
                    raise Invalid('original canary anchor missing or changed')
                if not derived or derived[1]!='derived' or literal not in derived[0]:
                    raise Invalid('required verbatim qualifier absent from derived artifact')
            except (Invalid,KeyError,TypeError,sqlite3.Error) as e:
                issues.append({'type':'preservation_check','index':i,'reason':str(e)})
        discovery = populate(db, progress)
        critical = [x for x in issues if x['type']!='unresolved_link']
        report = {'files_seen':len(manifest),'indexed_documents':db.execute('SELECT count(*) FROM documents').fetchone()[0], 'passages':db.execute('SELECT count(*) FROM passages').fetchone()[0], 'edges':db.execute('SELECT count(*) FROM edges').fetchone()[0], 'typed_edges':db.execute("SELECT count(*) FROM edges WHERE basis='review_declared'").fetchone()[0], 'upstream_inventory':'not_verified' if expected is None else 'matches_supplied_manifest' if not any(x['type']=='manifest_mismatch' for x in issues) else 'mismatch', 'critical_issues':len(critical),'issues':issues,'discovery':discovery}
        fingerprint = digest({'engine':__version__,'discovery_version':DISCOVERY_VERSION,'manifest':manifest,'overlay':overlay,'expected':expected,'issues':issues})
        meta = {'snapshot':fingerprint,'engine':__version__,'manifest':manifest,'ontology':ontology,'contracts':contracts,'report':report,'overlay_digest':digest(overlay),'discovery':discovery}
        db.executemany('INSERT INTO metadata VALUES (?,?)',[(k,canonical(v)) for k,v in meta.items()])
        db.commit()
        db.close()
        target = snapshots / (fingerprint+'.sqlite')
        if target.exists():
            existing=read_json(target.with_suffix('.checksum.json'))
            with target.open('rb') as f:
                h_existing=__import__('hashlib').sha256()
                for block in iter(lambda: f.read(1024*1024),b''): h_existing.update(block)
            if existing['sha256']!=h_existing.hexdigest():
                raise Invalid('Existing snapshot is corrupt; quarantine state and rebuild to a new directory')
        else:
            os.replace(tmp,target)
        # A local checksum detects accidental DB corruption, not an attacker controlling state.
        h = __import__('hashlib').sha256()
        with target.open('rb') as f:
            for block in iter(lambda: f.read(1024*1024), b''):
                h.update(block)
        atomic_json(snapshots/(fingerprint+'.checksum.json'),{'sha256':h.hexdigest()})
        atomic_json(state/'current.json',{'snapshot':fingerprint})
        if progress: progress('published',len(manifest),discovery['predicates'],[])
        return {'snapshot':fingerprint,**report}
    finally:
        db.close()
        tmp.unlink(missing_ok=True)


def build(kb,state,overlay_path=None,manifest_path=None,progress=None):
    """Only one writer per state directory; readers use immutable snapshots."""
    root,state=Path(kb).resolve(),Path(state).resolve()
    if not root.is_dir() or state.is_relative_to(root):raise Invalid('Knowledge directory must exist and state must be outside it')
    state.mkdir(parents=True,exist_ok=True)
    lock=state/'index.lock'
    try:fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:raise Invalid('Index writer lock exists. Confirm no build is active before removing a stale lock.') from None
    try:
        with os.fdopen(fd,'w') as f:f.write(str(os.getpid()))
        try:return _build(root,state,overlay_path,manifest_path,progress)
        except Exception:
            if progress:progress('failed',0,{},[])
            raise
    finally:lock.unlink(missing_ok=True)
