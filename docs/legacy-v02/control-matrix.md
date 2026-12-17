# Control matrix — GKIF 0.2.0

All rows are partial technical contributions. No standard certification or legal compliance finding. The institution must ratify control objectives, ownership and test criteria. A test of a local mechanism does not establish operational effectiveness.

## C01 — Local source inventory and snapshot integrity

**Reference scope:** DORA 8–9; ISO 25012; ISO 5259

**Implemented:** Manifest reconciliation, captured bytes, SHA-256, immutable-by-convention snapshot

**Evidence:** Local tests; quality tool

**Remaining gap:** Upstream completeness, authenticity, ACLs and signed inventory

## C02 — Preserve evidence and derivation

**Reference scope:** DORA 9; ISO 25012; 5259; PROV-O

**Implemented:** Exact source passages, candidate/review basis, source classes and hashes

**Evidence:** Anchor, quote and snapshot corruption tests

**Remaining gap:** Semantic fidelity, upstream signatures and interoperable provenance export

## C03 — Ontology discovery and review

**Reference scope:** ISO 42001; 23894; 5259-5; SKOS; SHACL

**Implemented:** Typed candidates separate from reviewed declarations; review-export

**Evidence:** Candidate and promotion tests

**Remaining gap:** Domain ontology ownership, authenticated review, broader extraction coverage

## C04 — Temporal and identity constraints

**Reference scope:** DORA 8–9; ISO 25012; 5259

**Implemented:** Effective and recorded dates; exact type/literal; route ambiguity

**Evidence:** Temporal and ambiguity tests

**Remaining gap:** Cross-system identity governance and authoritative time metadata

## C05 — Mandatory evidence and abstention

**Reference scope:** ISO 25059; 25058; NIST AI 600-1

**Implemented:** Contract routes, cardinality, bindings, limits, checks; incomplete routes block readiness

**Evidence:** Contract, budget, incomplete branch tests

**Remaining gap:** Semantic sufficiency; reviewed domain-specific requirements; causal validation

## C06 — Independent submission structure

**Reference scope:** ISO 42001; 25059; NIST AI 600-1

**Implemented:** Exact citations and check acknowledgments; no automatic diagnosis approval

**Evidence:** Submit rejection and candidate isolation tests

**Remaining gap:** Semantic reviewer and enforced downstream acceptance

## C07 — Trace, replay and anomaly evidence

**Reference scope:** DORA 10, 13; RTS Art.12; ISO 42001

**Implemented:** Run IDs, recorded paths, ledger, snapshot diff

**Evidence:** Replay, audit and quality tests

**Remaining gap:** Protected centralized logs, retention, authenticated identity, alerting

## C08 — Resilience and release control

**Reference scope:** DORA 7, 11–12, 24–25; ISO 29119-2; SSDF

**Implemented:** Writer lock, atomic snapshot publication, tests, ZIP checksums, retained snapshots

**Evidence:** Concurrency and release tests; deep benchmark

**Remaining gap:** Backups, recovery drill, signed builds, load and failover validation

## C09 — Confidentiality and retrieval authorization

**Reference scope:** DORA 9; ISO 27001/27002

**Implemented:** Loopback, token and Host/Origin checks; separate state directory

**Evidence:** Real HTTP and negative request tests

**Remaining gap:** No multi-user ACL inheritance, SSO, DLP, encryption or revocation enforcement

## C10 — AI operating boundary and third party

**Reference scope:** DORA 5–6, 28–30; ISO 42001/23894/42005

**Implemented:** Local model-free engine; MCP calls; custom agent guidance

**Evidence:** MCP subprocess and tool inventory tests

**Remaining gap:** Enterprise Copilot approval, contracts, supplier review, actual client UAT

## C11 — Data quality visualization and evaluation

**Reference scope:** ISO 5259; TR 5259-6; ISO 25058; 29119-2

**Implemented:** Studio views, quality and diff; synthetic benchmarks

**Evidence:** 51 unit/integration tests; offline rendering

**Remaining gap:** Representative corpus, blind reviewers, calibrated thresholds and GUI UAT

## C12 — Controlled technical instructions

**Reference scope:** ASD-STE100 Issue 9; ISO 42001

**Implemented:** Defined terms, short active instructions, explicit requirement identifiers

**Evidence:** Document review; sample procedures

**Remaining gap:** Official dictionary and specialist conformance review
