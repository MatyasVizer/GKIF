# Research decisions implemented in 0.3

15 December 2026. This note distinguishes implemented controls from research ideas and future work. The earlier reading list is in `research-sources.json`. Adapter-specific sources and API details are in `local-model-research.md`.

## The architecture

GKIF treats the model as a proposer. It can suggest what a source means and which vocabulary would express that meaning. It cannot grant its own proposal authority. A person reviews a frozen schema, then individual claims. Publication compiles the active reviewed assertions into a release with a source snapshot and review history.

This is a finite typed schema and ledger. It is not a full OWL reasoner, an RDF database or a universal ontology. The useful unit is a claim whose meaning, supporting text and conditions can be inspected together.

## Discovery before preview extraction

The original regex grammar had no typed coverage in the user's real KB. Adding phrases would still impose that grammar on the source. Ontology learning work instead separates discovery, naming and schema alignment. GKIF now samples captured documents, computes lexical statistics and asks the local model to propose kinds and directed predicates. It freezes the exact result before preview extraction.

The prompts offer broad reference ideas such as a thing, an event, an information artifact, an organization and temporal scope. They do not force every KB into IT categories. Kinds can describe equipment, experiments, legislation, operations or any other domain represented in the source. The host checks a proposed schema's form and route type composition. A person still has to judge whether its concepts are useful and correctly distinguished.

New vocabulary can appear only in a schema proposal. Extraction under that version may report a schema gap but cannot insert a predicate. Edits create a different content digest and require another schema decision. This avoids silent schema mutation.

Applied sources: [Ontology Development 101](https://protege.stanford.edu/publications/ontology_development/ontology101-noy-mcguinness.html), [EDC, EMNLP 2024](https://aclanthology.org/2024.emnlp-main.548/), and [AutoSchemaKG, ACL 2026](https://aclanthology.org/2026.acl-long.942/). Their reported results are not performance evidence for GKIF.

## Keep the conjecture after review

An automatic candidate always retains `NAVIGATION_ONLY` authority. Acceptance creates a separate assertion with the review event, canonical endpoint choices and permitted use. That assertion can enter a published release. Rejection remains recorded when the same model output appears again.

This preserves two histories: how an interpretation arose and why a person accepted or rejected it. Repeated outputs from one model do not become independent evidence. Source anchors determine candidate identity, while separate derivation records retain the model, prompt, request, response and job provenance.

Applied sources: [W3C PROV-O](https://www.w3.org/TR/prov-o/), the [nanopublication assertion/provenance pattern](https://nanopub.net/docs/handbook/nanopublication/) and [trust and approval guidance](https://nanopub.net/docs/handbook/trust-and-approval/). GKIF uses a similar separation in JSON and SQLite. It does not claim formal conformance to those formats.

## Syntax does not establish meaning

Ollama accepts a JSON Schema for structured output. GKIF also validates the response locally. It rejects unknown fields, undeclared predicates, wrong endpoint kinds, missing required qualifiers, invalid references, incomplete responses and prohibited tool output. Valid JSON still says nothing about whether a sentence entails a relation.

Every accepted input quote must select exact text in a supplied captured passage. If the quote occurs more than once, the model must name its 1-based occurrence. The host computes the range and SHA-256. It never silently chooses the first occurrence. This fixes a weakness exposed during development: ordinary names repeat within a passage, so a unique-quote-only rule forced unusably long entity labels or rejected valid mentions.

Applied sources: [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs), [JSONSchemaBench](https://arxiv.org/abs/2501.10868) and [W3C Web Annotation](https://www.w3.org/TR/annotation-model/). The implementation's schema validator supports a bounded subset, not the full JSON Schema standard.

## Identity needs its own decision

Equal names may identify different assets, systems or people. A model does not resolve that problem merely by producing fluent prose. Default identities are local to an exact captured mention, including its passage and character range. Even repeated equal labels in one document stay distinct.

Studio offers existing reviewed matches with the same literal label and kind as suggestions. Selecting a shared canonical ID is explicit. No fuzzy matching, case folding or automatic global merge takes place. This costs review time, but prevents one plausible name match from connecting unrelated parts of the graph.

Applied source: [OpenRefine reconciliation](https://openrefine.org/docs/manual/reconciling), particularly the distinction between candidate matches and reconciliation choices.

## Evidence changes require a visible decision

GKIF retains immutable captured snapshots. A changed document hash makes its earlier anchors stale for current use. An unchanged short quote inside a changed document does not silently inherit its old approval. The surrounding context may have changed.

Reviewers can withdraw an assertion, extract a fresh anchor and publish a new release. Withdrawal and schema retirement make affected current investigations inconclusive immediately, even before a replacement release is published. Historical replay retains the earlier source and review release.

If the source is unchanged but the canonical ID was wrong, an explicit review revision creates a new pending proposal linked to the old decision. The old assertion stays intact. A model run cannot trigger this review revision.

This release does not perform fuzzy anchor relocation or automatic review migration. Those features need their own evidence and review workflow. Exact source retention is the reliable first step.

## A route includes its failures

The route runner uses published, reviewed, positive and asserted source statements. Negative or planned statements remain in the overlay but do not become positive execution edges. Dates are optional because a recording date must not become an invented validity date. When a caller supplies `as_of`, a missing validity start prevents that assertion from satisfying the route.

`all_observed` refers to the published source graph. It never means all facts in the world. The runner records observed branches that stop before the route finishes. One successful branch cannot hide another incomplete branch. `exactly_one` counts distinct canonical entity sequences through the route. Multiple evidence records for the same sequence do not create an extra entity route. Two sequences with different intermediate entities remain distinct even if they reach the same final entity.

Shared qualifiers must agree along a path and across the contract's returned paths. Unknown or conflicting scope cannot be silently combined. A traversal budget protects the process from unbounded expansion. Exhaustion produces an inconclusive result, not a smaller answer presented as complete.

Applied sources: [W3C SHACL](https://www.w3.org/TR/shacl/) for constraint-validation separation and [OWL 2 Primer](https://www.w3.org/TR/owl2-primer/) for the need to distinguish formal assumptions from ordinary missing data. GKIF's finite route contract has its own documented semantics and does not implement either standard in full.

## Trust risks and controls

| Failure | Implemented guard | Remaining limit |
| --- | --- | --- |
| Invented relation | Exact anchoring, declared predicates, pending queue, separate review | A real quote can support the wrong interpretation. |
| Instructions hidden in a source | Data-only prompts, no model tools, fixed loopback endpoint, strict response contract | Prompt wording does not make a model immune. |
| A plan becomes a deployment fact | Polarity, modality and qualifiers persist through publication | The model or reviewer can mislabel them. |
| New predicates alter an existing contract | Frozen schema digest, separate ratification, strict route typing | Reviewers can approve a poor schema. |
| Equal names connect unrelated entities | Mention-local defaults and explicit canonical identity selection | Incorrect human linking remains possible. |
| Edited text keeps old authority | Document-hash staleness and withdrawal/republication | No automatic semantic migration exists. |
| Rejection disappears on rerun | Content dedup and preserved terminal decisions | A different extraction can create another proposal. |
| A successful path hides a missing branch | Dead-end tracking and fail-closed cardinality | A fact never extracted is not an observed branch. |
| A sample looks like complete discovery | Recorded selection/processing coverage and schema-gap observations | Recall requires independent source annotation. |
| A model changes during a job | Installed digest/runtime checks before and after each request | A malicious local service is outside this trust boundary. |
| A review label looks like a signature | Explicit procedural trust profile and local consistency audit | A privileged local user can rewrite state and hashes. |
| Copilot bypasses the intended route | Narrow MCP inventory and agent guidance | Same-user shell access needs OS/service separation. |

Applied defensive reference: [OWASP prompt-injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html). These boundaries do not make arbitrary KB content reliable.

## Ingestion remains a composing workstream

The tool reads local Markdown and checks captured bytes. It can compare snapshots and source passages. It cannot independently verify whether a Confluence export was authorized, complete or current. Preserve the upstream record ID, revision, retrieval time, source URL and original bytes in the ingestion system. Keep summaries identifiable as derived material. A local `source_class` declaration is a label, not authentication.

The review overlay can faithfully report a wrong source. Operational use needs source owners, correction procedures and task-specific acceptance rules in addition to this runtime. ISO and DORA governance questions belong to that wider deployment and management system. No certification or legal compliance claim follows from installing this ZIP.

## Next evidence and remaining work

The next evidence should come from the user's real KB and local model: schema usefulness, missed relations, wrong relations, review time and investigation results. The prototype still needs incremental snapshot processing, protected reviewer identities, authorization-aware source access, formal release migration, retention policy and large-corpus performance measurements. These are explicit remaining stages, not features implied by the graph view.

The short team briefing uses short, direct technical sentences inspired by [ASD-STE100](https://www.asd-ste100.org/). It is not a certified dictionary-conformance assessment. Use this note and the verification report to assess the implementation's limits.
