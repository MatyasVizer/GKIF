# Contract language 0.2

A contract is part of an operator-owned overlay. The model cannot create or change an active contract through MCP. Validate the overlay before building a snapshot.

## Example

```json
{
  "seed_kind": "incident",
  "routes": {
    "change_lineage": {"hops": ["AFFECTS", "DEPLOYED_AS", "CONTAINS_CHANGE", "IMPLEMENTED_IN"], "cardinality": "all_observed"},
    "runbook_evidence": ["AFFECTS", "DOCUMENTED_BY", "HAS_RUNBOOK_TEXT"]
  },
  "bindings": [
    {"left_route": "change_lineage", "left_hop": 1, "right_route": "runbook_evidence", "right_hop": 1}
  ],
  "checks": [{"id": "alternative", "query": "root cause", "limit": 30}]
}
```

This object belongs under the named `contracts` key in an overlay. The example uses `HAS_RUNBOOK_TEXT` from the demo's explicit ontology extension. An array route is shorthand for `exactly_one`.

| Cardinality | Required condition |
|---|---|
| `exactly_one` | One complete declaration-edge sequence; no observed dead ends or exhaustion. Multiple declarations, even for the same node sequence, are conservatively ambiguous. |
| `all_observed` | At least one complete path; every observed eligible branch completes; no exhaustion. This does not establish that the graph contains all real-world branches. |
| `at_least` | `min_paths` from 1 to 20 distinct destination-node sequences; no exhaustion. Dead branches remain visible and are allowed by this explicit contract choice. Duplicate reviewer declarations do not add distinct sequences. |

Hop positions are one-based destinations. Explicit bindings compare sets of destinations at the specified positions, not row-pair joins. Routes that share a predicate prefix also require matching destination sets at every shared position. This is not a general graph query language or a proof of causal relationships. For more complex correlated paths, write an explicit tested domain rule.

Reviewed relationships require a recognized domain and range, original-class source, unique exact quotation, matching SHA-256, reviewer declaration, valid-from date, recorded-at date, and optional valid-to date. `as_of` is the effective date. `known_at` is the recorded-knowledge cutoff and defaults to `as_of`. The system does not authenticate these declarations.

Checks are bounded FTS queries, executed by the server against the pinned local corpus. A truncated check blocks readiness. All returned passage IDs must be acknowledged in `submit.checked_passages`. This proves that the acknowledgement packet matches the server's search result, not that a model read or understood each passage. Zero matches do not establish absence of counterevidence.

Limits: at most 10 routes, 12 hops per route, 20 bindings, 10 checks, 1,000 charged expansions per run, 120 unique citation edges and 200 check acknowledgments. The engine blocks readiness if limits are exhausted or the evidence packet exceeds the acceptance limit. The GUI shows at most three alternative paths for each route; the run record contains the retained paths.

### Machine states

`NAVIGATION_ONLY`: automatic graph, lexical or candidate operations. Never submit as governed evidence.

`INCONCLUSIVE`: missing, ambiguous, incoherent, truncated, or invalid required evidence; or unreconciled supplied inventory.

`READY_FOR_HUMAN_REVIEW`: structural gates passed. No semantic conclusion approved.

`STRUCTURALLY_VALID_FOR_HUMAN_REVIEW`: submission has exact edge quotes and all check acknowledgments. No diagnosis approved.

`REJECTED`: submission incomplete, invalid, or based on candidate navigation.
