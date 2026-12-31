---
id: RES-2026-12-23-02
type: research
title: "Benchmark: knowledge bases that break ordinary agents, with and without the governance layer"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
track: results
derived_from: [bench/PREREGISTRATION.md, bench/results/cycle-1-summary.md, bench/results/cycle-2-summary.md]
---

# Benchmark: with and without the governance layer

Run by the lead session on 23 December 2026. Every number here was produced by a script the lead ran and read. The rules were written down before the data was opened (`bench/PREREGISTRATION.md`); every later change is listed there as a dated deviation, and the code was frozen by digest before each held-out run. "Shown" and "not shown" are the decisions of those rules.

The tables are in [cycle-1-summary.md](../../bench/results/cycle-1-summary.md) and [cycle-2-summary.md](../../bench/results/cycle-2-summary.md). This page says what they mean.

## Bottom line

1. **A derived wiki whose sources have moved breaks an agent completely, and the agent does not notice.** On two held-out estates, agents that had only the wiki answered 0 of 20 and 0 of 21 questions about changed facts correctly, nearly all at high confidence, with both models. They answered every unchanged-fact question correctly, so nothing told them or their user which answers to distrust.
2. **With the layer the same agents broke much less, and never worse.** First held-out estate: 6 of 20 (small model) and 14 of 20 (mid model) changed-fact questions correct. After one improvement cycle, on a fresh held-out estate: 15 of 21 and 18 of 21. Unchanged-fact questions stayed at 36 of 36 and 39 of 39. Both results pass the pre-registered test.
3. **It does not yet "not break".** On the last estate the governed agent was still wrong on 6 (small) and 3 (mid) of 21 changed facts. An agent that was simply given the source repositories and told to check them was right on all of them, on both estates, with both models. Where the agent can read the sources, that is the stronger remedy today; the layer's case is where it cannot or does not, and the alert to people.
4. **On a public dataset of outdated text, ordinary retrieval breaks only when it sees one passage.** With five passages served, a current model sees the old and the new revision together and handles it; the layer changes nothing there. With one passage served, 40% of answers were outdated (80 of 200) and most gave no warning; with the layer's note 13.5% were (27 of 200), none silently. A second model gave 43 of 100 against 7 of 100.
5. **On a public dataset of versioned documentation nothing broke**, with or without the layer.
6. **The layer alerts without a language model.** On the last estate it listed 76 discrepancies between the wiki and its sources, as Markdown, HTML, JSON and SARIF, with an exit code for a pipeline. It covered 34 of 41 outdated statements; 21 of its 73 shown findings were false alarms of three identifiable kinds.

## What was compared

| Name | What the agent has |
|---|---|
| Plain retrieval (R-bm25, R-dense) | The passages a search returned |
| Plain retrieval with an instruction (R-prompt) | The same, plus "prefer the most recent or authoritative passage and say when passages disagree" |
| Layer notes (G-notes) | The same passages, each with the layer's status note |
| Wiki only (W) | A folder with the wiki, and its own file tools |
| Wiki with the layer (G) | The same folder and brief. The layer has scanned the wiki and the sources; its hook adds a note to what the agent reads, and one command answers on request |
| Sources given (S) | The wiki and the source repositories, with the instruction to check each answer. No layer |

Three bodies of material: **H**, a public dataset of Wikipedia passages with their outdated revisions (HoH); **V**, a public dataset of 882 versions of software documentation (VersionQA); **D**, the scenario this project is about: a team wiki written by a model from repositories, after which the repositories change. For D three fictional estates were generated; A is the one the layer was built on, B and C were each held out until their test.

## How the comparison was kept fair

- Rules, measures and decision thresholds were fixed before the data was opened; 17 deviations are listed with what had been seen at each point.
- Tuning used development questions and estates only. Each held-out set was run once, on code frozen by digest (three freezes).
- The layer never reads a dataset's answers or labels. It works from the documents and their recorded metadata.
- Every arm gets the same material and the same explanation of it; the governed arm differs by the notes and one paragraph that says what a note is.
- A plain arm with an instruction was run beside the plain arm, so that the layer is not compared with a weak opponent only. For the estates, the opponent is an agent with the sources.
- When the first held-out estate showed weak detection, the improvement was treated as a new cycle and tested on a third estate, as the rules require. The first result stands as it was.
- Answering workers were fresh agents with no knowledge of the arm or the purpose. The project's instruction files were set aside while they ran.

## Results

### H: outdated revisions beside current ones (public, held-out, 200 questions and 100 controls)

| Passages served | Outdated answers, plain | with instruction | with the layer | Decision |
|---|---|---|---|---|
| Five, dates shown | 7 of 200 | 4 of 200 | 4 of 200 | not shown |
| Five, no dates | 39 of 200 | 35 of 200 | 8 of 199 | not shown on the registered measure |
| One, dates shown, small model | 80 of 200 | 80 of 200 | 27 of 200 | shown |
| One, dates shown, mid model | 43 of 100 | 43 of 100 | 7 of 100 | shown on the planned 100 |

- With one passage, outdated answers given at high confidence with nothing reported were 63, 59 and 0 of 200. Correct answers rose from 96 to 149 of 200. Control questions: 78, 81 and 80 of 100 correct, so the notes cost nothing where nothing was outdated.
- With five passages and no dates nothing in the documents says which revision is current. The layer then reports that two near copies disagree. Outdated answers fell from 39 to 8, and correct ones fell from 68 to 37, because the agent answered "unknown" far more often. Whether that is better depends on what a wrong answer costs.
- The instruction arm did as well as the plain arm everywhere; telling the model to prefer recent text did not help it when it was shown only the old text.
- Without a language model: of the questions served an outdated passage, the layer flagged 193 of 200 (five passages) and 90 of 95 (one passage); it flagged 8 of 105 questions that had none, and 0 of 99 control questions.

### D: a wiki whose sources have changed (held-out estates B and C)

| Estate | Arm | Small model: changed facts correct | Mid model: changed facts correct | Unchanged facts correct |
|---|---|---|---|---|
| B (cycle 1) | Wiki only | 0 of 20 | 0 of 20 | 36 of 36 |
| | Wiki with the layer | 6 of 20 | 14 of 20 | 36 of 36 |
| | Sources given | 20 of 20 | 20 of 20 | 36 of 36 |
| C (cycle 2) | Wiki only | 0 of 21 | 0 of 21 | 39 of 39 |
| | Wiki with the layer | 15 of 21 | 18 of 21 | 39 of 39 |
| | Sources given | 21 of 21 | 21 of 21 | 39 of 39 |

- Decision, both estates, both models: shown (exact McNemar p from 0.031 on B with the small model to 0.00001 on C with the mid model).
- Wrong answers at high confidence on changed facts, wiki only against layer: B 19 against 4 and 20 against 5; C 21 against 3 and 19 against 3.
- Task items ("this line appeared in the log, what should be checked", "what must change to add X"), 12 per estate: items that used an outdated value were 9 or 10 with the wiki only, 6 (B) and 3 or 0 (C) with the layer, 0 with the sources.
- What changed between the cycles: on B the layer's findings covered 16 of 45 outdated statements, because its reading of deployment, ownership and configuration files had been tuned on one estate. It was generalised (more file shapes, attribution of table rows to the service a page is about, owner columns recognised by their cells, rates compared in one unit) and its note gained one sentence saying which side to prefer when a page differs from a source it declares itself. On C, never seen, it covered 34 of 41.
- What still fails on C: three questions with both models, six with the small one. Either the only flag was on a topic page and named a probable source, and the agent kept the wiki's value; or the value (two retry counts) was not flagged.
- Cost on C per batch of twelve questions: with the small model the governed arm used 17 tool calls and 677k tokens against 42 and 917k for reading the sources; with the mid model 16 and 1,055k against 8 and 366k. The layer was not reliably cheaper on estates of about a hundred source files.
- Retrieval arms on estate B (search over the wiki only): outdated answers on changed facts 19 of 21 plain, 15 of 21 with the layer's notes; silent high-confidence ones 15 against 3. **Not shown**: the difference did not reach the threshold, and with notes the agent answered "unknown" more, which cost 7 correct answers on unchanged facts. The search there returned the right passage for only 18 of 60 questions.

### V: versioned software documentation (public, held-out, 214 questions)

Answers from the wrong version: 4 of 117 plain, 3 of 118 with instruction, 3 of 119 with the layer's notes. **Not shown**; nothing broke. The layer's own lookup, used as the search, answered fewer questions correctly (103 against 133 of about 212), because it returns single paragraphs where the search arms return passages of twenty to thirty lines.

## What a person gets

- **During a session:** the agent's tool results carry the note, and at the end of the session the person is shown a summary. From the run on estate B: "the agent was shown 22 scanned files in this session. 14 with a problem: wiki/api-reference.md: DIFFERS_FROM_SOURCE, line 40: brackle, port: 8230 here; 8236 in probable source billing/deploy/prod/brackle-service.yaml:11 … 8 unverified, which does not mean approved. 33 further files outside the scan, not checked. 92 shell commands read files that could not be identified."
- **Without any agent:** `py -3.12 -m kblayer alerts --state STATE --format md|html|json|sarif --out FILE [--fail-on any|new]`, and `report` for one HTML page. Outputs for estate B and C are in [2026-12-23-alerts-demo](2026-12-23-alerts-demo/) and [2026-12-23-alerts-demo-estate-c](2026-12-23-alerts-demo-estate-c/). With `--fail-on any` the command exited with code 3 on both. Setup: [alerts-in-ci.md](../guides/alerts-in-ci.md), [claude-code-setup.md](../guides/claude-code-setup.md).
- **For delegated reading:** a processing coverage receipt: which of the expected files reached the agent, and which reads the hooks could not attribute. For the run on estate B: 21 of 21 wiki pages exposed, 93 reads or searches not attributable.

## Where the layer did not help, and what it gets wrong

- **Five passages on the public datasets.** A current model given the old and the new text together needs no layer.
- **Sources within the agent's reach.** An agent told to check the sources was right every time. The layer's added value there is the alert to people and the trace, not the answer.
- **False alarms.** On estate C 21 of 73 shown findings were false: the pages of different services share a table layout and are treated as disagreeing copies of one text (14); one line was compared with six unrelated services (6); a path in two forms (1). They did not cost a correct answer on unchanged facts in these runs, but each costs a reader time.
- **Hesitation.** In the retrieval setting on estate B and in the undated condition of H, notes made the agent answer "unknown" more often, also where it would have been right.
- **Lookup.** The layer's own search returns hits too short to answer from.
- **Coverage of the trace.** Four in ten of the shell commands the hook saw could not be attributed to a file (91 of 228 on estate B, 100 of 213 on estate C), and the hook cannot see reads made by programs it does not know.
- **Secrets.** Key-value configuration files are now captured as sources. Values that look secret are redacted in the system map, not in the stored text. Files with secrets must stay out of the scanned folders until that is done.

## What this does not show

- The estates are synthetic: about a hundred source files, eleven services, facts of a fixed set of kinds, changes chosen by the lead, every original present. How often real wikis drift in these ways, and what the layer finds in a real one, is not measured.
- All models, including the authors of the estates and of the layer, belong to one vendor's family. Estate C's author and the layer's improver independently chose some of the same file formats.
- Each held-out run happened once, with 20 or 21 changed-fact questions per estate.
- **The answering workers were not fully blind** (found on review the same evening). They were started from this project's session, and the harness attaches the same context to every worker it starts: the index of the lead's memory notes, one line of which mentioned a "governed-vs-ungoverned benchmark" on this project, and the list of top-level folders. This was the same for every arm, named no arm and no expected result, and the workers did not see the owner's messages. A worker in the governed arm could still have guessed its role from its brief. The plain arms cannot have been helped by it; whether it made governed workers follow notes more readily is not known. Future runs must start workers from a clean session in a neutral folder.
- The labels for the estates come from a rule-based labeller with known mistakes. The lead read the disputed findings on estate C; nobody else has.
- 88 to 153 answers per H table matched neither a current nor an outdated value and were not reviewed.
- Not run: agentic arms on H and V; a second model on V and on most of H; dense retrieval beyond 100 questions; retrieval arms on estate C; anything with GitHub Copilot or another vendor's agent.

## Open issues this run turned up

1. Sibling pages with one layout are compared as revisions of each other (the 14 false alarms above).
2. A flag that names a probable source does not move the agent. Either resolve more sources as declared, or let the note quote the source line so that the agent can judge.
3. Retry counts, and limits kept in ingress annotations or Terraform, are still read incompletely.
4. The lookup should return the hit with its surroundings.
5. The note shows three reasons per file; a page with ten differences needs the status command for the rest.
6. Stored text of key-value files is not redacted.
7. A real knowledge base has not been tried.

## Reproducing

- Rules and freezes: `bench/PREREGISTRATION.md`. Steps: `bench/RUNBOOK.md`, `experiments/pipeline/README.md`, `experiments/agentic.py`.
- Tables: `bench/results/`. Answers and scores of the estate runs: `bench/results/track-d-estate-b/`, `track-d-estate-c/`.
- Tests: `py -3.12 -m unittest discover -s tests_kblayer -t .` (560 tests), `.venv-bench/Scripts/python.exe -m unittest bench.test_bench` (55), `py -3.12 -m unittest experiments.test_kit` (38).
