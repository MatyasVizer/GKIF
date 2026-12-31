# hire-core

The three Ruby programs without which no machine leaves a yard.

- [hire-desk](services/hire-desk/README.md) for the contracts
- [machine-register](services/machine-register/README.md) for the machines
- [price-list](services/price-list/README.md) for the money

Each folder is complete: code, settings, API description and Nomad job. `nomad job run -var environment=staging hire-desk.nomad.hcl` puts one of them on staging.
