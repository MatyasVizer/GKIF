---
title: Releases
origin: derived
derived_from:
  - repos/studio-manual/docs/habits/releasing.md
  - repos/studio-manual/docs/lists/programs.md
  - repos/airchain/README.md
  - repos/airchain/Makefile
  - repos/airchain/deploy/install.sh
  - repos/airchain/deploy/units/chinook.container
  - repos/signal-infra/README.md
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/editorial/sirocco/README.md
  - repos/editorial/sirocco/pyproject.toml
  - repos/commercial/levanter/package.json
  - repos/commercial/README.md
  - repos/listeners/solano/build.gradle.kts
  - repos/listeners/solano/README.md
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/airchain/deploy/machines.toml
---

# Releases

## When not to release to production

- Between 06:00 and 09:00.
- On election nights.
- During the change freeze for an outside broadcast. It begins 30 hours before the van leaves and ends when the van is back.

## Steps

1. Raise the version in the service's build file and tag the commit.
2. Put the same version into staging and leave it there over one breakfast show.
3. Do the same for production.
4. Listen to the station for a while. It is the best monitoring we have.
5. Bring the studio manual up to date.

| Services | Build file |
|---|---|
| sirocco, tramontana, ostro, harmattan | `pyproject.toml` |
| levanter, pampero | `package.json` |
| solano, zephyr | `build.gradle.kts` |
| chinook, bora, khamsin | the image tag in `airchain/deploy/units/<service>.container` |

If the API changed, update its description too: `manage.py spectacular` for sirocco, tramontana and ostro, by hand for solano and zephyr. See the [API reference](api-reference.md).

## Rolling out in the cluster

1. Change `release` in `signal-infra/cluster/staging.tfvars` or `production.tfvars`.
2. In `cluster/`, run `terraform plan -var-file=production.tfvars` (or the staging file).
3. Have somebody else read the plan.
4. Apply it.

[Pampero](services/pampero.md) is not in `staging.tfvars`, so it has no staging step.

Edge changes are reloaded by the pipeline, and HAProxy keeps its connections.

## Rolling out in the rack room

**Always tell the studio first.** Then, in `airchain`:

```
make install STAGE=production
```

- Without `STAGE`, it installs to staging.
- It goes through the machines in `deploy/machines.toml` one after the other and restarts each unit.
- It installs every unit listed for the stage, chinook, bora and khamsin alike, not just the one you changed.
- Both stages share one unit file, so the version you tried in staging is the one production gets next.

Never restart [chinook](services/chinook.md) while its studio is live.

## Current releases

| Service | Release | | Service | Release |
|---|---|---|---|---|
| bora | 2.8.5 | | pampero | 2.4.7 |
| chinook | 10.3.2 | | sirocco | 6.1.7 |
| harmattan | 0.11.6 | | solano | 13.5.1 |
| khamsin | 0.19.4 | | tramontana | 4.16.0 |
| levanter | 5.9.2 | | zephyr | 8.0.3 |
| ostro | 3.2.8 | | | |
