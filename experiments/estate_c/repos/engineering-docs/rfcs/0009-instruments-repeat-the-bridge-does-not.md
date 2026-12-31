# RFC 9: Instruments repeat, the bridge does not

| Status | Discussed by |
|---|---|
| Accepted | all teams |

## Problem

After a network fault the same run was stored three times: once by the instrument, and again by our own code.

## Proposal

analyser-bridge makes no retries. The instruments keep a run until it is accepted and send it once more by themselves.

An instrument also must not bring samples into being. analyser-bridge is not allowed to call sample-registration. A run for an unknown number is put aside for a person.

## Alternatives

Recognising duplicates by their checksum. Two instruments round differently, so the checksums differ.
