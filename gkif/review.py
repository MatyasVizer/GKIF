"""Copilot-assisted ontology proposals and operator-controlled promotion.

Proposals are never merged into the pinned candidate or reviewed graph. A local
operator creates a review plan and exports a new overlay, then explicitly re-indexes.
"""
import re
from copy import deepcopy
from pathlib import Path
from .common import Invalid, atomic_json, digest, iso, read_json, text
from .engine import require_hash
from .index import DEFAULT_ONTOLOGY, NAV, validate_overlay, source_class

RESERVED=NAV|{'HAS_TOPIC','DECLARES_CANDIDATE','MENTIONS_CANDIDATE','WIKI_LINK','UNRESOLVED_REFERENCE','REFERENCES_URL'}


def _type(value):
    if not isinstance(value,str) or not re.fullmatch('[a-z][a-z0-9_]{1,40}',value) or value in {'document','identifier','topic','reference','external_reference'}:raise Invalid('Use a specific domain class, not a reserved or generic type')
    return value


def _pred(value):
    if not isinstance(value,str) or not re.fullmatch('[A-Z][A-Z0-9_]{1,50}',value) or value in RESERVED:raise Invalid('Invalid or reserved predicate')
    return value


def propose(e,passage_id,quote,src_kind,src_label,predicate,dst_kind,dst_label):
    """Store a model proposal with a unique, exact anchor. No semantic approval."""
    ev=e.evidence(passage_id);text(quote,'quote',1400)
    if ev['body'].count(quote)!=1:raise Invalid('Quote must occur exactly once in the specified passage')
    s,d=_type(src_kind),_type(dst_kind);p=_pred(predicate)
    text(src_label,'source label',200);text(dst_label,'destination label',200)
    types=e.meta['ontology'].get(p)
    if types and types!=[s,d]:raise Invalid('Proposal conflicts with existing ontology domain or range')
    data={'snapshot':e.snapshot,'passage_id':passage_id,'quote':quote,'src_kind':s,'src_label':src_label,'predicate':p,'dst_kind':d,'dst_label':dst_label,'path':ev['path'],'sha256':ev['sha256'],'source_class':ev['source_class'],'basis':'model_proposal','status':'UNREVIEWED','notice':'Exact anchor is not semantic entailment; no effect on a contract or candidate graph.'}
    id=digest(data);data['proposal_id']=id;atomic_json(e.state/'proposals'/(id+'.json'),data);return data


def load_proposal(e,id):
    require_hash(id,'proposal ID');d=read_json(e.state/'proposals'/(id+'.json'))
    actual=d.pop('proposal_id',None)
    if actual!=id or digest(d)!=id or d['snapshot']!=e.snapshot:raise Invalid('Proposal integrity or snapshot mismatch')
    d['proposal_id']=id
    return d


def list_proposals(e,limit=100):
    from .common import bounded
    bounded(limit,1,200,'limit');out=[];folder=e.state/'proposals';scanned=0
    for p in sorted(folder.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True):
        scanned+=1
        if len(out)>=limit or scanned>2000:break
        try:out.append(load_proposal(e,p.stem))
        except (Invalid,OSError,ValueError,KeyError):continue
    return {'snapshot':e.snapshot,'proposals':out,'bounded':scanned>2000 or len(out)>=limit}


def candidate(e,id):
    require_hash(id,'edge ID');r=e.db.execute('SELECT * FROM candidate_edges WHERE id=?',(id,)).fetchone()
    if not r:raise Invalid('Unknown discovered candidate edge')
    s=e.db.execute('SELECT kind,label FROM candidate_nodes WHERE id=?',(r['src'],)).fetchone();d=e.db.execute('SELECT kind,label FROM candidate_nodes WHERE id=?',(r['dst'],)).fetchone()
    if not s or not d:raise Invalid('Only typed candidate-to-candidate domain relations can be promoted')
    ev=e.evidence(r['passage_id'])
    return {'passage_id':r['passage_id'],'quote':r['quote'],'src_kind':s[0],'src_label':s[1],'predicate':r['predicate'],'dst_kind':d[0],'dst_label':d[1],'sha256':ev['sha256'],'source_class':ev['source_class'],'path':ev['path']}


def export_overlay(e,base,plan):
    """Build a new overlay without changing the state or the knowledge directory.

    This is a declared review, not reviewer identity authentication. An operator
    explicitly binds both endpoint IDs and dates. Never infer validity dates.
    """
    overlay=deepcopy(base);validate_overlay(overlay)
    if not isinstance(plan,dict) or set(plan)!={'snapshot','reviewer','decisions'} or plan['snapshot']!=e.snapshot:raise Invalid('Review plan must name the exact snapshot and reviewer')
    reviewer=text(plan['reviewer'],'reviewer',200);decisions=plan['decisions']
    if not isinstance(decisions,list) or not 1<=len(decisions)<=200:raise Invalid('Review plan must have 1–200 decisions')
    entities={x['id']:x for x in overlay.setdefault('entities',[])};rels=overlay.setdefault('relationships',[]);schema=overlay.setdefault('ontology',{})
    seen=set()
    for d in decisions:
        allowed={'kind','id','decision','src_id','dst_id','valid_from','valid_to','recorded_at'}
        if not isinstance(d,dict) or set(d)-allowed or set(allowed)-{'valid_to'}-set(d):raise Invalid('Invalid review decision schema')
        if d['decision']!='accept' or (d['kind'],d['id']) in seen:raise Invalid('Only unique, explicitly accepted decisions are exportable')
        seen.add((d['kind'],d['id']))
        if d['kind']=='candidate':p=candidate(e,d['id'])
        elif d['kind']=='proposal':p=load_proposal(e,d['id'])
        else:raise Invalid('Unknown review source kind')
        ev=e.evidence(p['passage_id'])
        # Do not let the reviewer relabel a compiled summary as original via the export.
        if ev['source_class']!='original' or source_class(ev['path'],overlay.get('source_classes',[]))!='original':raise Invalid('Review requires an original-class anchor in both snapshot and base overlay')
        if ev['body'].count(p['quote'])!=1 or p['sha256']!=ev['sha256']:raise Invalid('Anchor no longer unique or hash does not match')
        types=[_type(p['src_kind']),_type(p['dst_kind'])];pred=_pred(p['predicate'])
        known=DEFAULT_ONTOLOGY.get(pred,schema.get(pred))
        if known and known!=types:raise Invalid('Conflicting type signature')
        if not known:raise Invalid('Predicate must be explicitly declared in the base overlay before fact review; schema approval is a separate act')
        for side in ('src','dst'):
            id=d[side+'_id'];kind=p[side+'_kind'];label=p[side+'_label']
            if not isinstance(id,str) or not re.fullmatch(r'[a-z][a-z0-9_]*:[A-Za-z0-9_.-]+',id) or id.split(':')[0]!=kind:raise Invalid('Reviewer must bind a typed canonical entity ID')
            if id in entities:
                if entities[id]['kind']!=kind:raise Invalid('Conflicting entity class')
            else:
                entity={'id':id,'kind':kind,'label':label,'aliases':[]};entities[id]=entity;overlay['entities'].append(entity)
        start,recorded=iso(d['valid_from']),iso(d['recorded_at']);end=iso(d['valid_to']) if d.get('valid_to') else None
        if end and end<=start:raise Invalid('Invalid time interval')
        rel={'src':d['src_id'],'dst':d['dst_id'],'predicate':pred,'path':ev['path'],'sha256':ev['sha256'],'quote':p['quote'],'reviewer':reviewer,'valid_from':start,'recorded_at':recorded}
        if end:rel['valid_to']=end
        if rel not in rels:rels.append(rel)
    validate_overlay(overlay)
    return overlay
