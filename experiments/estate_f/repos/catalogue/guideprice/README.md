# guideprice

### What is it for?

Suggests a low and a high estimate from what similar things have fetched before.

### How do I talk to it?

On port 9051. The request `POST /v1/estimates` adds an estimate and `GET /v1/estimates/{estimateId}` returns an estimate.

The largest body guideprice reads is 16 MiB.

### Which other programs does it call?

guideprice works alone and sends no requests to our other programs.

### Who has to stay away?

guideprice may not be called by frontroom.

### How long may it take?

The time budget of guideprice is 38 seconds in production and 70 seconds in staging. The setting is `comparisonTimeoutSeconds` in `src/main/resources/application.yml`, in the section of the environment.

### Which version is out, and whose is it?

Version 3.15.1 is out. guideprice belongs to team Indigo.

### Is there anything odd about it?

It is good at silver and hopeless at paintings. The specialists know this and treat it as a junior colleague.
