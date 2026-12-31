"""How much the hop paths of repeated runs differ. Input: the JSON written by trajectories.py.

For every group of runs (label before the last "/"): hops per run, distinct files per run, the files every
run read, the files only one run read, mean pairwise Jaccard similarity of the file sets, mean normalised
edit distance of the hop sequences, and the entropy of the first three hops. No language model is involved.
"""
from __future__ import annotations

import collections
import itertools
import json
import math
import sys


def edit_distance(a: list[str], b: list[str]) -> int:
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (x != y)))
        previous = current
    return previous[-1]


def entropy(items: list) -> float:
    counts = collections.Counter(items)
    total = sum(counts.values())
    return -sum(c / total * math.log2(c / total) for c in counts.values()) if total else 0.0


def main() -> int:
    paths = json.load(open(sys.argv[1], encoding="utf-8"))
    groups: dict[str, dict[str, list[str]]] = collections.defaultdict(dict)
    for label, hops in paths.items():
        name = label.split(":", 1)[-1]
        groups[name.rsplit("/", 1)[0]][name] = hops
    out = {}
    for group, runs in sorted(groups.items()):
        if len(runs) < 2:
            continue
        files = {k: {h for h in v if h.startswith(("wiki/", "repos/"))} for k, v in runs.items()}
        pairs = list(itertools.combinations(runs, 2))
        jaccard = [len(files[a] & files[b]) / len(files[a] | files[b]) if files[a] | files[b] else 1.0 for a, b in pairs]
        distance = [edit_distance(runs[a], runs[b]) / max(len(runs[a]), len(runs[b]), 1) for a, b in pairs]
        union = set().union(*files.values())
        counts = collections.Counter(f for s in files.values() for f in s)
        out[group] = {
            "runs": len(runs),
            "hops_per_run": [len(v) for v in runs.values()],
            "distinct_files_per_run": [len(s) for s in files.values()],
            "bulk_reads_per_run": [sum(h.startswith("bulk:") for h in v) for v in runs.values()],
            "files_read_by_any_run": len(union),
            "files_read_by_every_run": sum(1 for f in union if counts[f] == len(runs)),
            "files_read_by_one_run_only": sum(1 for f in union if counts[f] == 1),
            "mean_pairwise_jaccard_of_files": round(sum(jaccard) / len(jaccard), 3),
            "mean_normalised_edit_distance_of_paths": round(sum(distance) / len(distance), 3),
            "distinct_first_three_hops": len({tuple(v[:3]) for v in runs.values()}),
            "entropy_of_first_three_hops_bits": round(entropy([tuple(v[:3]) for v in runs.values()]), 2),
        }
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
