# brackle

### What is it?

brackle knows what a cubic metre costs, for whom and since when. The board decides the prices; brackle only applies them.

### Whom do I ask?

Ask the Bramble crew. Their channel is open to everybody.

### How do I call it?

`POST /api/v2/tariff-tables` creates, `GET /api/v2/tariff-tables/{table_id}` fetches. It answers on port 8236. Please stay below 2,700 requests a minute.

### What does it call?

brackle does not call any of our other services. When a call fails, brackle tries again, up to two times, before it reports an error.

### What surprises people?

A tariff table has a first day but no last day. It ends when the next one begins, so a table entered too early changes prices without a warning.
