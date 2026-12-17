# First real-KB trial

Automated tests establish program behavior. They do not measure a real model's extraction accuracy. Build a small independent gold set before tuning the model against the KB.

## Select and label the source

Start with a manageable set such as 20 documents and 100 passage contexts. These numbers are a suggested work allocation, not a statistical guarantee. Include short and long documents, tables, old notes, negation, planned events, local abbreviations and repeated names. Include passages with no relevant relation. Keep source documents together when splitting development and evaluation material, so near duplicates do not cross the split.

Ask two knowledgeable people to label source statements independently where possible. Resolve disagreements and record the reason. They must read the source, not just accept the model queue. A queue-only review can measure acceptance rates but cannot find the relations that the model missed.

Freeze a ratified vocabulary for extraction evaluation. Record observed concepts that it cannot express. Measure schema representability separately from extraction precision and recall. If you also evaluate vocabulary discovery, use different held-out documents and judge proposed definitions and coverage separately.

For each complete unit, record the exact passage ID, literal subject and object labels, their kinds, predicate, polarity, modality and qualifiers. Resolve legitimate alternative spans before freezing the set. `complete:false` means the unit is not fully annotated. An empty incomplete unit is never treated as a negative example.

## Scorer format

The gold file has `snapshot`, `schema_id` and `units`. Each unit has:

```json
{
  "passage_id": "CAPTURED_PASSAGE_ID",
  "complete": true,
  "annotator": "local reviewer declaration",
  "unrepresentable_claims": 0,
  "claims": [{
    "passage_id": "CAPTURED_PASSAGE_ID",
    "subject": "I-42", "subject_kind": "incident",
    "predicate": "INCIDENT_AFFECTS",
    "object": "Ledgerdesk", "object_kind": "application",
    "polarity": "positive", "modality": "asserted",
    "qualifiers": {"environment": "production"}
  }]
}
```

The prediction file has `snapshot`, `schema_id` and `claims`. The claims use the same fields. Save model predictions before human acceptance/rejection. Do not filter them to accepted candidates or correct them using the gold labels. The evaluator checks the snapshot/schema metadata match; those metadata are declarations, not authenticated evidence of a particular run. Retain the job manifest and exact attempt files separately.

```powershell
python gkif_server.py evaluate --gold gold.json --predictions predictions.json
```

Precision is TP/(TP+FP). Recall is TP/(TP+FN). A zero denominator produces `null`. Duplicate identical prediction records count once. Unlabelled or incomplete units are excluded and counted. Negation, modality and qualifier differences are mismatches under this strict format.

This scorer measures exact labelled source statements. It does not measure source truth, semantic similarity, entity linking accuracy or root-cause accuracy. Score cross-document identity separately with explicit pairs that should and should not merge. A phrase-span error can be different from a semantic error; inspect both before deciding what to change.

## Compare the investigation workflow

Use the same frozen source set and tasks for ordinary Copilot search and GKIF-assisted investigation. Separate answer quality from route reproducibility. Record whether each result identifies the required facts, preserves conditions, cites the correct passages, reports missing evidence and avoids an unsupported diagnosis.

Record elapsed time, model calls, local inference time, review effort and any Copilot usage figure that the client actually exposes. Do not invent token costs or count initial human review as free. Separate first-build costs from repeated-query costs. Randomize task order where possible and use held-out tasks after tuning.

Include canaries for repeated names, an unchanged quote in an edited document, a negated claim, a planned release, one complete and one broken branch, conflicting environment qualifiers, a rejected proposal repeated by the model, and a withdrawn claim in a published release.

## Return these results

Bring back the model name/digest, runtime version, job coverage, captured errors and a few correct, missed and wrong claims that you may share. Remove private source text before sharing diagnostics outside your approved environment. Studio screenshots can distinguish a layout issue from missing graph structure.

Keep the original snapshot, review release and exact model attempts so each result can be reproduced or inspected. Model regeneration and deterministic route replay are different tests.
