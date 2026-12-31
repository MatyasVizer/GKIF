# ostwick

Every reading the cooperative has ever accepted is kept in ostwick. It answers questions about one meter quickly and questions about all meters slowly.

Crew: Cobalt · Port: 8131 · Release: 3.5.1

## Calls

```http
POST /api/v3/archive-entries
Content-Type: application/json
```

```http
GET /api/v3/archive-entries/{entry_id}
```

A body of more than 16 MiB is turned away. One sender gets 150 requests per second, counted over a minute.

## Around it

ostwick does not call any of our other services. dunmere must never call ostwick.

Entries are written once. A corrected reading is a new entry that points to the old one, and both are returned unless the caller asks for the latest only.
