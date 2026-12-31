# The arms

All arms get the same questions in the same batches, the same answer format, the same limits on where to look, and the same wiki round. `run_brief.py` prints the exact text. The arms differ in these points only:

| Arm | Folders | "Check each answer against the source files" | Added |
|---|---|---|---|
| **O** originals only | `repos/` | yes | nothing |
| **W** wiki only | `wiki/` | no, there are no source files | nothing |
| **V** verify | `wiki/`, `repos/` | yes | nothing |
| **L** layer | `wiki/`, `repos/`, `tools/` | yes | a description of four commands of the layer |
| **T** perfect notes | `wiki/`, `repos/` | yes | status notes made from the labels |
| **D** degraded notes | `wiki/`, `repos/` | yes | the same notes, half of them hidden at random, one in five of the rest stating the opposite |

T and D exist in two wordings:

- `--wording verdict`: "differs from source" or "values match source";
- `--wording evidence`: the same, with the source file and line and, where they differ, both values.

The agents in arm D are not told that notes can be wrong. The random choice in D uses a fixed seed, so every batch sees the same notes. Both arms get the notes for the whole wiki, not only for the questions in the batch.

**V is the comparison that matters.** L, T and D add something to V and change nothing else.

## Running a batch

```
py -3.12 experiments/workspace.py arm --arm V --round 3 C:/work/a1
py -3.12 experiments/run_brief.py --arm V --round 3 --batch 1 --workspace C:/work/a1
```

Use a neutral folder name, because the agent sees it. For arm L, first run `py -3.12 tools/kb.py scan repos wiki` in that folder. Give each batch to a fresh agent of the same model and settings, and a folder of its own, so that no agent finds another one's `answers.json`. Save the result as `experiments/runs/<arm>/batch-<n>.json`, with `T-verdict`, `T-evidence`, `D-verdict` and `D-evidence` as folder names for the wordings. A repeated run is `batch-<n>.run2.json`.

There are five batches of twelve fact questions (1 to 5) and three of four task items (6 to 8). Mix the arms in the running order rather than finishing one arm before the next.
