---
title: Releases
origin: derived
derived_from:
  - repos/tech-guide/how-to/release.md
  - repos/tech-guide/reference/services-by-port.md
  - repos/hire-core/README.md
  - repos/depot-ops/README.md
  - repos/web-counter/run/production.yaml
  - repos/web-counter/run/staging.yaml
  - repos/api-gateway/README.md
  - repos/api-gateway/check.sh
---

# Releases

## Steps

1. Change the version in two places: where the program keeps it, and in the deployment file.
2. Deploy to staging and ask a depot to try it.
3. Deploy to production **in the morning, never after lunch**.
4. Update the README and the tech guide within the same week.

[machine-pulse](services/machine-pulse.md) and [credit-watch](services/credit-watch.md) have no staging. Read those changes twice instead.

## Where the version is kept

| Repository | In the program | Deployment file |
|:--|:--|:--|
| `hire-core` | `lib/version.rb` | `<service>.nomad.hcl` |
| `depot-ops` | `mix.exs` of the app | `<service>.nomad.hcl` |
| `accounts` | `__init__.py` | `<service>.nomad.hcl` |
| `web-counter` | `package.json` | `run/production.yaml`, `run/staging.yaml` |

## Deploying

For a Nomad service, run the job with the environment as a variable:

```sh
nomad job run -var environment=staging hire-desk.nomad.hcl
```

web-counter runs on Cloud Run; its files are applied with `gcloud run services replace`.

The apps in `depot-ops` share a repository but are released one at a time. `mix test` at the top of that repository tests all of them.

## Rolling back

Within 90 minutes of a release, anyone may roll it back. Later than that, ask the owning team first, because customers will have signed contracts by then. Teams are listed in [ownership and contacts](ownership-and-contacts.md).

## Gateway changes

The gateway follows its own path: edit `kong/kong.yml`, run `check.sh`, have a colleague read the change, and merge. Kong is then restarted one machine at a time. See [configuration](configuration.md).

## Current versions

| Service | Version |
|:--|:--|
| web-counter | 17.2.0 |
| hire-desk | 10.4.2 |
| machine-register | 3.7.0 |
| price-list | 6.0.9 |
| yard-board | 2.13.1 |
| workshop-queue | 1.9.11 |
| haulage-planner | 4.5.0 |
| machine-pulse | 0.42.3 |
| invoice-press | 2.21.6 |
| deposit-box | 5.6.1 |
| credit-watch | 0.16.4 |

This table dates with every release. The deployment file is the authority.
