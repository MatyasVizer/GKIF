# kblayer module contract

Written by the lead on 2026-12-22 so that several teams can build in parallel. Read this, `store.py` and `model.py` before writing code. The plan this implements and the design reasoning are internal notes and not published.

## What the product is

A local layer a coding agent uses while it works on a repository estate. It orients the agent (service, path, endpoint, configuration key or error string to the documents that concern it), tells the agent what it is looking at (probable source, whether checkable values match, conflicts, what was not checked), and records what the agent was shown. Every statement comes from code. No model is called anywhere in this build.

## Rules for every team

1. **Python 3.12, standard library only.** Run with `py -3.12`. No third-party imports, including in tests.
2. **Never import the `gkif` package.** It is frozen. If you port a function from it, copy it and name the origin in a comment.
3. **Never write into a scanned root.** All state lives in the state directory, which must be outside every root (`store.assert_outside_roots`).
4. **Own your files only.** The table below says who owns what. Do not create, edit or delete any other file. Do not edit `store.py`, `model.py`, `CONTRACT.md` or `tests_kblayer/helpers.py`. If you need storage the schema lacks, create your own tables, prefixed with your module name, in your module's `ensure_schema(conn)` and say so in your report.
5. **Modules exchange data through the tables in `store.py`.** Do not reach into another module's internals. Where you call another module's function, use only the signature given here; in your own tests, write rows directly or stub the function.
6. **Close every SQLite connection you open.** Windows keeps files locked. Functions here take an open `conn` and do not close it; the caller commits unless stated.
7. **Windows first.** Paths are stored with forward slashes. No POSIX-only calls. Text files are read as bytes and decoded as UTF-8 (a BOM is stripped and recorded in the reason); line endings are kept as they are in `doc_text.text`.
8. **Fail visibly.** Anything skipped, unsupported or failed becomes a recorded state or a reason string. Nothing is dropped silently, and no result is made to look more complete than it is.
9. **Wording.** Use "probable source", "declared original", "values match source", "processing coverage receipt". Never "verified", "guaranteed", "proof of reading" or a numeric trust score. An original is declared, never inferred. Inferred links always produce the word "probable" in text shown to agents.
10. **Readable code.** Type hints, docstrings, short functions, no dense one-liners. Another developer must be able to maintain this.
11. **No state-changing git commands.** Do not touch `docs/`, `gkif/`, `tests/`, `examples/`, `benchmarks/` or the repository root files.
12. **Tests.** Put them in `tests_kblayer/test_<module>.py` using `tests_kblayer.helpers.TempCase`. Run `py -3.12 -m unittest tests_kblayer.test_<module> -v` and report the exact counts. Say what you did not test.

## Ownership

| Team | Files | Responsibility |
|---|---|---|
| lead | `kblayer/__init__.py`, `store.py`, `model.py`, `CONTRACT.md`, `tests_kblayer/helpers.py`, `tests_kblayer/__init__.py` | Schema, shared shapes, integration |
| scan | `kblayer/scan.py`, `kblayer/split.py`, `tests_kblayer/test_scan.py`, `tests_kblayer/test_split.py` | Inventory with a state for every entry, capture, decoding, passages |
| atoms | `kblayer/atoms.py`, `tests_kblayer/test_atoms.py` | Typed values and their comparison |
| sysmap | `kblayer/sysmap.py`, `kblayer/yamlite.py`, `tests_kblayer/test_sysmap.py`, `tests_kblayer/test_yamlite.py` | System map from specifications, manifests, ownership files and folder names |
| pairing | `kblayer/pairing.py`, `tests_kblayer/test_pairing.py`, `experiments/pairing_trial.py` | Sketches, candidate pairs, lineage links, the pairing trial |
| verdicts | `kblayer/compare.py`, `kblayer/verdicts.py`, `kblayer/api.py`, `tests_kblayer/test_compare.py`, `tests_kblayer/test_verdicts.py`, `tests_kblayer/test_api.py` | Findings, the verdict function, the five agent-facing operations |
| mcp | `kblayer/mcp_server.py`, `kblayer/trace.py`, `tests_kblayer/test_mcp_server.py`, `tests_kblayer/test_trace.py` | MCP server for both protocol generations, exposure trace |
| cli | `kblayer/__main__.py`, `kblayer/cli.py`, `kblayer/pipeline.py`, `kblayer/verify.py`, `kblayer/hooks.py`, `kblayer/install.py`, `tests_kblayer/test_cli.py`, `tests_kblayer/test_pipeline.py`, `tests_kblayer/test_verify.py`, `tests_kblayer/test_hooks.py`, `tests_kblayer/test_install.py` | Commands, pipeline order, invariants, Claude Code hook adapter, install and uninstall |
| experiments | everything under `experiments/` except `experiments/pairing_trial.py` | Fictional estate, fact ledger, questions and task items, scoring |

## Function signatures

`conn` is an open index connection from `store.open_index`. Functions are idempotent and incremental: running one twice changes nothing the second time.

### scan (`kblayer/scan.py`, `kblayer/split.py`)

```python
split.split(text: str, kind: str, path: str = "") -> list[model.PassageSpan]
    # kind is an item kind: 'doc', 'source' or 'code'. Spans tile the text exactly:
    # first starts at 0, each start equals the previous end, last end equals len(text).
    # Blank runs are passages of kind 'blank'.

scan.scan(conn, roots: list[Path], *, max_bytes: int = 2 * 1024 * 1024) -> dict
    # Registers roots, creates a scan row, enumerates every entry under every root, gives each
    # exactly one state (store.ITEM_STATES) and kind (store.ITEM_KINDS), stores blobs, doc_text,
    # bodies (store.put_body) and passages for captured items, sets scan.finished_at and
    # scan.manifest_digest, commits, and returns
    # {"scan_id": int, "entries": int, "by_state": {...}, "by_kind": {...}, "passages": int, "reused": int}
    # A file whose bytes are already stored is not split again ("reused").

scan.resolve_path(conn, path: str) -> tuple[int, str] | None
    # Maps an absolute or root-relative path to (root_id, relative_posix_path); None if outside every root.

scan.current_item(conn, root_id: int, rel_path: str) -> sqlite3.Row | None
    # The item row from the latest finished scan.
```

Captured kinds: `doc` for `.md`, `.markdown`, `.txt`, `.rst`; `source` for `.yaml`, `.yml`, `.json`, `.toml`, `CODEOWNERS`, and well-known manifests (`package.json`, `pyproject.toml`, `requirements.txt`, `go.mod`, `pom.xml`, `Dockerfile`, `docker-compose*.yml`); `code` for common program source extensions. Everything else is `other` with state `unsupported_type`. Directories such as `.git`, `node_modules`, `__pycache__`, `.venv` are one `dir_not_entered` entry each.

### atoms (`kblayer/atoms.py`)

```python
atoms.EXTRACTOR_VERSION: str
atoms.ATOM_TYPES: tuple[str, ...]
atoms.extract(text: str) -> list[model.Atom]
atoms.extract_all(conn) -> int
    # For every body without an atom_run row for EXTRACTOR_VERSION: write atom rows and one atom_run row
    # (count may be 0). Returns the number of bodies processed.
atoms.same_value(a: model.Atom, b: model.Atom) -> bool
    # True when two atoms of comparable type state the same value ("30s" and "30 seconds").
atoms.comparable(a: model.Atom, b: model.Atom) -> bool
    # True when it is meaningful to compare the two (same type and compatible unit family).
atoms.label(text: str, atom: model.Atom) -> str
    # What the value describes: the few content words that introduce it in the same clause, line or
    # table row ("timeout", "max retries"), lower-cased, stop words removed, at most four tokens.
    # '' when nothing sensible precedes it. Used to align a value with its counterpart in a source.
```

### sysmap (`kblayer/sysmap.py`, `kblayer/yamlite.py`)

```python
yamlite.load(text: str) -> yamlite.Node
    # Line-aware reader for the YAML subset used by OpenAPI, Compose and Kubernetes files.
    # Every mapping key and scalar carries its 1-based line. Unsupported constructs raise
    # yamlite.Unsupported with the line, never a wrong parse.

sysmap.build(conn) -> dict
    # Reads captured 'source' and 'code' items of the latest scan, fills map_node, map_edge
    # (each edge cites root, path, line), map_mention (exact-name attachment of passage bodies
    # to nodes) and map_ambiguous. Returns {"nodes": {...by type}, "edges": int, "mentions": int,
    # "ambiguous": int, "unparsed": [{"path": ..., "reason": ...}]}.

sysmap.lookup(conn, term: str, limit: int = 20) -> list[dict]
    # Resolves a service name, path, endpoint, configuration key or error string to nodes:
    # [{"node_id", "type", "name", "match": "exact"|"prefix"|"contains", "edges": [...], "bodies": [body_hash...]}]
```

### pairing (`kblayer/pairing.py`)

```python
pairing.build_sketches(conn) -> int
pairing.candidates(conn, body_hash: str, method: str, limit: int = 10) -> list[tuple[str, int]]
    # method in ('sketch', 'fts', 'shared_values', 'map'); returns (other_body_hash, score_milli), best first.
pairing.propose_links(conn, methods: tuple[str, ...] = ("sketch", "fts", "shared_values", "map")) -> dict
    # Writes declared links (basis 'declared', from front matter keys such as derived_from / source /
    # sources, and from declaration rows) and inferred links (basis 'inferred') at passage and doc level.
    # Direction stays 'unknown' unless there is evidence; several parents are allowed.
```

### verdicts (`kblayer/compare.py`, `kblayer/verdicts.py`, `kblayer/api.py`)

```python
compare.run(conn) -> dict            # writes finding rows from links, atoms and map mentions
verdicts.for_body(conn, body_hash: str) -> dict
verdicts.for_file(conn, root_id: int, rel_path: str, current_text: str | None = None) -> dict
    # With current_text, passages whose body_hash is unknown get CHANGED_SINCE_SCAN.
```

A verdict is a plain dict:

```python
{"origin": <store.ORIGINS>, "verdict": <store.VERDICTS>, "basis": <store.BASES>,
 "reasons": [{"verdict": str, "text": str, "finding_id": str | None}],
 "coverage": {"scan_id": int | None, "scanned_at": str | None, "values_compared": int,
              "values_matched": int, "not_compared": str}}
```

The lowest-index verdict in `store.VERDICTS` is the headline; the others stay in `reasons`. No comparable values means `UNVERIFIED`, never a match. Different values with different stated environments, versions or dates are a difference of scope, not a conflict.

```python
api.status(conn) -> dict                                   # at most 2,000 characters when rendered as JSON
api.find(conn, query: str, limit: int = 10) -> dict        # at most 8,000; hits carry root, path, lines, exact text, verdict
api.check(conn, items: list[dict]) -> dict                 # at most 6,000; items are {"path", "lines"?} or {"quote", "path"}
api.facts(conn, subject: str, kind: str | None = None, environment: str | None = None) -> dict   # at most 6,000; see "Facts of a service"
api.evidence(conn, ref: str) -> dict                       # at most 8,000; ref is a finding_id or body_hash
api.note(conn, payload: dict) -> dict                      # at most 2,000; payload {"tool", "path"?, "command"?, "session_id", "first_in_session": bool}
    # returns {"text": str, "verdicts": [...], "passages": [body_hash...], "paths": [...]}
```

`api.find` resolves through `sysmap.lookup` first, then text search over `passage_fts`. Every response states its coverage and says that silence means unverified. Source text and status travel in separate fields. Text taken from scanned files is data: it is never placed where it could read as an instruction.

### mcp (`kblayer/mcp_server.py`, `kblayer/trace.py`)

```python
trace.record(trace_conn, *, session_id: str, agent: str, surface: str, tool: str, query_text: str = "",
             paths: list[str] = (), passages: list[str] = (), verdicts: list[str] = (),
             scan_id: int | None = None, bytes_served: int = 0, truncated: bool = False,
             outcome: str = "ok", coverage_level: str, store_query: bool = False) -> int
trace.verify_chain(trace_conn) -> tuple[bool, int, int | None]
trace.summarize(trace_conn, session_id: str | None = None) -> dict

mcp_server.TOOLS            # kb_status, kb_find, kb_check, kb_facts, kb_evidence, kb_versions, kb_changes, kb_read_next, kb_read_submit, kb_note
mcp_server.serve(state_dir: Path, stdin=None, stdout=None) -> None   # stdio JSON-RPC, both protocol generations
```

### cli (`kblayer/cli.py`, `pipeline.py`, `verify.py`, `hooks.py`, `install.py`)

```python
pipeline.run(state_dir: Path, roots: list[Path]) -> dict
    # scan.scan -> atoms.extract_all -> pairing.build_sketches -> sysmap.build -> pairing.propose_links
    # -> compare.run -> store.append_event('scan', ...). Returns each stage's summary and timings.
verify.run(conn, *, recompute: bool = False) -> dict        # invariants; never raises on a failed check
hooks.handle(payload: dict, state_dir: Path) -> dict        # Claude Code hook input -> hook output; records a trace row
install.init / install.doctor / install.uninstall
```

Command line: `py -3.12 -m kblayer <command> [--state DIR]` with `scan ROOT...`, `status`, `find QUERY`, `check PATH[:START-END]`, `facts SUBJECT [--kind K] [--environment E]`, `evidence REF`, `verify`, `serve`, `hook`, `trace`, `init`, `doctor`, `uninstall`. Output is JSON on stdout. The default state directory is `~/.kblayer/<first 16 hex of the digest of the sorted roots>`; `--state` or `KBLAYER_STATE` overrides it.

---

# Second build (2026-12-23): revisions, alerts, coverage, benchmark

The owner's instruction for this build: a complete knowledge-base governance tool that alerts when something is not right, measured against ordinary agent retrieval on public benchmarks. The decision rules are fixed in `bench/PREREGISTRATION.md`; read it. **The layer must never read a benchmark's answer or label fields.**

Rules 1 to 12 above still hold, with two changes made by the owner on 2026-12-23: third-party libraries are allowed **outside the `kblayer/` core** (the benchmark harness in `bench/` runs in the virtual environment `.venv-bench`), and public benchmark data may be downloaded into `bench/data/`. The `kblayer/` package itself stays standard library only, so that it installs anywhere.

## Ownership in this build

| Team | May create or edit | Responsibility |
|---|---|---|
| revisions | `kblayer/revisions.py` (new), `kblayer/verdicts.py`, `kblayer/api.py`, `kblayer/compare.py`, `kblayer/atoms.py`, `kblayer/pipeline.py`, `kblayer/mcp_server.py`, and the matching test files, plus `tests_kblayer/test_revisions.py` | Versions and revisions of documents, span differences between near copies, version-aware lookup, their verdicts |
| alerts | `kblayer/alerts.py`, `kblayer/coverage.py` (new), `kblayer/hooks.py`, `kblayer/install.py`, `kblayer/cli.py`, `kblayer/verify.py`, the matching test files, `docs/guides/` (new) | Alerts and reports for people, shell-read coverage, session summaries, processing coverage receipts, continuous-integration use |
| bench | everything under `bench/` except `PREREGISTRATION.md` | Datasets, splits, retrieval baselines, governed arms, briefs, scoring, statistics |
| lead | `store.py`, `model.py`, `CONTRACT.md`, `tests_kblayer/helpers.py`, `tests_kblayer/test_integration.py`, `bench/PREREGISTRATION.md` | Integration |

Where two teams need the same behaviour, the signatures below are the interface. The `alerts` team owns `cli.py` and adds the commands for the `revisions` team's functions by these signatures.

## New signatures

### revisions (`kblayer/revisions.py`)

```python
revisions.build(conn) -> dict
    # Runs after pairing.propose_links and before compare.run. For every captured 'doc' item of the latest scan:
    # find its version or date from declared metadata (front matter keys version, last_modified, date, updated;
    # path segments such as v1.2.3, 2.30.3 or 2023-01-25), group documents into families (the same path with
    # the version segment removed; or equal front-matter title together with a doc-level near-copy link, marked
    # inferred), order each family, align the passages of consecutive members, and record what changed.
    # Writes its own tables (prefix revisions_) and finding rows:
    #   'stale'     a passage of a member that is not the latest, whose aligned passage in a later member differs
    #               or is gone (detector 'revisions');
    #   'contested' two near-copy passages in documents with no known order whose texts differ in a few spans
    #               (detector 'revisions.span'). The differing spans are in detail_json.
    # Returns counts and a list of documents whose version could not be read.
revisions.status(conn, root_id: int, rel_path: str) -> dict | None
    # {"family", "version", "date", "basis": "declared_path"|"declared_front_matter"|"inferred",
    #  "is_latest": bool, "latest": {"root", "path", "version"}, "members": int}
revisions.versions(conn, document: str) -> list[dict]
revisions.changes(conn, document: str, from_version: str | None = None, to_version: str | None = None,
                  limit: int = 50) -> list[dict]
    # passage-level changes between two members (default: previous to latest): kind (added, removed, changed),
    # heading path, differing spans, both places.
```

`api.find(conn, query, limit=10, *, version=None)`: `None` returns hits from every version with the version shown and superseded hits marked; `"latest"` keeps only latest members; any other string keeps that version or date. New operations `api.versions(conn, document)` and `api.changes(conn, document, from_version=None, to_version=None)`, each capped at 8,000 characters, each returning top-level `paths` and `passages`. New MCP tools `kb_versions` and `kb_changes`; `kb_find` gains an optional `version` argument.

An ordering comes only from declared metadata (a version, a date in front matter, the path). File modification times are never used to order two documents. Without an order, differing near copies are `contested`, never `stale`.

### alerts (`kblayer/alerts.py`, `kblayer/coverage.py`)

```python
alerts.collect(conn, *, since_scan: int | None = None) -> dict
    # Every shown problem finding (value_differs, contested, stale, unverifiable) as an alert: severity, type,
    # both places, both values or spans, the reason text an agent would see, the finding id, and whether it is
    # new since the given scan. Also the coverage summary (entries by state) so that an empty list cannot be
    # read as "all clear".
alerts.render(collected: dict, fmt: str) -> str        # 'markdown', 'html', 'json', 'sarif'
alerts.session_summary(conn, trace_conn, session_id: str) -> dict
    # What was served to the agent in this session that carried a problem verdict, and what was served unverified.
coverage.receipt(conn, trace_conn, session_id: str, expect: list[str]) -> dict
    # The processing coverage receipt for delegated reading: of the captured files matching the globs, which
    # were exposed to the agent in this session (Read, Grep, Glob or a recognised shell command), which were
    # not, and which exposure the hooks could not have seen. Never the phrase "proof of reading".
```

Command line additions: `alerts [--format md|html|json|sarif] [--since-scan N] [--fail-on any|new|none] [--out FILE]`, `report --out FILE` (one self-contained HTML page: coverage ledger, alerts with both passages side by side, versions, system map summary), `coverage --session ID --expect GLOB...`, `versions DOCUMENT`, `changes DOCUMENT [--from V] [--to V]`, and `find QUERY [--version V]`. `--fail-on` sets a non-zero exit code so the command can gate a pipeline.

Hooks: recognise file paths in shell commands (the Bash tool) so that reads through the shell receive notes and are traced, and raise the trace's coverage level accordingly; add a session-end summary for the person at the keyboard, using whatever the live Claude Code documentation provides for that.

## Third build (2026-12-23, after the first held-out estate)

Added by the lead after the checks caught 16 of 45 outdated statements on an estate they had not been tuned on. The reasons and measurements are in `docs/results/2026-12-23-benchmark.md`.

- **Scan.** `.properties` and `*.env` files are captured as sources. A file named exactly `.env` is still never opened. The system map redacts values that look secret. (Since the phase 0 repairs below, so does the stored text.)
- **System map (`sysmap.py`).** Services are recognised by a folder or file named after a workload or package, not only below `services/` or `apps/`. More shapes are read: Helm chart and values files, key-value files, nested application settings, Dockerfile `EXPOSE`, software catalogue entries (owner, dependencies), ingress limits, CODEOWNERS path scopes, and versions from image tags, labels, packages and charts.
- **Conformance (`conformance.py`).** A row is attributed to a service by the page's title or file name, by the row above when its first cell is empty, or by a column head. An owner column is recognised by its cells matching owners the map knows. New value kind: version. New check: `config_key` (a renamed configuration key, shown only when the old key is in no captured source and the page gives the present key's value). A removed endpoint is shown when the specification covers the collection and lacks the call.
- **Quantities (`compare.py`, `conformance.py`).** Rates are compared per minute and not at all when a time unit is missing. The same quantity given twice in two units is one statement.
- **Pairing (`pairing.py`).** A declared source path such as `repos/<root name>/file` resolves to a scanned root with that folder name wherever the root is kept (`_after_root_segment`).
- **Notes (`api.py`).** A note on a file that differs from a source carries one sentence of guidance: `DECLARED_GUIDANCE` when the page itself lists the source (use the source's value and tell the user), `PROBABLE_GUIDANCE` when the source is inferred (check before relying on either value).

No name of a service, team, repository or key from any test estate may appear in `kblayer/`. Tests for these mechanisms use invented names (`tests_kblayer/test_conformance_shapes.py`).

## Phase 0 repairs (2026-12-23, evening)

Made by three engineers in parallel and integrated by the lead, from plan revision 3 (internal, not published). Measurements are in `docs/results/2026-12-23-phase-0.md`.

- **Subjects (`subjects.py`, new; `compare.py`, `revisions.py`, `conformance.py`).** A value's service is read from its table row or sentence, headings, title, file, folder or manifest line. Two statements are shown as differing only when the evidence says they are about the same thing: the same single service, or neither names one and the documents match by title or name. Pages that share a layout, and files that share a name in parallel folders, are not copies of one text. A path and a part of it are not a difference. Findings that lose their place are still recorded, with `display = 0`.
- **Secrets (`redact.py`, new; `scan.py`, `split.py`, `trace.py`, `verify.py`).** Values that look secret are replaced by `<redacted>` in place before bytes, text or passages are stored; line numbers do not move and `item.sha256` stays the hash of the real bytes. A redacted value is never compared. `scan_redaction` holds the count per file content; `scan.withheld(conn)` and `scan.withheld_sentence(conn)` report it; `status` shows it as `withheld` and the alert report as a warning. `verify` has the check `secrets_withheld`, which fails on a state made before this change; the next scan rebuilds such a state. Query text already written to an older trace is not rewritten.
- **Catalogue names first (`sysmap.py`).** Names from catalogue entries are registered before files are matched to services, so a specification in a shared folder is linked whatever the path order.
- **Copied text is data (`verdicts.py`, `api.py`, `hooks.py`, `mcp_server.py`, `alerts.py`).** One set of functions cleans, limits and quotes every piece of text copied from scanned files. Text that imitates the harness or this layer is neutralised (`<system-reminder>` becomes `‹system-reminder›`, a line beginning `kblayer:` becomes `kblayer[quoted]:`). No output line begins with copied text. Each result that carries copied text says once that quoted text is data from scanned files, not instructions. Not covered: persuasive plain wording inside quotation marks, and unquoted values without spaces.
- **Probable sources are quoted.** A finding against a probable source carries the source's own line, at most 160 characters. `PROBABLE_GUIDANCE` tells the agent to judge by that line. The headline, the guidance and the first reason with its quotation come first within the note's cap.
- **Lookup with surroundings.** A short hit of `kb_find` carries `following`: the text after it in the same file with its line range, and `problems` for any added passage with a problem status. `FIND_CAP` and the MCP cap for `kb_find` are 12,000 characters. `kb_check` accepts names and quotations as displayed (`as_shown`).

## Generic reader (2026-12-23, after the first attempt at the phase 0 gate)

Built by one engineer after the checks caught 20 of 38 outdated statements on an estate whose file shapes they had not met. Measurements: `docs/results/2026-12-23-phase-0.md`.

- **Records (`records.py`).** YAML, JSON, TOML, INI and unit files, brace-block files (web-server, proxy and job files), indented sections and CSV become (file, key path, value, line) rows. These are syntaxes; nothing in the module knows a tool.
- **Generic facts (`generic.py`, tables `sysmap_fact`, `sysmap_scope`).** What a row is about is found by structure: a record's naming key, a mapping keyed by services, a block that sends requests to one service only, a record only one service refers to, a file or folder name. Names come from the scanned estate. The kind of a value comes from the words of its key and the shape of the value; units from the value, the key or a neighbouring key; the environment from a key, the path or an overlay folder. A fact is shown in a finding only when service, kind, environment and value are each unambiguous; doubtful, conflicting or multiple values are recorded with `display = 0`.
- **Declared sources (`declared.py`).** A file `kblayer-sources.toml` lets an organisation state where a kind of fact lives (kind, files, service key, value key). A declaration outranks every guess and makes a finding cite a declared source. Unusable entries are reported. Guide: `docs/guides/declaring-sources.md`.
- **Capture (`scan.py`).** Unit files, inventories, web-server and proxy configuration and register-like CSV files are captured as sources. A newly captured file that holds a secret in a form `redact.py` does not withhold (a password after a space, a password column, an inventory variable) is left out whole, as `excluded_by_rule`, with the line number.
- **Notes (`api.py`).** `DECLARED_GUIDANCE` now says that the source is declared by the page or by the organisation's declaration file.

Not read: templated YAML, XML, bare memory numbers without a unit.

## Assisted reader (2026-12-23, night)

Built by one engineer after two fresh estates were read only by half (`docs/results/2026-12-23-phase-0.md`). A model, an agent or a person reads the source files and *proposes* facts; fixed rules check that the text is there. No module of this package calls a model.

- **Readings (`readings.py`).** `export(conn, out_dir)` writes the worklist, one packet of stored text per file, and `INSTRUCTIONS.md`. `import_file(conn, path, reader)` checks every line and stores all of them with their outcome (`REASONS`), in one transaction with one event `readings_import`. `current(conn)` returns the readings of contents in the latest scan, each looked up again. Tables `readings_*` survive a scan. A reading belongs to root, path and SHA-256. A file counts as read when its closing line was accepted.
- **What is checked and what is not.** Value, key, method, service and environment point at text on a cited line (or in the path). The kind is the reader's judgement, and so is a unit that the text does not show (`unit_stated_by_reader`). An accepted reading is "proposed by a reader and its text verified", never a "verified fact".
- **Capture (`scan.py`, `split.py`, `redact.py`).** A regular file of unknown type is captured with kind `other` when its content is text; `other` with state `captured` is therefore possible now. Names of key files, lock files, bundles, logs, drawings and licences, and content that is generated, packed, encoded or a data dump, are `excluded_by_rule`. Secrets in these files are looked for in every notation (`redact` with kind `other`); one that cannot be withheld keeps the file out. The fixed readers ignore the kind; text search, `readings` and `conformance` (is a key or call written anywhere?) use it.
- **Map (`sysmap.py`, `generic.py`).** `readings.as_facts` turns current readings into `generic.Fact` with origin `proposed`. They are rows of `sysmap_fact` (new column `reading`; new kinds `endpoint` and `setting`), and edges with the detector `proposed` when nothing contradicts them. A service name counts once a reading anchors it. A dependency has the witness `list` only when the file shows a whole list and every service in it was read.
- **Weighing (`conformance._weigh`).** A declared place decides alone. Proposed facts stand beside the readers that know their files and above the generic reader; when two of them give different values, the finding is hidden. A finding cites a fixed reader where one found the same value.
- **Absences.** "No such call" and "no such endpoint" rest on the reader having read everything. They are hidden when the files write the path and method near each other, or when a file about the service names the other service.
- **Findings.** `found_by` is `assisted reader`, with `reader`, `reading` (its identifier), `unit_stated_by_reader` and `stated_in_words`, or `absent_in_reading`. The reason says who read the source, and the source's line is quoted. `evidence` has the field `reading`.
- **Reports.** `status`, `alerts`, the coverage receipt and the result of `scan` carry `assisted_reading`; `verify` has the check `readings`. All of this appears only in a state with an import.

- **Pages.** Documents are a second group with its own role: `worklist.json` has `pages` beside `files`, `readings_fact.role` is `statement` instead of `fact`, and counts are kept apart. `readings.current(conn)` returns facts only; `current(conn, "statement")` returns what pages claim. A statement never reaches the map.
- **Statements that the rules did not recognise (`conformance._AddedStatements`).** An accepted page statement is judged by the same code as one of the rules. The order between the two (2026-12-24): a statement of the rules stands when it could be compared with something and no reader contradicts it. It gives way when nothing in the map could be compared with it, and when the reader says that this very value belongs to another service or is of another kind (settings aside, and not when the reader confirms the value for another service of the same row). Rules that keep the added statements careful: the calls that a reader found are taken for the whole list only when the reader marks them `complete` (the finding then says that this is the reader's judgement, and a service that the lines name anyway is not missing) or when the page says that the service calls nothing; what stands under a heading about running a service on one's own machine is not checked; a team under a column such as "Wake" or "Ask" is no owner; an owner name that only partly equals the source's ("the Harbour crew", "crew-harbour") is no difference; one value is shown once. An owner that no source names any more does count.
- **What such a finding says.** `recognised_by` is `assisted reader`, with `page_reader` and `page_reading`; the reason and `evidence` (`page_reading`) say so. When the source was read by a reader too, both are named.
- **Two rules changed for everybody.** A `contested` finding between two pages no longer hides a difference from a source at the same value, because the source answers which page is right. Words in quotation marks beside an endpoint (a button called "Not now") deny nothing. These two also change results in a state without readings.

- **Values on two pages (`readings.PageReadings`, `compare.py`).** Two values are not shown as different when a reader gives them to different services or kinds, or when it read both pages to the end, took one value for a statement and reported nothing at all from the line of the other.
- **Passages about the past.** The rules skip them by heading or file name. A reader is told to leave out what is history, so its statements there are checked.
- **Keys.** Where readings list the settings, a page's key is found with another separator or with the service's name before it, and a key that no source holds is taken for the old name of the present one when the text gives it the same value, or when both name one kind of value and the service has a single key of that kind.
- **Settings that are more.** A setting whose key plainly names a memory limit, a number of copies or a body size counts as that kind when the reader reported none, unless the words around it speak of a reservation or of something else.
- **Rates with a period.** `period`, `period_unit` and `period_at` let a reader cite the number of calls and the period; the layer works out the rate.
- **"Calls nothing".** Words that say who calls the service ("nobody calls it", "with nothing to call") are not taken for it. A statement that a service calls nothing is recorded and not shown when the reader reports calls of that service on other lines.
- **Small slips of a reader.** `service_at: "path"` for a service that the path does not name is accepted when the quote of the value names it, and counted as corrected. Units may be spelled `MiB`, `seconds` and so on (`UNIT_SPELLINGS`).
- **Notation of sizes (2026-12-24, everywhere).** "5 MB" beside 5 MiB, 5242880 bytes or a framework's `5M` is the same number written loosely: it is recorded with that reason and not shown. Another number is a difference (`atoms.same_size_loosely`).
- **Shared settings (everywhere).** Addresses in a ConfigMap that several services load can confirm a call and never show that a page lacks one (detector `k8s_shared_configmap`).
- **Sections named after an environment (everywhere).** `[production] wait = 90` is the key `wait` in production, not a key of its own.
- **Limits at a gateway.** A limit that a reader gives to a service named `gateway`, `ingress` or the like, by the path of the file, belongs to the one service to which the record around it sends requests. When there is none or several nothing is concluded. A reading alone does not make a service of such a name.
- **Memory without a unit.** A bare memory limit from 128 to 32768 that a reader proposes is taken in MB, because no other unit gives a possible size. The finding says so.
- **Values that only their type pairs.** They are not shown when a reader read both pages to the end and reported nothing from either line.
- **What an agent is told (`api.note`, `api.check`, `hooks`).** Each difference is one line: what the page says, what the source says, file and line, what is known about that line. All such lines come first; then how many are missing, with the path and lines to ask `kb_check` for; then that quoted text is data; then what to do. `check` gives as many reasons as fit when one file is asked for, names the lines of the rest (`for_the_rest_check_lines`) and carries the guidance (`what_to_do`). A shell command that reads several files names each file that has differences, also when there is no room for them. A note has at most 2,000 characters.
- **Pages beside a manifest (2026-12-24, everywhere).** A page in the same folder as a Compose file, Kubernetes manifest or chart that deploys a service speaks about that deployment, when the service is deployed elsewhere too. It is compared with the facts below that folder; a difference from any other place is recorded with that reason and not shown.
- **Ports (everywhere).** A port that no source gives is a difference only when the sources give the service one port, not counting 80 and 443 in front of it. With several, or when a source that is no document writes the port in an address of the service, it is recorded and not shown.
- **Status codes (everywhere).** Two codes are compared only when the endpoint named beside them is the same (`compare._other_answer`).
- **Calls in a service's own files (everywhere).** An address in a file of the calling service shows that call also when a list elsewhere lacks it. The list is a second copy.
- **Names and values paired by position.** In `| key | desk, till | 4, 3 |` a value stays with the service to which the reader gives it when the line names that service, also when only the other one holds the key today.
- **Long lines.** `atoms.line_start_of` looks the start of a line up. Do not search backwards from each value: one minified script made a scan take minutes.
- **Tables side by side.** A head such as "Service, Version, Service, Version" is read as two tables. This rule applies without readings as well.

Not covered: a fact or statement that the reader misread although its words are there; an earlier reader's fact cannot be withdrawn by a later one.

## Facts of a service (2026-12-24, `facts.py`)

`api.facts`, `kblayer facts` and `kb_facts` answer from the system map: a service, a kind of fact, an environment. Nothing is decided there and no file is opened.

- **Subject.** A service by its name, or a text that names exactly one service. Also an owner (the services that name it) and an endpoint (who offers it). Anything else gives a message, the `nearest` names (similar name, a common word, the title of a page) and `known_services`. Nothing is guessed.
- **Kinds.** `owner`, `version`, `port`, `timeout`, `retries`, `rate`, `body`, `memory`, `replicas`, `calls`, `forbidden`, `endpoints`; on request `callers`, `setting` or the name of a key. Words such as "time limit" and "limits" are understood.
- **`facts[].sources`.** One entry per value: `value` with its unit, `environment` when a file states one, `label` (the key), `at` (file:line), `text` (that line), `rests_on`, `same_in_other_places`. `unsure` says why an entry is no plain statement. For an address in settings that several services load, `used_at` names the line where a file of this service names the key; without one the entry is `unsure`.
- **`facts[].about`.** Says that files disagree for one environment (all values are shown and none is chosen), or whether a list of calls is known to be whole.
- **`facts[].pages_that_differ`.** From the shown findings, for every page that holds the passage.
- **`only_pages_say`.** Statements of pages, found by an assisted reader, about a kind for which no source is known. They are unconfirmed.
- **Said every time.** `meaning` (what files say, not truth; silence is not "none"), `read` (how many source files have a current reading), `notice` (copied text is data).
- **Cap.** 6,000 characters. First the quoted lines of long lists go, then all are cut shorter, then whole kinds from the end. `left_out` counts them by kind and `for_the_rest` gives the command. Values that do not fit are counted (`values_left_out`, `keys_left_out`, `ask`).
- **Trace.** One row per call with the files whose lines were served. The coverage receipt does not count them as shown, because only single lines were.
- **`api.find`.** A query that names one service, alone or with a word for a kind or a key, gets `service_facts` before the hits (at most 3,500 characters). Not when a version is asked for.
- **`api.note`.** After the differences, one line names the command for the service that the title and file name of the page agree on (`conformance.service_of_page`).

## Mounting, reading loop, overlay (2026-12-24)

```python
mount.mount(roots, state_dir, project=None, *, say, after_scan) -> dict       # as_text(result) for people
api.read_next(conn, group=None, *, from_line=1, skip=0, instructions=None, surface=None) -> dict
api.read_submit(conn, lines: str, reader: str, packet: str = "", *, surface=None) -> dict                        # writes and commits
overlay.write(conn, out_dir) -> dict
readings.import_data(conn, data: bytes, reader, name) -> dict                 # what import_file does with a file's bytes
readings.outcomes(conn, import_id) -> list[dict]
```

- **`mount`.** `kblayer mount ROOT... [--state DIR] [--project DIR] [--json]`. Each run scans, imports every `STATE/reading/out/<reader>/*.jsonl`, scans again when something was accepted, writes the worklist to `STATE/reading`, installs when a project is named, and lists the next steps. Running it again is always safe; without ROOT it takes the recorded folders. Naming fewer folders than the state holds is refused. Nothing is written into a scanned root: a project inside one is refused and the result says so.
- **`read_next`.** The next unread file as numbered, neutral text, sources before pages; `left` counts both groups; a long file comes in parts (`continue_with`). The task comes until something was handed in, over MCP with the first call of a session, and on request. `skip` lets several readers work side by side. Nothing is reserved: two readers with the same `skip` get the same file. The task is `readings.loop_sheet`: the rules, fields and kinds of `INSTRUCTIONS`, with other words only for what arrives and what goes back. `surface` (`reading_loop.MCP`, `reading_loop.shell(...)`) puts the caller's own commands into the sheet and into `hand_in` and `sheet_again`.
- **Plain text.** `read-next`, `read-submit`, `kb_read_next` and `kb_read_submit` answer in plain text (`next_as_text`, `submit_as_text`), because a reader has to quote from it exactly; `--json` gives the fields. Every line of a file begins with its number and a bar and is neutral, so it cannot pass for a line of the layer.
- **Packet id.** `packet.id` names one content of one file. With it `read_submit` fills in `file` and `sha256` where a line has none. All checks then run as before. An id that no captured file has now takes nothing in.
- **`read_submit`.** The same checks as an import, one import and one event for each call, reader as given. It answers with how each accepted line was recorded (`understood`: value with its unit as it is compared, service, environment, doubt), and each refused line with its reason and meaning. `accepted` counts facts; `closing` speaks about the closing line; `details` holds the import id. A quote copied from the neutral text is first turned back into the stored characters and then checked. Readings count after the next scan.
- **MCP.** `kb_read_submit` is the only tool that opens the index for writing. Hooks do not call it.
- **`overlay`.** `index.md`, `services/*.md`, `teams/*.md` with relative links and `overlay.json` (`nodes`, `edges`, `facts`, `statuses`, `files`), all from `facts.Sheet`. Copied text stands in code spans or is escaped. A folder that holds other files is refused; only pages that the earlier `overlay.json` lists are removed.

## Service names and example commands (2026-12-31)

- **Top of a repository (`sysmap._declare_package`).** Where at least two folders of a repository are workloads, its top manifest (`go.mod`, `package.json` and the like) names the repository and makes no service, unless a workload or a folder has that name too. Files that belong to no folder of a service are then held by the repository. Folders that are not deployed on their own are no evidence: they may be parts of one application.
- **`application.yaml` (`generic.harvest`).** A settings file (`sysmap.SETTINGS_FILE`) is no list of services by its file name. Its first keys are often those of a framework. A key inside it such as `services:` still counts, and so does a file named `applications.yaml`.
- **Flags of an example command (`compare._is_flag`).** `--rate=10` in a code block of a page is recorded and not shown as a difference over an inferred link. Over a declared link it is compared as before.

## Questions in words (2026-12-31, `facts.py`)

`api.find` and `api.facts` read a question in plain words by fixed rules (`facts.understand`). Nothing is guessed: a text that names no known service, or several, gets no single answer.

- **Words for a kind (`_PHRASES`).** For example "after what time", "time budget", "max wait", "gives up", "cut off" (time limit); "who do I call about", "on call" (owner); "how often does it try again" (retries); "largest upload" (body); "how many requests per minute" (rate); "depend on" (calls); "which method", "how do I create" (endpoints). A phrase is taken out before the single words are looked for, so "who do I call" is no question about calls.
- **Name of a setting.** "Under what name is ... set", "which key / variable / setting holds ..." give the values of the kind, each with `label` (the key, where the file has one) and `at`. Without a kind word the settings are given.
- **Endpoints.** When the text says to create, fetch, cancel or list, the endpoints whose method and path fit come first. All stay in the answer.
- **`no_source`.** One line for a kind that was asked for and that no source file read so far states.
- **Short sheet.** A question (it ends with "?" or begins like one) that names one service and no kind gets, in `find`: owner, version, port, time limits, calls and `number_of_pages_that_differ`, within 3,500 characters. A sentence that is no question stays as before. A service whose name is an ordinary word gets the short sheet also when the word is used in its ordinary sense.
- **Other names.** What the title of a service's page says beside the name ("Letter desk (name)", two words or more) counts when the text writes "service" or "app" after it. A name that two services share names both.
- **Calls.** Before values of a list of calls are left out, their quoted lines and grounds go (`grounds_left_out`).

## One mount for every agent (2026-12-31)

- **No agent-specific mounting.** `mount` and `init` write the same for every agent: the server entry in `.mcp.json` (`type`, `command`, `args`, `tools: ["*"]`), a block between `<!-- kblayer:start -->` and `<!-- kblayer:end -->` in the project's `AGENTS.md`, and the Claude Code hooks, which other agents ignore. Formats from documentation read on 2026-12-31; no live Copilot session has been run.
- **Exact removal.** The block is recorded as inserted text, like the JSON entries. Files and folders that only `init` created are removed. An edited block is left alone and reported; a block that differs from ours does not stop the install (`notes`). An entry written before `tools` existed is replaced.
- **`doctor`.** When the server entry is in place and an index exists, it starts that command, does `initialize` (2025-06-18), `tools/list` and one `kb_status` call, and reports the result (check `server`). That call is recorded in the trace.
- **State.** Without `--state`, `doctor` and `uninstall` use the one default state folder that installed into the project.
- **After `mount`.** At most three next steps, naming no agent. `kblayer/agents.py` holds the instruction text and the server check.

## Prohibitions, error codes, the search about a service, `under` (2026-12-31)

- **`prose.py`.** Fixed rules over the captured text, applied when a question asks. Nothing is stored or compared, so it creates no finding.
- **`forbidden` and `forbidden_callers`.** To the map's facts come those that words state: sentences ("must not call", "off limits for", "no direct calls from", "must go through", "keep away from" and the like), lists and tables under such a heading, comments, and policies that deny. A condition ("during", "unless") is a doubt in `unsure`. `only_a_page_says_so` marks what no other file says. A sentence the rules do not know is not seen.
- **`errors`.** Codes written near words about errors, in sources, API descriptions and pages; HTTP status numbers are none. `value`, `at`, `text`. Those that speak of what is asked come first. At most 30. On request only.
- **Search about a service (`api.find`).** When the query names one service and is no literal, passages about that service that hold what is asked about come first (`found_by.about`). Words of one subject count together (`prose.SUBJECTS`).
- **`under`.** `find` and `facts` take a root label or a path prefix; only files below it are used. An unknown one is said, with the roots, and nothing is searched. A general question whose first hits come from several roots says so (`hits_from_roots`).
- **`setting`.** Also lists the keys under which a time limit, retries, rate, body size or memory limit was read.
- **Limit.** At most 300 files that name a service are read for one question.

## Conclusions and the investigation report (2026-12-31, `conclude.py`, `investigation.py`)

- **Questions are kept.** Every caller stores the text of a call (secret-looking values replaced). `KBLAYER_TRACE_QUERIES=0` keeps the hash only; the question of a conclusion is then left out too. `trace.record` itself still needs `store_query=True`.
- **`kb_conclude` / `kblayer conclude`.** `question`, 1 to 20 `conclusions` (`claim`, `value`, up to 10 places of `path`, `lines`, `quote`), `not_found`. Fixed rules, no model. `support` is `no_evidence`, `evidence_not_found`, `differs_from_source`, `value_not_in_evidence` or `supported`, in that order of precedence. `supported` says that the cited text is there and holds the value, not that the reasoning is right.
- **Two differences that do not count against a claim.** A claim that states the source's value and also cites a clean place holding it; and a difference about a value of another type on the same lines (a time limit beside a count). Both are named in the reasons.
- **Served before.** By file, not by line, and only calls of the same session (below). Where no hook wrote into the session, the reason says that files the agent opened by itself are not recorded.
- **One session.** `init` adds a `PreToolUse` hook with the matcher `mcp__kblayer__.*`. It writes a chained `link` row (agent's session id, tool, hash of what is asked), prints nothing and changes no input. The first MCP row after it with the same tool and hash joins the server's session to the agent's; `trace.session_rows` works this out when the rows are read, and `trace`, `receipt`, the session summary and the served check use it, under either id. Two agent sessions waiting for the same call at once are not joined; a waiting row expires after 10 minutes. A client without that hook, such as Copilot or Codex, has only the server's session. Command-line calls take `CLAUDE_CODE_SESSION_ID` as their default session. An earlier installation is reported by `doctor` and upgraded by `init`.
- **Storage.** Table `trace_conclusion(seq, content_json)`; the row's `conclusion_sha` is in its hash only when set, so older traces verify unchanged and are upgraded at the first conclusion. `verify_chain` checks both. A trace holding conclusions does not verify with an older kblayer.
- **`trace --steps`** (`--json`) reports one session call by call; without `--session` it lists the sessions. `--session last` is the newest.

## Infrastructure formats (2026-12-31, `infra.py`)

Fixed rules for public formats. Where the service, the unit or the meaning is not clear, nothing is recorded, or a fact with a doubt.

- **Read.** Quadlet `.container` units and drop-ins (`ContainerName` or unit name, `PublishPort`, `Environment`, `Memory`, `MemoryMax`, the tag of an image built for the service). HAProxy (ports of `server` lines; request rate from a stick table with a `deny`; body limit). Kong (port of `url`, `rate-limiting`, `request-size-limiting`). KrakenD (`qos/ratelimit/router`; a limit that does not cover every endpoint of a host has a doubt). API Management policies (`set-backend-service`, `rate-limit`, `rate-limit-by-key`; document types and entities are refused). CloudFormation ECS (memory in MiB, container port, environment, desired count without a scaler, owner tags). Terraform maps from services to teams under a key that says who owns, runs or is on call. `.bicepparam` files are read by `records.py` and then by the generic reader; a bare word is a reference and is dropped.
- **Services by name only (`infra.service_names`).** A Quadlet unit, a HAProxy backend, an ECS service, `cmd/<name>/` where a repository has two or more such programs, and `<folder>/Dockerfile` with `ENTRYPOINT` or `CMD`. Products (`nginx`, `postgres`), words for a purpose (`build`, `docker`, `migrate`) and `GENERIC_NAMES` are no services.
- **Not read.** Template functions of CloudFormation, Kong route scoping beyond a doubt, HAProxy rules in `defaults` or in a front end with several back ends, policies that are not `.xml` files.

## Application formats (2026-12-31, `appformats.py`)

Fixed rules for common application formats; no model, nothing executed. Tests: `tests_kblayer/test_appformats.py`.

- Read as trees by the generic reader: JSON5 and `.jsonc` (a comment that is only a unit, directly above a number whose key names none, gives the unit), HOCON `.conf` (the roots `play`, `akka`, `pekko`, `ktor` are dropped from paths), Elixir `config/*.exs` (only applications that are known services; blocks under a condition are left out except `config_env() == :env`), Python `settings.py`, `config.py` and `settings/<environment>.py` (top-level upper-case literals, `timedelta`), `.properties` with `%profile.` prefixes and Spring `on-profile` documents (an unknown profile is left out).
- A default that the environment may replace (`os.environ.get(NAME, default)`, `System.get_env`, `${?NAME}`) is recorded with a doubt.
- A map of names to addresses gives calls with witness `address`, never a complete list.
- Graphviz `digraph` and Structurizr relations are calls of a list. A label that says something else drops the edge and makes the caller's list incomplete; a dashed arrow, or a graph whose name speaks of data, events, deployment or order, gives a doubt.
- API Blueprint, TypeSpec (`@route` with a verb; a file with `@autoRoute` gives nothing) and Go 1.22 route patterns give endpoints of the file's service; `os.Getenv("NAME")` gives a configuration key.
- OpenAPI `info.contact.name` is an owner without a doubt only when it reads "<name> team" (or squad, crew, guild, tribe), is no support desk and no other source names an owner.
- Durations spelled in full with a space (`10 seconds`, `5 minutes`) are now read; before, they gave nothing.

## More statements of pages (2026-12-31)

All in `conformance.py`.
- **Words.** "Time budget", "max wait", "maximum wait", "patience" and "gives up after" name a time limit, as "deadline" and "time limit" do. A key of the service in brackets behind such a value says which key is meant. "Does not retry by itself" is zero retries. "Do not retry" without "we" or "they" or a service before it is advice, and what callers or clients do is not about the service.
- **Units.** A unit in brackets in a label or column head, "(ms)", "(MiB)", "(per minute)", is the unit of a bare number in the value. A unit in a camel-case key (`saveTimeoutSeconds`) counts as one in capitals does.
- **Shapes.** "`key` = value" at the start of a line or cell, for a key of the sources, with at most a remark behind it. A list of calls ends before a sentence about another relation. "Caller | its limit | Callee | its limit": only columns that name their side ("caller", "callee", "its") state values. "Service | Method | Path": an empty service cell is the service above.
- **Version.** What stands in brackets behind a version is something else. A version that only an API description gives is compared and shown when the line says it is from there, or when nothing else gives the service a version, the description lies in the service's folder and the number is no placeholder such as 1.0.0. Otherwise it stays hidden.
- **Port.** A port under `Kestrel:Endpoints:*:Url` in an app settings file, or `play.server…port` and `quarkus.http.port` in an application settings file, is not doubted for standing under that block. Dotted keys of `.properties` and HOCON files that the system map does not read as ports are still not read.

## One kind of fact across all services (2026-12-31, `across.py`)

- **`facts` with subject `*`** (or "all services") and one kind: a row `service | value | environment | file:line | marks` for each value. A file that recurs is given once under `files`, with `*` for the service's name. Marks: `only a page says so`, `sources differ`, `unsure`. `not_stated_or_not_read_for` names the services without a value; that is never "none". At most 6,000 characters; `rows_left`, `next` and `skip` give the rest. Kinds: owner, version, port, timeout, retries, rate, body, memory, replicas, calls, callers.
- **`find`.** A question that names no service, asks "which services ...", "how many services ..." or for the longest or highest, and names one kind, leads with this table (3,500 characters). A plain comparison with a number (`at least`, `more than`, `or more`, `above`, `below`, `under`, `at most`, `exactly`, "port N") is evaluated by the normalised value: `matching`, `rule`; unsure values do not count. For "longest" and "highest" the rows go by value and the reader compares. "Which services does TEAM own" gives the team's services. A team or service that is not known is said.
- **`under`** takes several roots or prefixes.

## Windows, macOS and Linux (2026-12-31)

Tested on Windows 11 and on Ubuntu 24.04 under WSL. **Nothing has been run on macOS**; a file system that ignores case was stood in for by patching the two helpers below.

- **Letter case (`store.ignores_case`, `name_key`, `relative_under`).** Asked of each root's file system, once per process, not taken from `os.name`. Where case is ignored (Windows, macOS by default) a path finds its entry in any spelling; outside Windows composed and decomposed letters count as one there too. Elsewhere names are exact.
- **One folder, two spellings (`store.same_file`, `is_within`).** The check that the state folder and outputs lie outside every root, the roots of a state, and the projects of the install record compare the folders themselves, not their text.
- **PowerShell.** A backslash in a path of a cmdlet or of `Set-Location` is a separator on every system. In bash and in inline Python it stays part of the name.
- **Commands for a person (`store.command`, `store.quoted`).** `py` on Windows, else the running interpreter, quoted for the shell. The hook and server entries are argument lists, which no shell reads.
- **State folder.** Outside Windows the databases are 0600, and folders the layer makes (or an empty one it is given) are 0700. A folder that holds other things keeps its mode. Output written elsewhere (`--out`) follows the user's umask.
- **Closed pipe.** Outside Windows the server ends with code 0 when the client has gone. On Windows it still ends with code 120 and a note on stderr.

## Two levels, and further shapes of pages (2026-12-31, `shapes.py`)

Tests: `tests_kblayer/test_shapes.py`, invented names only. Measured with the whole layer: [what is missed](../docs/results/2026-12-31-what-is-missed.md).

- **`finding.display`.** 1: certain. 2: to check, with `detail.to_check` (one sentence) beside `hidden_because`, so that counts of shown and hidden findings are as before. 0: nothing to look at (the comparison stage shows it, the same value stands as another statement, the page belongs to another deployment, `512 MB` beside `512 MiB`, CODEOWNERS names people). Code that means "shown" asks for `display = 1`, not for a true value.
- **To check** are the other hidden differences, and: whom a page says to call when the owner is another team; a team that no source knows; several values in one text, none of them the source's; a column whose values only have the type of a kind of fact; a sentence that "since" or "once" left undecided; an endpoint that a page only implies.
- **Teams.** Every team that a source or a page names. `south-eng`, "South Engineering", "South", `@x/south`, `#south-help` and an address are one team; a bare word in prose counts only with a capital.
- **Owners.** A team beside a list of services (table, list item, heading "## South"), "looks after", "belongs to", "South's quillfin", "the South services".
- **Columns without a telling head.** Judged by their values against the map: at least half of the rows with a known value agree (more than half, and two, on a sheet with a code or alert column) makes it certain. Heads such as latency, retention or interval are left alone, as are tables that name the setting in a column.
- **Values.** Brackets behind a name, budgets and "gives up after", "Prod / Staging" with "10 s / 25 s", retries in words, values inside a remedy.
- **Settings.** A key that no source holds, where the service has one key of that kind: certain when a word of the name or the value shows that it is the same, else to check.
- **Not covered.** Teams of which a page only writes a plain word; a list under a team heading that is a table or a paragraph; "not retried" about some calls only; rate columns without a time unit; endpoints implied in other words.

## Relations between services (2026-12-31, `relations.py`)

What pages say about who calls whom, beside "Calls: a, b". `conformance.py` calls it; the findings keep the detector `conformance.dependencies`.

- **Two levels.** `display = 1` is certain. `display = 2` is **to check**: the detail holds `to_check`, one sentence that says why. It is not counted under `shown`; `run` counts it under `to_check`. A finding with `hidden_because` stays `display = 0`.
- **Shapes.** Called-by columns, labels, sentences and bulleted lists; "no service calls it"; a number of callers. A service's own list in prose or under "Dependencies", "Calls", "Neighbours"; "it calls nobody". "Then check" columns and "check a and b". Columns of address keys (`OSMUND_ADDR`). Tables with several services in a cell, rows that continue the row above, "Caller | Callee". Mermaid, DOT, PlantUML, sequence diagrams, arrows in text.
- **Certain.** A caller or call that the sources show and a list lacks. A listed caller or call that the sources do not show, only when the sources hold the caller's calls (at least one plain address or a declared list of its own).
- **To check.** Among others: a sentence in running text, a list of services to check, "upstream" without "downstream", "consumers" and "clients", a dashed arrow, a drawing that does not hold the called service, a row for several services, a call that only one environment shows while the page names none.
- **Open lists** ("such as", "mainly", "among others", "for example" and the like) miss nothing. Names that they do hold are still checked, except in sentences that `_NOT_PRESENT` leaves out ("for example").
- **Changed behaviour.** Differences that were hidden because the files do not agree on whom a service calls, or because of a doubt about its calls, are now to check. An address that several services load stays hidden.
- **Not read.** "A is a caller of B", "B receives requests from A", `graph` (undirected) in DOT, `C4`/Structurizr blocks on pages, images, ASCII boxes, arrows that span lines, arrows between nodes that name no known service.
- **A column judged by what it holds.** Where most services of a column call, or are called by, the service of their row, the column is read as such whatever its head says; its differences are to check.
- **A list that lacks something never agrees.** When the sources show a call that an incomplete-looking list does not name and no difference is shown, the list is `not checked`, with the missing names.
- **No known call at all** is a difference to check only when the service has files of its own and at least a third of such services show calls. Otherwise it is `not checked`: the calls stand in code that no rule reads.
- **Measured** with the whole layer: [what is missed](../docs/results/2026-12-31-what-is-missed.md).

## 2026-12-31: the account of every line

Why: a match of some values was reported as a match of the passage, one wrong row marked a whole table, and what was not decided was not mentioned. Module `account.py`.

**Table `account`** (written at the end of the conformance stage; `meta.account_scan_id` says for which scan):
`root_id, root, path, line, end_line, offset_line, start, end, body_hash, value, service, kind, state, reason, source, finding_id`.
`state` is `agrees` (compared, with the place in `source`), `differs` (a finding with `display = 1`), `to check` (a finding with `display = 2`, with `to_check` in its detail) or `not checked` (with a reason). One row per value a page states; `start`/`end` are offsets in the passage. A read adds the findings stored now, so a finding's `display` is current. `compare.run` also writes `compare_matched(left_hash, start, end, root_id, path, line)`: the values equal to one of a linked source, none over a weak link, and over an inferred link only with equal labels.

**Left out**: front matter, code blocks that show example data, dates, list and heading numbers, times of day, "section 4.2" and similar, HTTP status codes in prose or a code column, ordinal columns. In doubt a text stays in as `not checked`.

**Rules for every output**
- `VALUES_MATCH_SOURCE` only when every value on the lines, passage or file asked about is `agrees`. Otherwise, without a shown problem, `UNVERIFIED` with how many agree and which do not. A file without an account keeps a match only when the comparison matched every value of the passage.
- `kb_check` with `lines` judges those lines; a difference elsewhere in the passage is named in `elsewhere`. Entries carry `to_check`, `not_checked` and `agree` (with lines: places; without: a count). Lists cut by size say how many places are missing and name `kblayer unchecked PATH`.
- Notes: differences, then to-check entries, then one `not checked:` line, which is left out first when the room is short.
- `kb_facts`: `pages_to_check` and `pages_not_checked` beside `pages_that_differ`. `status`, `mount`, alerts and the overlay give the totals. `kblayer unchecked [PAGE]` lists every open value.

**The safety net.** Patterns cannot foresee every wording. A line that names another service, a team, retries, a deletion, a setting in code marks, a count of services, or something in an owner or caller column that no source knows gets a `not checked` entry when no rule has judged it. So does a table row about a service whose words no rule reads.

**A value without a counterpart** in the closest source passage is to check, not a difference, when the page does not name its source.

**Limits.** `agrees` means that the value equals one that a source states at the named place; meaning is not checked. A sentence in words that holds none of the things above, and facts that a page leaves out, are not listed. The all-services table (`kb_facts` with service `*`) does not carry the three lists.
