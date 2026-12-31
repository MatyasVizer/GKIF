# airchain

Go programs that live in the rack room, a few metres from the studios. They are not in the cluster, because a broken cable to the data centre must not take us off the air.

- [chinook](docs/chinook.md) puts things on air
- [bora](docs/bora.md) makes the streams
- [khamsin](docs/khamsin.md) reads the news agencies

## Layout

`cmd/` has one folder for each program. `deploy/units/` has its Quadlet unit, and beside it a folder with one drop-in for production and one for staging. `deploy/machines.toml` says on how many machines a unit is installed. The requests are in `postman/airchain.postman_collection.json`, ready to be imported.

## Installing

`make install STAGE=production` goes through the machines one after the other and waits for each. Tell the studio first, always.
