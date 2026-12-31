# analyser-bridge

Speaks the dialects of the instruments on the bench and turns what they print into runs that the rest of the platform understands.

- **Owner:** Clinical Data
- **Version:** 5.4.3
- **Port:** 6140
- **Runbook:** `engineering-docs/runbooks/analyser-bridge.md`

## API

The contract is `contracts/analyser-bridge.openapi.yaml`.

- `POST /v5/instrument-runs` adds an entry.
- `GET /v5/instrument-runs/{runId}` returns an entry.

The ingress lets 3600 req/min through per client. It refuses a request body above 25 MiB.

## Relations

analyser-bridge depends on result-store and reagent-stock.

## Worth knowing

Instruments report a run when it is finished, not while it is going on. An instrument that says nothing for half a morning may simply be working.
