# panettone

Writes each shop a weekly statement of what was delivered, what came back and what is owed.

> The Tamar squad looks after panettone.
> Release 6.8.2 is running.

## Requests

* `POST /v2/statements`: a new statement
* `GET /v2/statements/{statement_no}`: one statement, as it stands

They arrive on port 17120. A body may have 3 MiB at most. The gateway does not lead to panettone, so nobody counts its requests.

## Time

In production panettone gives up after 17 seconds, in staging after 26 seconds. The setting is called `statement-run-timeout` and is in `src/main/resources/application.properties`, once for each profile.

## Neighbours

To do its work, panettone calls bannock, injera and farinata.

If a call fails, panettone makes 2 retries before it reports an error.

## A word from the shop floor

Weeks end on Saturday here, because the shops do their books on Sunday.

## Working on it

`./gradlew quarkusDev` starts it on your machine. `cloudformation.yaml` describes how it runs at Amazon.
