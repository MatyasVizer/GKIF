# tambrel

Meters send their readings here, directly or through a street collector. tambrel checks the signature, stamps the time of arrival and passes the reading on.

Crew: Lantern · Port: 8110 · Release: 1.15.0

## Calls

```http
POST /api/v1/meter-readings
Content-Type: application/json
```

```http
GET /api/v1/meter-readings/{reading_id}
```

A body of more than 10 MiB is turned away. One sender gets 120 requests per second, counted over a minute.

## Around it

tambrel calls ostwick.

Collectors save up readings while they are offline and deliver them all at once. A steep peak shortly after a power cut is what recovery looks like.
