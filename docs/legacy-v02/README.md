# GKIF Studio / 0.2.0

**Governed Knowledge & Investigation Framework** is a local, model-independent proof of concept for Markdown knowledge bases. GitHub Copilot calls it through MCP. The framework indexes documents, builds candidate graphs, traces evidence, records investigations and applies operator-defined contracts. Studio displays the graphs and source evidence.

**Status:** single-user research POC. Use synthetic or explicitly approved data only. No ISO certification, DORA compliance conclusion, upstream authorization integration, or autonomous production actions. A candidate is not a fact. Structural readiness is not a verified diagnosis.

## Start in 3 minutes

Requires Python 3.11+ with SQLite FTS5 (included in normal CPython builds) and a modern browser. No third-party Python packages, model keys, Node, or Internet connection are required for normal runtime. Open a terminal in the extracted `gkif-poc` directory.

```powershell
python -m unittest discover -s tests -v
python -m examples.run_demo --state .gkif-demo-v02
python -m gkif studio --state .gkif-demo-v02
```

The first command runs all tests. The second builds a synthetic reviewed graph and records an investigation. The third starts Studio on `127.0.0.1:8765` and opens your browser. Keep the terminal open. To stop it, press Ctrl+C. If the browser does not open, copy the complete URL (including the launch token after `#token=`) from the terminal. Use `--port 0` to choose an available port. Use `--no-browser` if opening a browser is restricted. Do not share the launch token.

On Windows you can also run `START_DEMO.cmd`. It uses `python` on PATH. It does not install software or change system settings.

### Mount your own Markdown knowledge base

Use a new state directory outside the knowledge directory. Do not use a previous v0.1.0 snapshot; rebuild from the original Markdown with this release.

```powershell
python -m gkif studio --kb "C:\approved\knowledge-base" --state "C:\protected\gkif-state-v02"
```

Studio starts an index build and updates its progress. During discovery it shows a bounded candidate preview, if the build lasts long enough to poll it. Select **Re-index knowledge** after the knowledge base changes. The builder does not modify the Markdown files. The state directory contains copies of the Markdown, graph data, proposals and investigation records. Protect it as you would the original data. Use a single authorized user and filesystem permissions. No source is classified as original by default.

Alternatively, index separately:

```powershell
python -m gkif index --kb "C:\approved\knowledge-base" --state "C:\protected\gkif-state-v02"
python -m gkif studio --state "C:\protected\gkif-state-v02"
```

The source adapter reads `.md` and `.markdown` files, up to 2 MiB per file. It skips hidden paths and does not follow symlinks. It captures normalized passages and original bytes. It does not call Jira, Confluence, GitHub or Bitbucket. Local snapshots do not establish completeness of the upstream systems. A source-class declaration is not authentication.

## Connect GitHub Copilot

Run this from the extracted directory:

```powershell
python -m gkif config --state "C:\protected\gkif-state-v02"
```

The output is a native Copilot MCP configuration. Merge the `gkif` entry into your approved Copilot global MCP settings (`$COPILOT_HOME/mcp-config.json` or `~/.copilot/mcp-config.json`) or workspace `.mcp.json` if allowed. Do not overwrite other server entries. VS Code's **Chat: Open Customizations > MCP Servers** can add a command/stdio server as well. Choose the Copilot harness and the intended execution host. For the older editor-managed Local harness only, use `python -m gkif config --format legacy --state ...`; its format is `servers`, not `mcpServers`. See the VS Code official reference in `docs/references.md`.

The generated command uses the absolute Python executable and `gkif_server.py` path. It works from another working directory. Restart the MCP server after a new snapshot is published; its existing process is pinned to its original snapshot. A `--snapshot` option pins a specific snapshot explicitly. The GUI can follow the latest snapshot independently. Always compare snapshot IDs.

Copy `.github/agents/gkif-investigator.agent.md` into the repository's `.github/agents` directory if your organization permits custom agents. Select **GKIF Investigator**. The tool namespace is `gkif/*`. Confirm the actual tool inventory. If enterprise policy blocks MCP or custom agents, do not bypass it. Ask the administrator to approve the integration.

### First Copilot prompt (automatic graph)

> Call GKIF status and catalog. Use assist to investigate INC-10001. Read the source passages for the graph paths and lexical rescue hits. Return the run ID, source paths, missing routes and hypotheses. Do not treat candidates as facts. Use the same snapshot. Do not modify the repository.

### First Copilot prompt (reviewed demo)

Use the synthetic demo state in the generated configuration. Then ask:

> Call GKIF status. Investigate canonical incident:INC-10001 with incident_triage as of 2026-06-01. Read every required evidence passage. Replay the run. Submit all exact edge/quote citations and any required checked_passages. Keep hypotheses separate. Return the run ID, structural result, unresolved obligations and source references. Do not claim root cause or perform a production action.

The CLI can invoke the same tools without Copilot:

```powershell
python -m gkif call status --state .gkif-demo-v02
python -m gkif call catalog --state .gkif-demo-v02
python -m gkif call assist --state .gkif-demo-v02 --args '@examples/assist.json'
python -m gkif call investigate --state .gkif-demo-v02 --args '@examples/investigate.json'
python -m gkif call quality --state .gkif-demo-v02
python -m gkif audit --state .gkif-demo-v02
```

Use `@file` to avoid PowerShell JSON quoting problems. `python -m gkif --help` lists the commands.

## Three graph layers

| Layer | Contents | Interpretation |
|---|---|---|
| Enterprise domain | Documents, identifiers, topics, typed entity candidates, reviewed declarations | Candidate relationships require review. Navigation links indicate references. |
| Evidence and provenance | Reified assertions, source passages, documents, captured hashes, extraction basis | A source anchor verifies local text, not factual truth. |
| Investigation | Run records, seed, route obligations, steps, evidence edges, fallback searches and checks | Playback shows the recorded route, not a model's hidden reasoning. |

Use the basis filter, search, node list, drag, scroll zoom and Fit graph. Double-click a node to focus its neighborhood. Select an edge or node and inspect its exact source. Choose a previous snapshot or investigation run. The graph display is a bounded projection (up to 180 nodes / 260 edges), not the full graph. The side panel displays the candidate and reviewed schema, local quality metrics, and Copilot proposal queue. Rebuild uses a writer lock. If the process crashes, inspect the PID and remove `index.lock` only after confirming that no build is active.

## Automatic discovery and assurance states

GKIF uses literal Markdown references, ticket IDs, wiki links, headings, simple typed fields and a small controlled English grammar. Examples:

```markdown
# Service PAY-API
service: PAY-API
Service PAY-API depends on service LEDGER-API.
Service PAY-API is owned by team PAY-OPS.
Service PAY-API is documented by runbook RB-102.
```

Candidate identities use exact type and literal labels, not fuzzy entity merges. Equal labels in different systems may still refer to distinct entities. No automatic decision about identity is authoritative. The candidate class counts and type signatures are observed instances plus a fixed grammar. They are not a complete learned ontology. The tool can navigate ordinary prose via lexical search even when no typed relationship is discovered. The extractor is English-oriented and can miss paraphrases or incorrectly classify ambiguous statements. It skips recognized fences and indented code for typed extraction, but is not a complete CommonMark parser.

The `assist` tool identifies an explicit incident key, attempts a built-in typed route, and searches for candidate evidence if a route is missing. It never silently fills missing graph relationships. Use `candidates` with a kind filter to resolve a literal, `trace` to use an exploratory template, `explore` to follow candidate edges, and `walk` for normal Markdown links and identifiers. `catalog` reports discovered classes and templates. Every candidate run is `NAVIGATION_ONLY`.

`propose` enables Copilot to suggest a new type or relationship from any exact indexed passage. It stages an unreviewed proposal. It cannot change the active ontology or satisfy a reviewed contract. See `docs/review-workflow.md` for explicit promotion.

`compare_passages` screens for missing English qualifiers, quantities and IDs. It is advisory and does not establish semantic equivalence. `quality` reports local acquisition and anchor metrics. `compare` compares snapshots by paths and hashes. Use a source inventory exported independently from the upstream systems, not a self-generated inventory of only the downloaded files.

## Reviewed contracts

The synthetic overlay in `examples/overlay.json` contains reviewed declarations, source classifications and an investigation contract. Build your own overlay and independent manifest only after authorization:

```powershell
python -m gkif index --kb "C:\approved\knowledge-base" --state "C:\protected\gkif-state-v02" --overlay "C:\approved\overlay.json" --manifest "C:\approved\manifest.json"
```

`manifest.json` maps relative file paths to SHA-256 digests. The framework checks this supplied inventory. It cannot authenticate it. See `docs/contract-language.md` for route cardinalities, binding and check syntax. The `investigate` tool requires a named server-owned contract, canonical seed and date. The independent gate checks acquisition, inventory, route and anchor conditions. `READY_FOR_HUMAN_REVIEW` is structural only. `submit` checks exact quote coverage and acknowledgment of configured search passages. It cannot verify the content of a free-text diagnosis. Human semantic review is still mandatory.

## Benchmarks and tests

```powershell
python -m benchmarks.discovery --chains 1000 --distractors 5000 --cases 50
python -m benchmarks.run --chains 50 250 1000 --cases 50 --distractors-per-chain 5
python -m benchmarks.deep --chains 1000 --depth 12 --cases 50
```

Results are in `benchmarks/*-results.json` and `benchmarks/results.json`. The new discovery benchmark builds the index without an overlay. It measures gold document coverage under controlled grammar and a paraphrase shift. Hybrid rescue restores recall in the synthetic shift cohort but does not restore graph completeness. These tests are not Copilot inference benchmarks. Use the UAT plan to compare native agentic search against GKIF on your actual data.

The standard-library tests cover acquisition, contracts, candidates, promotion, replay, local HTTP API, access token, and graph projections. The optional offline browser rendering test requires Playwright and Chromium (development only). The environment used to build this release blocked direct browser navigation to localhost; API integration and offline UI rendering were tested separately. The actual corporate VS Code/Copilot client and Windows installation require your UAT.

## Documentation

- `docs/GKIF_v0.2.0_specification.pdf`: architecture, rationale, research, controls, test results and operating guidance.
- `docs/control-matrix.md` and `docs/controls.json`: traceable POC controls and remaining gaps. No certification claim.
- `docs/contract-language.md`, `docs/review-workflow.md`: schema, review and enforcement.
- `docs/uat-plan.md`: comparative Copilot protocol, baseline controls, acceptance metrics.
- `docs/security.md`: trust boundaries, limitations, and deployment gates.
- `docs/references.md`: research and standards sources.
- `docs/test-results.txt`: release test evidence.

Keep the code, source inventory, contract overlay, model configuration and evaluation corpus versioned. Keep raw production data and local state out of a shared repository. Do not commit credentials or launch tokens.
