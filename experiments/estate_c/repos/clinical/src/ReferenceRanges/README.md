# reference-ranges

Knows which values are normal for which species, breed and age. If there is nothing for a breed, the answer is that of the species, with a remark. Greyhounds are the classic example of why the remark matters.

**Team:** `clinical-data`

## Contract

The gRPC contract is in `proto/`. The same calls are open to HTTP clients, on port 5261:

1. `POST /v1/normal-ranges` stores a new entry
2. `GET /v1/normal-ranges/{range_id}` reads one entry

A request body can hold 1 MiB at most. The rate limit for a client is 8400 requests per minute.

## Dependencies

reference-ranges depends on no other service.

## Build

`dotnet test`, then `dotnet publish`. The version (1.28.2 at present) is in the project file.
