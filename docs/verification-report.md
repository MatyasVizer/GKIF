# Final assembled release verification

**15 December 2026: 124 tests passed** on CPython 3.12.16, Linux x86_64, SQLite 3.55.0.

The full command was `python -m unittest discover -s tests -v`. The captured output is `verification-final.txt`. It includes 51 legacy regression tests, 40 governance/integration tests, 26 model/learning tests, 4 evaluation tests and 3 Studio HTTP tests. Test counts describe checks, not extraction accuracy.

Additional completed checks: JavaScript syntax, unique DOM IDs, static UI event references, repeated/overlapping/Unicode quotation highlighting, and a real local HTTP learning job against a fictional Ollama protocol fixture. The runtime has no third-party Python imports. The package includes a separate demonstration review queue with five pending claims and no automatic approvals.

**Unverified here:** real model inference, model accuracy on the user's KB, Windows execution, CPU throughput/memory use, and interactive browser rendering. No working local browser exists in this environment. Automatic approval review also rejected cloud-browser access to the local Studio session because it could transfer its token and KB-derived content to an external service. No bypass was attempted. Studio's real HTTP workflow, source handling, scripts and DOM wiring were checked without that transfer.

The team briefing is a six-slide PowerPoint with a separate PDF. Its presentation package and all six rendered PDF pages were inspected. That inspection does not replace browser testing of Studio.

---

# Independent verification of GKIF v0.3

**Date: 15 December 2026. Scope: software behavior with fictional source records and a local protocol fixture.**

The independent governance suite contains 40 tests. They pass with CPython 3.12.16 in the Linux build environment used for this release. The suite includes an end-to-end run through the actual CLI and stdio MCP server. That run uses a deterministic local HTTP fixture in place of Ollama inference.

No real language-model extraction result, production KB, authenticated human review, Windows installation or production-scale performance result is represented by these tests. A passing test confirms the behavior described below. It does not estimate extraction accuracy.

## Reproduce the independent checks

From the package root:

```bash
python3 -m unittest tests.test_governance -v
```

On Windows, use an installed supported interpreter, for example:

```powershell
py -3.11 -m unittest tests.test_governance -v
```

The Windows command is supplied for local use; this release's independent test run was on Linux. The runtime has no third-party Python dependency. The tests use temporary directories and loopback HTTP. They do not download a model or call an external service.

Run the complete package suite with:

```bash
python3 -m unittest discover -v
```

The model transport, job lifecycle, Studio and evaluation modules also have their own focused tests. Their results belong to the assembled release run; the count above refers only to the independently authored governance/workflow suite.

## Source diversity

Eight short source documents are stored under `tests/fixtures/v03`:

| Source family | What it exercises |
| --- | --- |
| IT operations | Ordinary incident prose, a release register, a configuration table, a possible explanation and a planned rollout. |
| Manufacturing and maintenance | Inspection requirements, conditional replacement, negated observations, and the same local equipment tag used in two separate workshops. |
| Research and team notes | A planned study, an untested hypothesis, document ownership, an exploratory dataset and a rejected claim. |
| Sparse notes | Fragments that do not support a typed relation, an explicit abstention, and inert HTML-like text containing the word “accepted.” |
| Hungarian notes | Exact Unicode mentions and quotations, with negation and a condition kept in the source. |

Every document is fictional. Tests supply hand-authored extraction responses. The non-English test proves that literal Unicode anchors and dynamic kinds can pass through the software. It does not prove that a particular local model understands Hungarian.

Additional small temporary records exercise specific route and review cases. They are created by the tests, kept outside the shipped source fixtures and removed when each test ends.

## Tested authority and evidence behavior

| Boundary | Observed behavior |
| --- | --- |
| Dynamic vocabulary | New manufacturing, research and support kinds and predicates can be staged without changing the old regex vocabulary. |
| Schema membership | Unknown predicates and kinds are rejected rather than mapped to a similar declared name. Ill-typed routes cannot be ratified. |
| Schema review | A preview can be extracted under a pending frozen schema. Its assertions cannot be accepted until that exact schema is ratified. |
| Model authority fields | Model-supplied reviewer, acceptance state and authoritative hash fields are rejected. |
| Exact evidence | Missing quotations are rejected. Repeated quotations require an explicit valid occurrence number. Undeclared mention references cannot create a candidate. |
| Request scope | Mentions, claim evidence, qualifiers, abstentions and schema gaps must refer to the passages supplied for that extraction request. |
| Qualifiers | A required qualifier cannot be omitted. All supplied claim evidence and qualifier anchors survive publication. |
| Sparse material | An empty extraction with an abstention creates no entity or assertion. |
| Proposal isolation | A pending candidate has `NAVIGATION_ONLY` authority. Acceptance creates a separate reviewed source assertion. Publication is a separate explicit action. |
| Source truth | Review records and positive paths remain labelled as reviewed source statements. Tests do not treat them as operational approval or real-world truth. |

## Tested review lifecycle

Repeated extraction of an unchanged rejected proposal, including after an unrelated document changes the snapshot, preserves the rejection. A new source hash creates a new evidence occurrence; the old record remains visible and stale.

Current stale evidence cannot be accepted or included in a new publication. A reviewer can withdraw an old assertion and accept a newly anchored proposal. The new release excludes the withdrawn assertion, while the old release remains byte-for-byte unchanged and its historical run still replays.

A reviewer can also request an explicit revision of a rejected or withdrawn record when the source bytes are unchanged. This creates a separate pending candidate linked to the old one. It can correct a canonical identity binding without overwriting the old decision. The revision operation is not exposed through MCP. A stale source anchor cannot be copied into a supposedly current revision.

Retiring a schema blocks its active assertions from a new publication. Withdrawing an assertion or retiring its schema also makes default current investigation inconclusive before another publication is made. Historical replay retains the conditions recorded for the original run, including a run that was already blocked by withdrawal or retirement.

The concurrency check starts two reviewers against one revision. Exactly one decision commits; the second receives a conflict. The event chain remains internally consistent. This proves compare-and-swap behavior, not reviewer identity or organizational separation of duties.

## Tested identity and route behavior

Two equal local equipment labels receive separate mention-local canonical identities unless a reviewer binds them explicitly. This applies both across source records and to separate occurrences within one document. The candidate graph also preserves those distinct mentions. Exact lookup reports ambiguity. A canonical identity cannot acquire a different reviewed kind, including when both endpoints of one new assertion are assigned the same ID with incompatible kinds.

Repeated names are common within a passage. The tests supply explicit first and second occurrences for mentions, claim evidence and qualifier evidence. The host computes distinct exact character ranges, occurrence counts and quote hashes, including text that contains Unicode characters. Omitting the ordinal still requires a unique quotation. Zero, negative, out-of-range, boolean, string and null ordinals are rejected. A present null is also rejected for an otherwise unique quotation. Adding occurrence support does not permit model authority fields or unknown schema fields.

Negative, possible, conditional, planned and unknown assertions remain present in a published source-statement record. They cannot satisfy the default positive/asserted route contract.

The route tests cover:

- Type composition through several hops.
- Incompatible environment values along a route.
- An observed branch whose later hop is missing, even when another branch completes.
- `exactly_one` applied to distinct canonical entity sequences, including two paths that converge on the same final endpoint.
- Multiple supporting assertions for the same canonical entity sequence, which do not by themselves create route ambiguity.
- Explicit validity intervals and bounded execution.
- An exhausted traversal budget, which remains inconclusive.
- An expected-snapshot mismatch before publication.
- Historical replay after a source edit or a review-state change.

`all_observed` concerns the qualifying observed graph. It does not prove that the source corpus, extraction, reviewed graph or upstream systems are complete.

## End-to-end CLI and MCP verification

The transport test launches a real GKIF stdio server and a small HTTP server on an ephemeral numeric loopback port. The HTTP server returns prewritten schema and extraction JSON. It contains no model weights and performs no inference.

The test completes this sequence:

1. Index one fictional ordinary-prose record through the CLI.
2. Check the local model inventory through the CLI doctor command.
3. Initialize the stdio MCP session and inspect its advertised tools.
4. Start a full learning job through MCP and poll its persistent status.
5. Observe one pending schema and one pending `NAVIGATION_ONLY` conjecture. Verify its declared model digest and job provenance.
6. Confirm that processing every selected passage still leaves `exhaustive_relation_coverage` false.
7. Record explicit schema and assertion review declarations through the operator CLI, then publish.
8. Use the same MCP session to resolve a reviewed identity, execute the reviewed contract and replay the recorded result.
9. Confirm that a request to publish through MCP is rejected as an unknown tool.

The fixture observes two structured, non-streaming chat requests. No model pull, model creation, model deletion or model tool invocation occurs. This verifies protocol and workflow integration. It is not a substitute for a local compatibility test against the user's installed Ollama version and selected model.

A separate fresh-state smoke test runs `examples/prepare_review_demo.py`. It creates exactly five pending fictional proposals and one pending schema, with zero accepted or published assertions. The planned-release proposal retains its planned modality. The demo does not run a model or approve its own records.

## Limits that the tests do not remove

The reviewer name is a local declaration. A process with the same operating-system privileges can use the operator CLI or change files. Omitting approval tools from MCP is a workflow boundary; it is not authenticated human-only authorization against another process using the same account.

Exact quotation, source hashes and structural schema validity cannot determine semantic entailment or whether the underlying source is correct. The real-KB acceptance check must use a separately annotated gold set, a frozen source snapshot and schema, negative and ambiguous examples, and a reviewer who has not selected only easy predictions.

No extraction precision, recall, CPU inference latency, memory requirement, cross-language accuracy, large-KB throughput, enterprise ACL support, standards certification or operational approval follows from this report. These require their own measured evidence.
