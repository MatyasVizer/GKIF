# Steward review checklist — ontology proposals

1. Scope a single investigation type with named owner, intended use and exclusions. Start with one service and 5–20 source documents. Retain the original evidence rather than treating a summary as the source.
2. Reconcile against independently exported item IDs, versions, deletions and expected counts. The POC accepts a relative-path/hash manifest, not an upstream API inventory. Record the limitations of that mapping.
3. Review document classification, access and retention before copying any source. All data in a POC snapshot is assumed accessible by its operator.
4. Identify stable service/release/ticket IDs. For display-name collisions, do not merge without evidence. Use `resolve` to surface alternatives.
5. For each proposed relation, inspect the cited original passage and source version. Check direction, endpoint kinds, conditions, exceptions, time interval, record date, and whether it is correlation rather than causal evidence. A literal anchor establishes presence, not meaning. Review unrelated contradictory evidence as well.
6. Define the smallest contract that materially distinguishes correct from incomplete work. Ensure shared entity bindings and all necessary branches are represented. The POC only supports strict unique-path outgoing routes. Real multi-valued dependencies require explicit approved quantifiers, not broader agent autonomy.
7. Keep proposed and reviewed overlays separate. A model may prepare proposals but cannot ratify them. Reviewer strings in the POC are unverified. In production record authenticated reviewer, decision, time, change reference and signed policy artifact.
8. Build and inspect `critical_issues`, `unresolved_links`, `typed_edges`, and manifest reconciliation. Missing or changed anchors require re-review. Verify a known positive, missing-hop negative, outdated version and a conflicting branch.
9. Have an independent domain expert inspect output for missing or incorrect assertions. Never infer root cause from a ready path. Define who may accept a result and how an acceptance can be revoked.
