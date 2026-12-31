#!/bin/sh
# Run before every merge.
set -eu
docker run --rm -v "$PWD/kong:/kong" kong:3.8 kong config parse /kong/kong.yml
