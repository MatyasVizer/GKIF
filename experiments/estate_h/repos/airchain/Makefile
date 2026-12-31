STAGE ?= staging

.PHONY: build test install

build:
	go build ./...

test:
	go test ./...

# Copies the units and the drop-in of STAGE to the machines listed in deploy/machines.toml.
install:
	./deploy/install.sh $(STAGE)
