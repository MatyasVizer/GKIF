# GKIF — Governed Knowledge & Investigation Framework

**Version 0.1.0 | Experimental, read-only investigation POC | 11 December 2026**

GitHub Copilot remains the only reasoning model. GKIF is a deterministic Python + SQLite service it can call through local MCP. It imports an existing Markdown knowledge base without modifying it; it needs no model API key, pip install, external vector store, graph database, or network access. The Copilot client/model service is separate and may transmit tool results to its approved provider.

**Important:** this is a single-user, synthetic-data POC, not production-ready or DORA/ISO-certified. It does not authenticate source systems or reviewers, enforce source ACLs, verify semantic entailment, infer a root cause, or constrain tools outside its own MCP boundary. The bundled fixture is fictional. Do not use real confidential bank documents until approved data flows, segregation, access and retention controls are established. Review the code and configuration before starting a local MCP process. Do not bypass enterprise restrictions.

## 1. Try it without Copilot (Windows / Linux / macOS)

Install an approved **Python 3.11+** with standard SQLite FTS5 support. Run from the extracted `gkif-poc` directory. If `python` is not on PATH, use your approved interpreter (on Windows `py -3.11` or `py -3` if applicable). No external Python dependencies.

```powershell
python --version
python -m unittest discover -s tests -v
python -m examples.run_demo --state .gkif-demo
```

The demo builds the fictional corpus, retrieves both a 4-hop change lineage and a 3-hop runbook route, fetches original passages, replays the run and validates the exact edge citations. Expected: `READY_FOR_HUMAN_REVIEW`, `replay_matches: true`, `STRUCTURALLY_VALID_FOR_HUMAN_REVIEW`. No semantic conclusion is approved. One unresolved external-to-corpus link is intentional.

Use individual CLI calls if desired:

```powershell
python -m gkif index --kb examples/kb --state .gkif-demo --overlay examples/overlay.json --manifest examples/manifest.json
python -m gkif call --state .gkif-demo status
python -m gkif call --state .gkif-demo resolve --args '@examples/resolve.json'
python -m gkif call --state .gkif-demo walk --args '@examples/walk.json'
python -m gkif call --state .gkif-demo investigate --args '@examples/investigate.json'
python -m gkif audit --state .gkif-demo
```

`@file` avoids PowerShell JSON quoting problems. `index` returns exit code 2 for critical ingestion issues but still publishes a diagnostic snapshot; a typed investigation on that snapshot is inconclusive. Malformed policy/configuration, failed publication, or invalid CLI/MCP arguments fail explicitly. A diagnostic `INCONCLUSIVE` investigation is a normal result, not a CLI crash; inspect its status field.

## 2. Connect Copilot (native harness in VS Code)

After the demo, generate a configuration with **absolute** interpreter, launcher and state paths. The generator prints JSON; it does not edit your settings:

```powershell
python -m gkif config --state .gkif-demo
```

The output has a top-level `mcpServers` object with a `gkif` entry, `type: stdio`, a Python command and absolute launcher/argument paths. In the current Copilot harness, merge the entry into a workspace-root `.mcp.json` or your approved Copilot user configuration (`~/.copilot/mcp-config.json`, or `$COPILOT_HOME/mcp-config.json`). Never overwrite existing server definitions. Use **Chat: Open Customizations > MCP Servers** or **MCP: Add Server** to confirm availability in the chosen harness. Workspace config and organization policies may differ. The official configuration reference is https://code.visualstudio.com/docs/agents/reference/mcp-configuration .

For an older editor-managed Local harness only, use `python -m gkif config --state .gkif-demo --format legacy`, then merge the `servers` entry into `.vscode/mcp.json`. Do not enable both definitions simultaneously. Microsoft's December 2026 documentation recommends the native Copilot configuration; the legacy harness is being retired.

Open the workspace that contains `.github/agents/gkif-investigator.agent.md` (or copy the file to the actual workspace's `.github/agents` folder after reviewing it). Select **GKIF Investigator** and an approved model from the model picker. The agent's tool list requests `gkif/*`; inspect the effective tool inventory and do not assume tool restrictions are guaranteed. Trust only reviewed code and approve specific local tool actions per policy.

First connectivity prompt:

> Use the GKIF MCP `status` tool. Tell me the snapshot ID, number of documents, and available contracts. Do not answer from files or memory.

Then use:

> Investigate INC-10001 using the `incident_triage` contract as of 2026-06-01. Use the canonical incident entity, not the similarly named document or identifier. Fetch each required evidence passage, preserve the retry exception, state the unknown root cause, replay the run, and submit the exact edge citations. Report the run ID, structural gate status, and limitations. Do not modify the repository.

Inspect actual MCP calls in Copilot, then run `python -m gkif audit --state .gkif-demo`. A confident text answer without actual tool calls is not a successful UAT. If a local server is disallowed by enterprise policy, stop and seek approval. The included CLI is an offline functional test, not a workaround to circumvent policy.

**Tested here:** Python 3.13 on Linux, unit/integration tests and real stdio JSON-RPC subprocess. **Not tested here:** your Windows installation, actual Copilot/Opus client, or corporate enterprise policy. The MCP implementation is a minimal, dependency-free tools-only subset supporting protocol negotiation for listed 2024/2025 versions; it is not the official SDK or a conformance-certified server. No HTTP, sampling, resources, progress streaming, or cancellation execution support. Use a reviewed official SDK adapter for a production rollout if appropriate.

## 3. Mount on your colleague's Markdown repository

Keep GKIF in a separate folder (e.g. `tools/gkif-poc/`) or a separate checkout. The Markdown corpus is read-only. Point only to the actual knowledge folder, not the whole repo. Keep state outside the knowledge folder, preferably an approved protected location outside the repository. Do not commit snapshots, audit files, local paths, private overlay, or source manifests containing internal paths. Merge the agent/config files manually; no existing code needs replacing.

```powershell
# Example paths only: replace both with authorized local folders.
python -m gkif index --kb 'C:\path\to\authorized-markdown' --state 'C:\path\to\protected-gkif-state'
python -m gkif call --state 'C:\path\to\protected-gkif-state' status
python -m gkif config --state 'C:\path\to\protected-gkif-state'
```

Without an overlay or manifest, this already gives lexical search, exact alias resolution, stable source passages, and a graph of explicit Markdown links / ticket-key mentions / filename-title key candidates. All documents default to `unknown`. A `doc:relative/path.md` ID is canonical; a `key:PAY-1234` is a navigation identifier. It is not necessarily a unique Jira entity. The agent can `walk` from either, following typed navigational relationships, including incoming links if requested. `walk` records BFS discovery paths and is bounded by hop/edge limits. Use source snippets rather than entire file dumps.

This mode **cannot certify semantic correctness, original-source completeness, or a governed investigation contract**. It is useful on day one; it does not invent an ontology from summaries. For governed paths, add a small operator-maintained overlay and independent manifest as described below. Restart MCP after rebuilding to pin the new snapshot; use `--snapshot <hash>` for an approved historical snapshot. A running server never switches its snapshot automatically. Historical copies require approved retention and revocation rules.

## 4. Add a reviewed ontology / contract gradually

Inspect `examples/overlay.json`. It is JSON, not AI instructions. It contains:

- `source_classes`: path-glob declarations (`original`, `derived`, `unknown`). `original` must mean an independently checked original-source capture; a generated summary is never promoted merely to make a test pass.
- `entities`: `{id, kind, label, aliases}`. IDs use `kind:local-id`. Duplicate aliases return all candidates, not a guessed match. `doc:` and `key:` are reserved.
- `ontology`: additional predicate -> `[source_kind, target_kind]` signatures (default domain predicates are in `gkif/index.py`). `LINKS_TO`, `MENTIONS` and `DEFINED_IN` remain navigation-only.
- `relationships`: `{src, predicate, dst, path, sha256, quote, reviewer, valid_from, valid_to?, recorded_at}`. `path` is relative to KB. Quote must occur verbatim and unambiguously within a bounded passage of a source classified original. SHA-256 is of the actual raw Markdown bytes. Validity dates use `[valid_from, valid_to)`, and `recorded_at` limits historical visibility. Reviewer is an unauthenticated declaration in this POC; actual review must occur outside the engine.
- `contracts`: named, server-owned `{seed_kind, routes}`; each route maps a name to 1–12 ordered, typed outgoing predicates. Every route must be satisfied, unique and fully explored within budget. The POC is conservative: incomplete competing branches and multiple complete paths are inconclusive. Real many-to-many contracts will require explicit cardinalities, selectors, quantifiers and approved branch handling.
- Optional `preservation_checks`: `{source_path, source_sha256, derived_path, literal}`. The named source must contain the verbatim literal and be original; the named derived document must retain it verbatim. Useful as a controlled qualifier canary, not paraphrase/entailment validation.

`manifest.json` maps expected relative Markdown paths to lowercase SHA-256 hashes from an independent export inventory. An inventory generated from the same incomplete folder proves only local consistency; it cannot detect upstream omissions. No manifest -> typed contract gate stays inconclusive. A manifest and overlay must be steward-controlled, not silently rewritten by Copilot. For a disposable demo see `examples/make_demo.py` (it generates synthetic fixtures only).

Build using `--overlay <approved.json> --manifest <expected.json>`. Review all diagnostic issues. To add a relationship, find the actual source passage using `search` and `evidence` and require review of its meaning and date, not just the presence of the literal. If source bytes change, re-review and publish new anchors; don't blindly update hashes. A sidecar built by Copilot is a proposal, not authority. `docs/overlay-review.md` has a review checklist.

## 5. Tool contract

| Tool | Purpose |
|---|---|
| `status` | Snapshot, index quality, contracts and a bounded issue sample |
| `resolve(query, limit?)` | Exact alias matches; ambiguity flag |
| `search(query, limit?)` | SQLite FTS5 BM25 candidate passages, bounded output |
| `evidence(passage_id)` | Exact normalized passage, path, raw byte hash, line/character span and source class; verifies retained bytes and span |
| `walk(seed, depth?, max_edges?, direction?, predicates?)` | Bounded deterministic BFS navigation; shortest-discovery paths; explicitly not a temporal or causal gate |
| `investigate(contract, seed, as_of, known_at?, max_expansions?)` | Pinned, typed contract; all routes, anchor checks, branch ambiguity, temporal visibility and completeness gates; persisted run |
| `run(run_id)` | Read and integrity-check stored investigation |
| `replay(run_id)` | Recompute typed contract and compare run ID |
| `submit(run_id, findings, hypotheses?)` | Exact edge/quote coverage only; rejects invalid or incomplete reports; free-text hypotheses remain unverified |

Limits: max 2 MiB per file; UTF-8/UTF-8 BOM; hidden paths and symlink directories excluded, symlink files rejected; 1,400-character passages with line/offset spans; ordinary Markdown inline links and uppercase ticket-like keys only (not a full Markdown or URL/Jira parser); no external links followed; max 30 search results, 12 walk hops/200 edges, 10 contract routes/12 hops, 1,000 candidate/lookup expansions per investigation. Source classification and date rules are operator declarations. A path budget is a resource bound, not a completeness guarantee. `walk` is a navigational BFS, not enumeration of all alternative paths.

## 6. Re-run the experiments

```powershell
python -m benchmarks.run --chains 50 250 1000 --cases 50 --output benchmarks/my-results.json
python -m benchmarks.deep --chains 1000 --depth 12 --cases 50 --output benchmarks/my-deep-results.json
```

The shipped `benchmarks/results.json` and `benchmarks/deep-results.json` are real results from the build environment. The corpus is intentionally templated and graph-friendly: links and reviewed edges are supplied; graph methods receive the resolved seed; lexical receives text. It compares deterministic retrieval only, not Copilot models, token use, or human diagnosis. Use `docs/uat-plan.md` for a controlled native Copilot comparison on held-out, approved cases. Do not treat the synthetic result as a forecast of enterprise performance.

## 7. State and audit

The state directory contains immutable-by-convention SQLite snapshots (retained raw bytes plus normalized text), a local checksum, `current.json`, content-addressed runs/reports and a hash-linked `audit.sqlite` ledger of valid dispatched MCP calls (including tool errors) and successful CLI calls. Audit entries hold argument/result digests rather than payloads. Complete typed runs retain parameters and paths; exploratory tool calls require separately captured input to replay. Local checksums detect accidental corruption; a same-user attacker can change state/checksums and delete audit tails. Use external signed checkpoints, append-only protected storage, identity and approved retention for production. A ledger failure suppresses a successful MCP tool result, although a run file may already have been written. The MCP process has the user's permissions; this is not a filesystem sandbox or cross-user ACL system.

The server does not mutate sources, execute remediation, call model APIs, or make external network requests. MCP outputs do cross the Copilot trust boundary; enterprise authorization is required. Do not assume prompts or tool allowlists enforce all agent behavior. Local policy must control actual process, model, tools, data and downstream report acceptance. See the specification PDF for target-state control requirements and a standards crosswalk.
