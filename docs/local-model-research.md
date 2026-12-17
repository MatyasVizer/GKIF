# Local model adapter: research, implementation and limits

Research checked on 15 December 2026. Runtime code is in `gkif/local_model.py` and `gkif/learning.py`.

## What this release implements

GKIF can call a separately installed Ollama service on `127.0.0.1`. It uses the Python standard library. It does not install Ollama, download weights, fine-tune a model, create embeddings, or update the source KB. “Learning” means proposing a domain schema and extracting reviewable source assertions.

A full learning job captures one indexed snapshot, samples diverse documents, collects lexical statistics, asks the local model for a domain schema, validates and freezes that proposal, then extracts a navigation preview under its exact content. A separate human action must ratify that schema before an assertion can be accepted. The worker has no review or publication calls. Every automatic candidate remains `NAVIGATION_ONLY`.

The discovery sample uses source class, first path component, document and passage position. Headings, identifier frequencies and frequent words are computed from captured text. These statistics rank clues; they do not prove entity identity or meaning. A few broad categories are prompt guidance, not a mandatory IT vocabulary. The model can propose new kind and predicate names within the host's data contract.

Extraction supplies the full target passage and the document title. It adds the preceding and following captured passages when the configured context budget permits. It records omitted context. It never silently shortens an extraction target. All request passage IDs are allowlisted at the governance boundary.

The model copies exact quotes. For a repeated quotation, it can supply an optional 1-based `occurrence` on a mention, evidence item or qualifier. The host verifies that occurrence, including overlapping exact matches, and computes its offsets and hashes. Omitted occurrence is valid only for a unique quote. An occurrence selector identifies text; it does not resolve semantic identity or grant authority.

## Offline boundary

“Local” here means **no external network from GKIF's model adapter; numeric loopback HTTP is permitted**. The client uses `http.client`, not a proxy-aware HTTP stack. Only `/api/version`, `/api/tags`, `/api/show` and `/api/chat` are callable. It does not follow redirects, send tools, call model pulls, or fall back to another provider.

The Ollama process is a separate trust boundary. Configure `OLLAMA_NO_CLOUD=1`, or the documented `disable_ollama_cloud` server option, and restart Ollama. For an enforced no-egress deployment, also apply the organization's host/network controls and pin runtime/model artifacts. GKIF does not change those host controls and cannot attest to them. Local model inventory metadata is not proof that the host has no external connections. Ollama's FAQ also describes automatic updates on macOS and Windows. [2]

Before a chat, the client checks the installed model list, requires a full SHA-256 digest, rejects cloud-style names and remote-model metadata, and inspects the chosen model's details. It checks runtime and model identity again after the response. A client/job pins the first observed digest and runtime version; a change quarantines output. These checks detect observed changes. They are not protection against a malicious local service or every concurrent model-replacement race. [3, 4]

## Request contract and context limits

Requests use `/api/chat`, `stream:false`, a JSON Schema in `format`, and no tools or media. The output schema and predicate definitions also appear in the prompt. Ollama documents structured output and independent validation; GKIF performs both shape checks and the separate governance checks. [1]

The current official request type also defines `truncate` and `shift`. GKIF sends both as false. Older runtimes can ignore unknown request fields. This release therefore also applies a conservative UTF-8 byte budget, reserves 512 units for prompt framing, and reserves the declared output budget. It rejects a request that does not fit rather than retrying with less source text. It checks an advertised model/serving context limit when available. It does not include a model-specific tokenizer, prove that all input reached the model, or claim exhaustive extraction. Attempt provenance explicitly sets `input_consumption_verified:false`. [5]

Default generation settings are `temperature:0`, `seed:42`, `num_ctx:16384`, and `num_predict:4096`. The Python client accepts explicit bounded overrides for these four settings. Low temperature and a seed are repeatability aids, not a promise of identical model output across runtimes and hardware. Replaying a saved output is different from generating it again.

The supported validator is a deliberately small JSON Schema subset: objects, required/allowed fields, arrays, primitive types, enum, bounds and fixed identifier patterns. References, arbitrary regexes and unknown schema keywords are rejected. This is not a general JSON Schema implementation. The host separately checks declared kinds/predicates, route composition, references, exact anchors, qualifier preservation and schema ratification. Valid JSON and valid quotation hashes do not establish that a claim follows from the source.

## CPU runtime and deadlines

The learning job's default total deadline for one chat operation is 180 seconds. This includes metadata checks, inference and postflight identity checks. On a slower CPU, set an explicit larger limit before starting GKIF:

```bash
export GKIF_OLLAMA_TIMEOUT_SECONDS=900
```

PowerShell:

```powershell
$env:GKIF_OLLAMA_TIMEOUT_SECONDS = "900"
```

The allowed interval is 30–1800 seconds. The selected value is recorded in the job. The inventory-only `doctor` check has its own maximum of 10 seconds. A total deadline also stops an HTTP peer that dribbles response bytes without completing. Cancellation is checked between requests; the current bounded call may finish and record navigation proposals. No subsequent request starts after cancellation is observed.

A deadline does not estimate model performance. There is no automatic model switch, provider fallback, retry or context reduction. A failed request and its diagnostics remain visible. Three consecutive recoverable output failures stop a job; a transport, identity or context failure stops it immediately. Earlier navigation candidates remain available for inspection.

## Persistent jobs and provenance

Each state directory has one OS-backed learning lease. A live job holds that lease; another process cannot start a second learning writer in the same state. The OS releases the lease when its process stops. The next status/list/start operation identifies unfinished jobs as `interrupted`. It does not resume or approve them automatically.

State layout:

```text
learning/jobs/<job-id>.json
learning/jobs/<job-id>.cancel
learning/attempts/<job-id>/discovery_sample.json
learning/attempts/<job-id>/selection_manifest.json
learning/attempts/<job-id>/<attempt-id>.request.json
learning/attempts/<job-id>/<attempt-id>.json
learning/attempts/<job-id>/<attempt-id>.outcome.json
```

Prepared inputs are saved before a call. Completed attempt records retain model input, bounded exact HTTP response bytes in Base64, parsed response, exact model content, runtime/model metadata, generation settings and hashes. The HTTP trace records the exact canonical request bytes actually sent. Oversized or interrupted responses retain only bytes obtained within the resource limit and are explicitly marked incomplete; no complete-response hash is claimed for a retained prefix.

The host computes source, passage, quote and request/response hashes. The model never supplies authority metadata. The governance ledger stores a compact provenance reference and the SHA-256 of the completed attempt file. A separate outcome file records staging or deterministic validation failure, so completing the outcome does not alter the referenced model-attempt bytes. Local state contains source text and model output; handle it under the same access and retention rules as the indexed KB.

The polling record retains the most recent 200 attempt summaries and the first 200 selected IDs, with explicit truncation flags. The complete selection manifest and every attempt remain in separate files. Exact total counters are not truncated. This keeps status polling and cancellation usable during larger jobs. Token and duration totals include only values reported by the runtime; separate counters expose missing metrics.

Successful empty output, explicit model refusal, invalid output, abstention, schema gap, invalid anchor and request failure are different states or counters. A possible refusal expressed as unstructured text is recorded as such in diagnostics; it is not assumed to be a valid structured abstention.

## Coverage is explicit

The default maximum is 100 selected target passages. `max_passages=0` means all indexed passages. Positive limits select a deterministic diverse subset. Discovery sampling and extraction selection are separate and are recorded separately.

`attempted` counts target requests started. `completed` counts batches whose parsed output was sent through deterministic governance checks, including successful empty output and batches containing individually rejected claims. `failed` counts failed attempted batches. `preparation_failures` counts targets that could not form a permissible request. Invalid claims and validation errors have separate counters. `unprocessed` means total indexed targets minus completed batches; `unattempted` means total minus attempted requests. Adjacent context can yield duplicate source candidates; it does not make an unselected passage an exhaustively processed target.

Processing every target is not a claim that every fact was extracted. `exhaustive_relation_coverage` remains false. The source KB itself can be incomplete or wrong. A job that finishes against an older retained snapshot records that its snapshot is no longer current, and governance blocks stale assertion acceptance/publication according to its policy.

## Verification performed

Tests use a hand-authored local HTTP protocol fixture and synthetic Markdown. They verify fixed endpoints, proxy independence, remote/digest checks, bounded transport, completion errors, strict JSON and schema checks, exact attempt provenance, arbitrary domain kinds, pending-schema previews, adjacent context, rejection/dedup behavior, cancellation, cross-process locking, interrupted-job reporting and source-change handling. An independent test also exercises the real CLI and stdio MCP interfaces through explicit review, publication, route execution and replay.

No installed Ollama runtime or model was available in this execution environment. No real inference, model accuracy, hardware suitability, throughput or memory benchmark is claimed. Run the provided gold-set protocol on the actual KB before selecting a model or comparing total investigation cost.

## Primary sources and decisions

1. **Ollama — Structured Outputs; Generate a chat message.** [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs), [Chat API](https://docs.ollama.com/api/chat). Read schema requests, independent validation, completion fields and runtime options. Decision: constrain output and validate again; require a complete `done:true`, `done_reason:"stop"` response.
2. **Ollama — Local FAQ.** [FAQ](https://docs.ollama.com/faq). Read cloud disabling, loopback binding, updates, context settings and proxy guidance. Decision: fixed numeric loopback plus explicit deployment assumptions; no claim that application settings attest to OS-level isolation.
3. **Ollama — List models; Show model details.** [Tags API](https://docs.ollama.com/api/tags), [Show details](https://docs.ollama.com/api-reference/show-model-details). Read installed digests, quantization, model metadata and thinking capabilities. Decision: pin digest/runtime; disable thinking only if model metadata explicitly advertises `false` as supported.
4. **Ollama — official API type and OpenAPI definitions.** [API types](https://github.com/ollama/ollama/blob/main/api/types.go), [OpenAPI](https://github.com/ollama/ollama/blob/main/docs/openapi.yaml). Read remote-model fields, local manifests, capability metadata and request/response shapes. Decision: reject remote fields in both inventory and selected-model detail; retain exact runtime identity.
5. **Ollama — chat prompt implementation and request types.** [Prompt code](https://github.com/ollama/ollama/blob/main/server/prompt.go), [Request types](https://github.com/ollama/ollama/blob/main/api/types.go). Read context truncation behavior and `truncate`/`shift` controls. Decision: request no truncation/shift, bound data independently, report that input consumption is not independently verified. These are current upstream sources, not evidence that every installed release supports every field.

