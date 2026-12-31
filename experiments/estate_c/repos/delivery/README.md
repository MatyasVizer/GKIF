# Delivery

What runs on the Kubernetes cluster is what is in this repository. Each folder in `apps/` holds the values for our common Helm chart: `values.yaml` for all environments, and one more file per environment. Argo CD applies a change within minutes of the merge.

The back office is not here. It has its own `infra/` folder.
