# sample-registration

Gives every tube that arrives a laboratory number and ties it to an animal, an owner and the tests that were ordered.

- **Owner:** Specimen Desk
- **Version:** 7.4.0
- **Port:** 6110
- **Runbook:** `engineering-docs/runbooks/sample-registration.md`

## API

The contract is `contracts/sample-registration.openapi.yaml`.

- `POST /v2/samples` adds an entry.
- `GET /v2/samples/{sampleId}` returns an entry.

The ingress lets 1300 req/min through per client. It refuses a request body above 12 MiB.

## Relations

sample-registration depends on result-store and test-billing. analyser-bridge is not allowed to call sample-registration.

## Worth knowing

A laboratory number is printed before the sample is saved. Numbers without a sample are therefore normal and are never handed out a second time.
