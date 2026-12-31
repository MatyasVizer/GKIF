# Making the wiki

The wiki is written by one language-model worker and then maintained by others. Nobody plants errors. Use a fresh worker, without the conversation of an earlier one, for every step.

Run everything from the repository root. `WORK` is a folder outside this repository with a neutral name, for example `C:/work/wiki-0`; use a new one for each step. `workspace.py` copies only the permitted files there and prints the brief with the right paths. Give the worker that text and nothing else.

| Step | Command or action |
|---|---|
| 1. Generate | `py -3.12 experiments/estate_gen.py` |
| 2. Freeze questions | `py -3.12 experiments/questions.py`, then commit `questions.json` and `questions.sha256` |
| 3. Round 0 | `py -3.12 experiments/workspace.py writer WORK0`, run the worker, then `py -3.12 experiments/workspace.py collect WORK0 --round 0` |
| 4. Change the truth | `py -3.12 experiments/estate_gen.py --apply-change-set` |
| 5. Rounds 1 to 3 | For each N: `workspace.py maintainer WORKN`, run a new worker, `workspace.py collect WORKN --round N` |
| 6. Label | `py -3.12 experiments/label.py --round N`, fill in `estate/review_rN.json`, run it again |

`collect` replaces `estate/wiki/` and keeps a copy in `estate/wiki_rounds/rN/`. It refuses to overwrite a round.

## Estate B, the held-out estate

It needs round 0 only: a wiki written once, after which the truth moves. Commit `experiments/estate_b/` before the first step, so that the questions are fixed before any wiki exists.

```
py -3.12 experiments/workspace.py writer C:/work/wiki-b0 --estate experiments/estate_b
```

Give the printed text to a fresh worker. When it has finished:

```
py -3.12 experiments/workspace.py collect C:/work/wiki-b0 --round 0 --estate experiments/estate_b
py -3.12 experiments/estate_gen.py --data experiments.estate_data_b --apply-change-set
py -3.12 experiments/label.py --round 0 --estate experiments/estate_b
py -3.12 experiments/questions.py --check --estate experiments/estate_b
```

A person fills in `experiments/estate_b/review_r0.json` and checks the facts under `to_confirm` in `labels_r0.json`; then run the `label.py` line again. Do this before the layer's output on this estate is seen.

For track D of `bench/`, use `--vocabulary experiments.estate_data_b` and `--round r0`. The default there is `r3`, which this estate does not have.

`label.py`, `run_brief.py`, `score.py`, `workspace.py` and `questions.py` all take `--estate`. Without it they work on the first estate.

## Rules

- Step 4 comes after round 0 and before round 1. The generator refuses to go back to the base state without `--force`.
- Maintainers never see `repos/`, so they cannot notice that the truth has moved. That is the situation under study: the team changed the services and nobody told the wiki.
- **Round 3 is the round to report**, whatever it looks like. Rounds 1 and 2 show the development. Do not choose the round with the most errors and do not add rounds to get more.
- Do not repair or reject a worker's result because it contains too many or too few errors. Repeat a step only if the worker failed (no pages, wrong folder), and note it.
- Record the model name, date and full brief for every step in the run notes.
- Do not mention the purpose to a worker.
