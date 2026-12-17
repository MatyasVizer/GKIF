"""Observable data-quality metrics. No metric is a semantic-truth score."""
from collections import Counter
from contextlib import closing
from .common import Invalid, bounded


def report(e):
    db=e.db;status=e.status()
    classes={r[0]:r[1] for r in db.execute('SELECT source_class,count(*) FROM documents GROUP BY source_class')}
    typed=db.execute("SELECT count(*) FROM candidate_edges WHERE rule='controlled_sentence' AND predicate!='MENTIONS_CANDIDATE'").fetchone()[0]
    missing=0;ambiguous=0
    for quote,body in db.execute('SELECT c.quote,p.body FROM candidate_edges c LEFT JOIN passages p ON c.passage_id=p.id'):
        count=body.count(quote) if body and quote else 0
        if not count:missing+=1
        elif count>1:ambiguous+=1
    alias_count=db.execute('SELECT count(*) FROM (SELECT alias FROM aliases GROUP BY alias HAVING count(DISTINCT node_id)>1)').fetchone()[0]
    unknown=classes.get('unknown',0);denom=status['documents']
    reviewed=db.execute("SELECT count(*) FROM edges WHERE basis='review_declared'").fetchone()[0]
    return {'snapshot':e.snapshot,'documents':denom,'source_classes':classes,'source_class_declared_ratio':(denom-unknown)/denom if denom else None,'supplied_manifest_status':status['upstream_inventory'],'critical_ingestion_issues':status['critical_issues'],'unresolved_markdown_links':status['unresolved_links'],'unresolved_wiki_refs':db.execute("SELECT count(*) FROM candidate_edges WHERE predicate='UNRESOLVED_REFERENCE'").fetchone()[0],'candidate_edges':status['discovery']['edges'],'typed_pattern_occurrences':typed,'candidate_anchors_missing':missing,'candidate_anchors_ambiguous_within_passage':ambiguous,'ambiguous_alias_groups':alias_count,'review_declared_edges':reviewed,'semantic_fidelity':'not_measured','upstream_completeness':'not_independently_verified','notice':'Counts are observable local metrics, not assurance probabilities or compliance scores.'}


def compare(e,prior,limit=100):
    from .engine import Engine
    bounded(limit,1,200,'limit')
    with closing(Engine(e.state,prior)) as old:
        before=old.meta['manifest'];after=e.meta['manifest'];added=sorted(set(after)-set(before));removed=sorted(set(before)-set(after));changed=sorted(k for k in set(before)&set(after) if before[k]!=after[k]);
        def signatures(db,table):return {r[0] for r in db.execute(f'SELECT id FROM {table}')}
        a,b=signatures(old.db,'candidate_edges'),signatures(e.db,'candidate_edges')
        return {'previous':old.snapshot,'current':e.snapshot,'added':len(added),'removed':len(removed),'changed':len(changed),'unchanged':len(set(before)&set(after))-len(changed),'added_sample':added[:limit],'removed_sample':removed[:limit],'changed_sample':changed[:limit],'candidate_edges_added':len(b-a),'candidate_edges_removed':len(a-b),'notice':'Snapshot diff is based on captured paths and hashes. Rename detection is not inferred; historical copies remain until governed retention removes them.'}


# Advisory, language-dependent checks, not STE compliance or a semantic model.
import re
QUALIFIER = re.compile(r"\b(?:only if|only when|unless|except(?: when| if)?|must not|shall not|do not|never|not|cannot|must|shall|required|at least|at most|before|after|if|when)\b",re.I)
QUANTITY = re.compile(r"(?<![A-Za-z0-9_.-])[-+]?\d+(?:[.,]\d+)?(?:%|\s*(?:ms|seconds?|minutes?|hours?|days?|EUR|USD|HUF))?(?![A-Za-z0-9_.-])",re.I)
IDENTIFIER = re.compile(r'\b[A-Z][A-Z0-9]{1,14}-[0-9]+\b')

def compare_passages(e,source_passage_id,derived_passage_id):
    if source_passage_id==derived_passage_id:raise Invalid('Use two different passages')
    a,b=e.evidence(source_passage_id),e.evidence(derived_passage_id)
    def missing(pattern):
        left=Counter(m[0].strip().casefold() for m in pattern.finditer(a['body']));right=Counter(m[0].strip().casefold() for m in pattern.finditer(b['body']));return dict(sorted((left-right).items()))
    flags={'qualifiers':missing(QUALIFIER),'quantities':missing(QUANTITY),'identifiers':missing(IDENTIFIER)}
    return {'snapshot':e.snapshot,'source':{k:a[k] for k in ('id','path','sha256','source_class','start_line','end_line')},'derived':{k:b[k] for k in ('id','path','sha256','source_class','start_line','end_line')},'missing_literal_tokens':flags,'status':'REVIEW_REQUIRED' if any(flags.values()) else 'NO_LITERAL_LOSS_DETECTED','notice':'English lexical screening only. A matching token can be used incorrectly; paraphrases can create false flags. Neither result establishes equivalence.'}
