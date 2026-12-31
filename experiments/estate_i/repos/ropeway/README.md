# ropeway

Programs of the lift stations. They run under NixOS; `flake.nix` has both environments.

- `bowline`: Watches the drive of every lift and passes stop and start orders from the control room to the stations.
- `sheetbend`: Reads the anemometers on the towers and asks for a lift to be slowed when the gusts get strong.
- `carrick`: Knows where each cabin and each numbered chair is on its loop, from the readers on the towers.
