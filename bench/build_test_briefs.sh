#!/usr/bin/env bash
# Scan, serve and write the briefs of every test arm. Run once, after the freeze digest is recorded.
#   bash bench/build_test_briefs.sh RUNS_ROOT [TEST_ESTATE [VOCABULARY_MODULE [WIKI_ROUND]]]
# RUNS_ROOT is a folder outside this repository. Without TEST_ESTATE track D is left out.
set -euo pipefail
cd "$(dirname "$0")/.."
runs="${1:?give a runs folder outside this repository}"
estate="${2:-}"
vocabulary="${3:-experiments.estate_data}"
round="${4:-r3}"
py=.venv-bench/Scripts/python.exe
all_arms="R-bm25 R-dense R-prompt G-notes G-find A-plain A-gov"
three_arms="R-bm25 R-prompt G-notes"

"$py" -m bench.freeze

"$py" -m bench.govern scan --track H --split test
"$py" -m bench.govern scan --track H --split test-undated
"$py" -m bench.govern scan --track V --split test
for split in test test-control test-undated test-undated-control test-top1 test-top1-control; do
    "$py" -m bench.govern serve --track H --split "$split"
done
"$py" -m bench.govern serve --track V --split test

"$py" -m bench.briefs --track H --split test --arm $all_arms --runs-root "$runs"
"$py" -m bench.briefs --track H --split test-control --arm $all_arms --runs-root "$runs"
for split in test-undated test-top1 test-top1-control; do
    "$py" -m bench.briefs --track H --split "$split" --arm $three_arms --runs-root "$runs"
done
"$py" -m bench.briefs --track V --split test --arm $all_arms --runs-root "$runs"

if [ -n "$estate" ]; then
    "$py" -m bench.estate --split test --estate "$estate" --questions "$estate/questions.json" --vocabulary "$vocabulary" --round "$round"
    "$py" -m bench.retrieve run --track D --split test
    "$py" -m bench.govern scan --track D --split test
    "$py" -m bench.govern serve --track D --split test
    "$py" -m bench.briefs --track D --split test --arm R-bm25 R-prompt S-bm25 G-notes --runs-root "$runs"
fi
