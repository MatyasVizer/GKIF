# Review workflow

1. Mount an approved corpus. Run automatic discovery. Inspect candidate relations and their exact passages in Studio.
2. If a relationship is absent, ask Copilot to call `search` and `evidence`. Then call `propose` with an exact passage ID, exact unique quotation, subject class and label, predicate, object class and label. The tool checks the anchor and type signature. It stores a snapshot-pinned `UNREVIEWED` proposal. It cannot approve it.
3. Determine whether the cited artifact is an original record or a derived summary. Do not mark a summary as original because it contains useful information. Classify sources with the base overlay and rebuild if needed. Review identity, meaning, exceptions, dates and authority. The model cannot authenticate a reviewer.
4. Create a review plan. Use the exact snapshot and candidate edge ID or proposal ID. Supply canonical typed entity IDs and explicit effective and recorded dates. The review plan is a local operator artifact, not an MCP tool argument to an approval service.
5. Export a new overlay. Inspect it. Re-index with the new overlay and independently supplied manifest. Add or refine the reviewed contract in the overlay through the normal change-control process. Restart the MCP server. Retain the previous snapshot subject to data retention policy.

```json
{
  "snapshot": "<64-character snapshot ID>",
  "reviewer": "<authorized reviewer identity declaration>",
  "decisions": [
    {"kind": "candidate", "id": "<candidate edge ID>", "decision": "accept", "src_id": "incident:INC-10001", "dst_id": "service:PAY-API", "valid_from": "2026-01-01", "recorded_at": "2026-03-01"}
  ]
}
```

Use `kind: proposal` for a Copilot proposal ID. The export accepts domain-to-domain typed edges, not generic document/topic/reference links. Document-backed special relations such as `HAS_RUNBOOK_TEXT` remain explicit overlay authoring tasks. Use an existing base overlay with correctly declared source classes. The snapshot and base must both classify the selected anchor as original. The export creates a new file, never overwrites an existing overlay or publishes it.

```powershell
python -m gkif review-export --state C:\protected\gkif-state-v02 --base base-overlay.json --plan review-plan.json --output reviewed-overlay-v2.json
```

The base and output files may contain sensitive evidence. Keep them protected and version-controlled through approved processes. The POC does not enforce separation of duties or verify reviewer identities. Production requires authenticated approvals, independent ownership, source ACLs and signed policy releases.
