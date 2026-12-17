"""Exact, source-level evaluation against a separately labelled small gold set.

Gold annotations must be made from source passages before inspecting predictions.
This scorer never uses a model as the judge and never labels an empty annotation
as a true negative unless the annotator explicitly marked the unit complete.
"""
from .common import Invalid, canonical


def key(claim):
    required = {'passage_id', 'subject', 'subject_kind', 'predicate', 'object', 'object_kind', 'polarity', 'modality', 'qualifiers'}
    if not isinstance(claim, dict) or set(claim) != required:
        raise Invalid('Evaluation claim requires exact fields: '+', '.join(sorted(required)))
    if any(not isinstance(claim[k], str) for k in required-{'qualifiers'}):
        raise Invalid('Evaluation labels must be literal strings')
    if not isinstance(claim['qualifiers'], dict) or any(not isinstance(v, str) for v in claim['qualifiers'].values()):
        raise Invalid('Evaluation qualifiers must be a string-to-string object')
    return canonical(claim)


def score(gold, predictions):
    """Input is a frozen manually annotated object and an independently saved prediction list."""
    if not isinstance(gold, dict) or set(gold) != {'snapshot', 'schema_id', 'units'}:
        raise Invalid('Gold set requires snapshot, schema_id and units')
    if not isinstance(predictions, dict) or set(predictions) != {'snapshot', 'schema_id', 'claims'}:
        raise Invalid('Predictions require a pinned snapshot, schema_id and claims list')
    if predictions['snapshot'] != gold['snapshot'] or predictions['schema_id'] != gold['schema_id']:
        raise Invalid('Prediction snapshot/schema do not match the frozen gold set')
    if not isinstance(gold['units'], list) or not isinstance(predictions['claims'], list): raise Invalid('Expected unit/prediction lists')
    units = {}; truth = set(); unrepresentable = 0
    for u in gold['units']:
        if not isinstance(u, dict) or set(u) != {'passage_id', 'complete', 'claims', 'unrepresentable_claims', 'annotator'}:
            raise Invalid('Gold unit requires passage_id, complete, claims, unrepresentable_claims and annotator')
        if type(u['complete']) is not bool or not isinstance(u['claims'], list): raise Invalid('Invalid annotation completeness')
        if u['passage_id'] in units: raise Invalid('Duplicate gold unit')
        units[u['passage_id']] = u
        if not u['complete']: continue
        if not isinstance(u['annotator'], str) or not u['annotator'].strip(): raise Invalid('Complete units require an annotator declaration')
        if type(u['unrepresentable_claims']) is not int or u['unrepresentable_claims'] < 0: raise Invalid('Invalid unrepresentable count')
        unrepresentable += u['unrepresentable_claims']
        for c in u['claims']:
            if c.get('passage_id') != u['passage_id']: raise Invalid('Gold claim belongs to another unit')
            truth.add(key(c))
    pred = set(); excluded = 0
    for c in predictions['claims']:
        k = key(c); u = units.get(c['passage_id'])
        if not u or not u['complete']: excluded += 1; continue
        pred.add(k)
    tp, fp, fn = len(truth & pred), len(pred-truth), len(truth-pred)
    precision = tp/(tp+fp) if tp+fp else None
    recall = tp/(tp+fn) if tp+fn else None
    per_predicate = {}
    import json
    for predicate in sorted({json.loads(x)['predicate'] for x in truth|pred}):
        g = {x for x in truth if json.loads(x)['predicate'] == predicate}
        p = {x for x in pred if json.loads(x)['predicate'] == predicate}
        per_predicate[predicate] = {'true_positive': len(g&p), 'false_positive': len(p-g), 'false_negative': len(g-p)}
    return {'snapshot': gold['snapshot'], 'schema_id': gold['schema_id'],
            'complete_units': sum(u['complete'] for u in units.values()), 'total_units': len(units),
            'true_positive': tp, 'false_positive': fp, 'false_negative': fn,
            'precision': precision, 'recall': recall,
            'schema_representability': len(truth)/(len(truth)+unrepresentable) if len(truth)+unrepresentable else None,
            'unrepresentable_claims': unrepresentable, 'excluded_predictions': excluded,
            'per_predicate': per_predicate,
            'notice': 'Exact labelled source-statement matching, not real-world truth. Alias/span alternatives must be adjudicated before freezing the gold set. Null means the denominator is zero.'}
