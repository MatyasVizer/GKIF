#!/bin/bash
# Runs INSIDE the container. Installs the toolchain and builds AnTT only.
set -euo pipefail
t(){ echo "[$(date -u +%FT%TZ)] $*"; }
export DEBIAN_FRONTEND=noninteractive
t start
apt-get update; apt-get install -y --no-install-recommends ca-certificates curl git gcc g++ make libc6-dev time python3
t apt-done
cd /root
U=https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init
curl -fsSL -o rustup-init $U; curl -fsSL -o rustup-init.sha256 $U.sha256
ls -l rustup-init; cat rustup-init.sha256; echo "$(cut -d' ' -f1 rustup-init.sha256)  rustup-init" | sha256sum -c
chmod +x rustup-init; ./rustup-init -y --no-modify-path --default-toolchain none --profile minimal
export PATH=/root/.cargo/bin:$PATH
t rustup-done
git clone --depth 1 https://github.com/anthropics/rattle.git /root/rattle
cd /root/rattle; git log -1 --format='%H %cI %s'; du -sh .git . | cat
t clone-done
cd antt
# Deviation from the README: the release profile asks for "fat" LTO with one codegen unit and about
# 9 GiB; this Docker engine has 7.7 GiB. LTO off, 16 units. overflow-checks stays on, as the README requires.
export CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
rustc --version; cargo --version; gcc --version | head -1
t build-start
/usr/bin/time -v cargo build --release --locked -j 8 -p antt -p antt-core
t build-done
ls -l target/release/antt target/release/antt-core; du -sh target /root/.cargo /root/.rustup
sha256sum target/release/antt target/release/antt-core
t end
