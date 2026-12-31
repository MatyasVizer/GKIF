# signal-infra

What stands around the programs.

`cluster/`
: The Kubernetes cluster in the data centre. Each stage has a list of programs, `production.tfvars` and `staging.tfvars`, with release, port, memory and number of copies. `main.tf` turns the list into deployments. `calls.tf` says who may talk to whom in there.

`edge/`
: HAProxy. The app, the studios and our partners come in through it, each with a key of its own in `X-Radio-Key`. It counts requests per key and turns away bodies that are too large.

`rota/`
: PagerDuty. `services.tf` says which team is called for which program.

## Applying a change

Run `terraform plan -var-file=production.tfvars` in `cluster/`, let somebody else read the plan, then apply it. HAProxy is reloaded by the pipeline and keeps its connections.

The programs in the rack room are not here. They are installed from `airchain`.
