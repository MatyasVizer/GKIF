#!/bin/bash
# Runs INSIDE the container. Checks the theorems twice (two kernels) and the negative controls.
A=/root/rattle/antt/target/release/antt; C=/root/rattle/antt/target/release/antt-core
run(){ echo; echo "\$ $*"; /usr/bin/time -f 'wall %e s, user %U s, peak %M KiB' "$@"; echo "exit=$?"; }
date -u
for d in proofs controls; do rm -rf /tmp/$d; cp -r /work/$d /tmp/$d; done
echo "== cold: empty cache"
export ANTT_CACHE_DIR=/tmp/cache-main; rm -rf $ANTT_CACHE_DIR; mkdir -p $ANTT_CACHE_DIR
cd /tmp/proofs
run $A check src
echo "== warm: same command again"
run $A check src
echo "== warm libraries, one file checked with no cache of its own text"
run $A check src/Status.antt
run $A check src/Ledger.antt
echo "== no cache at all"
run $A check --no-cache src
echo "== second kernel, no elaborator"
for t in combine_assoc combine_comm combine_idem combine_monotone combine_least more_evidence; do
  run $C --allow-native-ext nat --show laws.Status.$t $ANTT_CACHE_DIR; done
for t in recount_total ledger_total; do run $C --allow-native-ext nat --show laws.Ledger.$t $ANTT_CACHE_DIR; done
echo "== controls: every one of these must be refused (exit 1)"
export ANTT_CACHE_DIR=/tmp/cache-controls; rm -rf $ANTT_CACHE_DIR; mkdir -p $ANTT_CACHE_DIR
cd /tmp/controls
for f in WrongTable WrongOrder LostState; do run $A check src/$f.antt; done
date -u
