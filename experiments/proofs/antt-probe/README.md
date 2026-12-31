# Proof probe with AnTT (2026-12-23)

Three small laws of the status kernel, stated and machine-checked with AnTT, the proof assistant published with Anthropic's Rattle. Report: `docs/research/2026-12-23/15-rattle-probe.md`.

| File | What it holds |
|---|---|
| `src/Status.antt` | The four-valued status, its combining table, and the proofs that combining is associative, commutative and idempotent and that adding evidence is monotone |
| `src/Ledger.antt` | A recount by state equals the number of items |
| `src/Headline.antt` | A two-line example showing that the file headline is **not** monotone: one more unmatched passage turns "match" into "unverified" |
| `controls/` | Three deliberately false versions, which the checker refused |
| `03-python-exhaustive.py` | The same table checked by trying every case in Python, for comparison |
| `01-install.sh`, `02-check.sh`, `downloads.txt` | How the toolchain was built in a container and what was downloaded |

These files are a model of the laws, not the product's code. Nothing in `kblayer/` depends on them. The toolchain is a research preview with one commit and no releases; it was built in a Docker container (about 30 minutes) and is not kept in this repository.
