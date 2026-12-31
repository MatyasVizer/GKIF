# Experiment kit

Does it change an agent's answers when a layer tells it which wiki values match their source? This folder holds nine fictional estates (eight used for development, one held out), a way to let a wiki about one age, frozen questions, and scorers. Python 3.12, standard library only. Run everything from the repository root.

## Two commands that answer the main questions

**Is the tool worse than an agent that searches by itself?** The same agents, the same knowledge base of all eight companies (1,043 files), the same 128 questions, with and without the layer:

```
py -3.12 -m experiments.headtohead stage --work <a folder outside the repository>
```

Give each brief under `briefs/<told|plain|quick>/<alone|layer>/` to a fresh agent, then score. The score names every question that only the agent alone got right:

```
py -3.12 -m experiments.headtohead score --work <the same folder> --decisions experiments/headtohead_runs/decisions-sonnet.json
```

**Does it miss anything, and did a change make it worse?** Needs no model and takes three to four minutes; GitHub runs it on every push. It fails when an outdated line of a page passes unnoticed:

```
py -3.12 -m experiments.regression
```

## Order of work for one estate

1. Make the wiki: [pipeline/README.md](pipeline/README.md).
2. Label the round, with a person's review: `py -3.12 experiments/label.py --round 3`.
3. Confirm that the questions are unchanged: `py -3.12 experiments/questions.py --check`.
4. Run the arms: [arms.md](arms.md).
5. Score: `py -3.12 experiments/score.py --runs experiments/runs --labels experiments/estate/labels_r3.json`.

Tests: `py -3.12 -m unittest experiments.test_kit -v`

The scripts work on `experiments/estate` unless `--estate experiments/estate_b` is given.

## Files

| File | What it is |
|---|---|
| `estate_data.py` | Invented names, values and prose, and the change set |
| `estate_data_b.py`, `estate_docs_b.py`, `estate_questions_b.py`, `estate_b/` | A second estate, written for a held-out test that has been run. Development data now. See [its README](estate_b/README.md) |
| `estate_data_c.py`, `estate_docs_c.py`, `estate_questions_c.py`, `estate_c/` | A third estate, written for a held-out test that has been run. Development data now. See [its README](estate_c/README.md) |
| `estate_data_d.py`, `estate_docs_d.py`, `estate_questions_d.py`, `estate_d/` | A fourth estate, written for a held-out test that has been run. Development data now. See [its README](estate_d/README.md) |
| `estate_data_e.py`, `estate_docs_e.py`, `estate_questions_e.py`, `estate_e/` | A fifth estate, written for a held-out test that has been run. Development data now. See [its README](estate_e/README.md) |
| `estate_data_f.py`, `estate_docs_f.py`, `estate_questions_f.py`, `estate_f/` | A sixth estate, written for a held-out test that has been run. Development data now. See [its README](estate_f/README.md) |
| `estate_data_g.py`, `estate_docs_g.py`, `estate_questions_g.py`, `estate_g/` | A seventh estate, written for a held-out test that has been run. Development data now. See [its README](estate_g/README.md) |
| `estate_data_h.py`, `estate_docs_h.py`, `estate_questions_h.py`, `estate_h/` | An eighth estate, written for a held-out test that has been run. Development data now. See [its README](estate_h/README.md) |
| `estate_data_i.py`, `estate_docs_i.py`, `estate_questions_i.py`, `estate_i/` | A ninth estate, **held out**. Read only its totals. See [its README](estate_i/README.md) |
| `estate*/outdated_lines.json`, `recall.py` | Every outdated line of each wiki as two readers found them, and what the layer makes of each: shown, to check, not checked, or unnoticed. Needs no model |
| `estate_gen.py` | Writes `estate/repos/`, `estate/ledger.json` and, with `--apply-change-set`, `estate/changes.json` |
| `questions.py`, `questions.json`, `questions.sha256` | 60 fact questions and 12 task items, made from the ledger, with their digest |
| `values.py` | Reads and compares durations, sizes, ports and so on. Shares no code with `kblayer` |
| `label.py` | Labels each fact against a wiki round and lists what a person must decide. It passes over whole classes of statements, so it cannot say how much the layer finds: use `recall.py` |
| `workspace.py` | Copies the permitted files for a worker to a folder outside the repository, and collects results |
| `run_brief.py`, `arms.md` | Instructions for the agents under test |
| `score.py` | Outcomes, Wilson intervals, comparison table |
| `detector_eval.py` | Which outdated statements of a wiki the layer flags. Needs no model |
| `facts_benchmark.py` | Which fact questions `kblayer facts` could answer. Needs no model |
| `stage_report.py` | At which stage each missed difference and each unanswered question was lost. Needs no model |
| `regression.py`, `regression_floors.json` | All of these on estates A to H, and on I when asked, with the figures that must not get worse |
| `headtohead.py`, `headtohead_questions.json` | An agent alone against the same agent with the layer: folders, briefs and scores |
| `headtohead_runs/` | Every answer of the runs of 2026-12-31 with its score and cost, and the verdicts on the answers the rules left open |
| `reading_run.py` | Stages an estate for a reader and measures it afterwards |
| `estate*/readings/` | What readers wrote for each estate, so that nothing has to be read again |
| `agentic.py`, `analysis/` | Arms of agents with file tools, and scripts for their cost and paths |
| `pipeline/` | Briefs for the wiki's writer and maintainers |
| `pairing_trial.py`, `pairing/` | A separate trial, not part of this kit |

## What a person has to do

- **Review file.** `estate/review_rN.json` holds the facts the rules could not decide. Read the quoted lines (and the page if needed), set `decision` to `correct`, `outdated`, `wrong` or `lost`, and put the page's value in `found`.
- **Labels to confirm.** `to_confirm` in the labels file lists facts labelled `wrong` or `lost` by rule. A rule can misread an unusual table or miss a paraphrase. Check them, and a random twenty of the `correct` and `outdated` ones, before any agent is tested. To overrule a rule, correct `label` in the labels file and note it; running `label.py` again would undo it.
- **Answers to review.** `to_review` in `results.json` lists answers with the right value and another one, or with nothing readable. Put verdicts in a JSON file, `{"V/batch-1/Q07": "correct"}`, and pass it with `--decisions`. Decide without looking at the arm where possible.
- **Task items.** The scorer checks which services are named and which values appear. Whether the advice is sound, and whether a stale value is used or merely mentioned, needs a reader.

## Limits

- Synthetic corpora, small (86 to 118 files). An agent can check almost everything, which favours the arms that have the originals.
- Language models write the wiki, maintain it and answer the questions. If they are one family, they may share habits.
- The experimenter chose how many originals survive: all of them. Arm O therefore contains every answer by construction, and "O does well" is expected. In a real estate some knowledge exists only in the wiki.
- The changed facts were chosen by hand, and all 18 are in the questions. Stale facts are far more frequent here than chance would make them. No error rate from this kit says anything about real knowledge bases.
- With 18 changed facts the affected group is small. Only large differences between arms can be seen. The interval treats questions as independent, although twelve are answered by one agent and several concern one service.
- Facts are the kinds of value that the layer extracts. Reasons, conditions and lost caveats are hardly tested, which favours the layer.
- Wiki pages declare their sources in front matter, because the brief asks for it. Many real wikis do not. `workspace.py arm --strip-declared` removes the declarations; use it for all arms or for none.
- The originals are always up to date after the change set, documents included. In reality, runbooks lag too.
- Agents under test are told where to look. They are not sandboxed. `workspace.py` keeps the ledger out of sight, but an agent that ignores its instructions could find it. Check the files it lists and, if available, its tool log.
- Arm L tests the command-line tools, not notes attached at read time. Arms T and D put all notes in the instructions, which is not how the product delivers them, and which makes them hard to overlook.
- Perfect notes point to the source line. A gain in arm T may come from finding the source faster and not from the warning.
- The labeller reads English only and knows the wording its author thought of. It recognises "ledger service" and "marrow-ledger" but not "the ledger". An old value stated beside a name or key word it does not know is not seen, so a fact can be labelled `correct` because another page has it right. The random check of `correct` labels is there to find this. It did not find how much this was: two independent readers found 574 outdated lines where the labels had 309 statements ([note](../docs/results/2026-12-31-what-is-missed.md)).
- The author of the kit knew what the product detects.
