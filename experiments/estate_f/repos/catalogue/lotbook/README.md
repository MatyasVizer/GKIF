# lotbook

### What is it for?

Holds the description, the photographs and the condition report of everything we sell or have sold.

### How do I talk to it?

On port 9050. The request `POST /v5/lots` adds a lot and `GET /v5/lots/{lotId}/full-entry` returns a lot.

The largest body lotbook reads is 24 MiB.

### Which other programs does it call?

While it works, lotbook calls guideprice.

### How long may it take?

The time budget of lotbook is 4 seconds in production and 11 seconds in staging. The setting is `lotQueryTimeoutSeconds` in `src/main/resources/application.yml`, in the section of the environment.

### Which version is out, and whose is it?

Version 7.0.5 is out. lotbook belongs to team Indigo.

### Is there anything odd about it?

Descriptions are written by specialists and are part of the contract of sale. Nobody else corrects them, not even a spelling mistake.
