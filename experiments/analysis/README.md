# Scripts used for the agentic arms of track D

Written by the lead during the benchmark of 2026-12-23 and copied here unchanged. Some hold paths of the machine they ran on. `arm_cost.py` was changed on 2026-12-31: it loaded a helper from a temporary folder that no longer exists, and now takes its folders as arguments; the counting is the same.

| Script | What it does |
|---|---|
| `stage_s.py` | Stages arm S (wiki and repositories, no layer; the kit's arm "V") in the layout `experiments/agentic.py` uses for W and G |
| `collect_b.py` | Moves a wave's `bNN/answers.json` out of the agents' folder into a runs folder, so that a later wave cannot see them |
| `paired.py` | The pre-registered comparison of deviation 13: wrong answers on affected questions, exact two-sided McNemar test, correct answers on unaffected questions. Takes the groups from a labels or groups file |
| `wf_usage.py`, `arm_cost.py` | Tool calls, tokens and seconds per worker, read from the session's workflow transcripts |
| `headtohead_cost.py` | Tool calls, tokens and seconds of each side of `experiments/headtohead.py`, and paths an agent opened outside its folder |
| `trajectories.py` | The hop path of each worker (files opened, searches, whole-folder reads, calls to the layer), read from workflow transcripts. Known gaps: twelve questions share one session, a search is recorded without the files it returned, and reads of saved command output are missed |
| `check_blind.py` | Reads worker transcripts and reports any context the harness attached before the task: memory index, git status, a message from the owner, or words given with `--forbid`. Run it before scoring. Every worker of 2026-12-23 fails it, because agents started from the project session always receive the memory index and the git status, and the owner's message too when started in the same turn. Blind runs need workers started from a clean session in a neutral folder |
| `path_spread.py` | How far the paths of repeated runs differ: files read by every run, overlap of file sets, edit distance of the sequences. Description only; it says nothing about whether an answer was right |

Order of a run: stage each arm, run the three task batches, move their answers out, run the five fact batches, move them out, then `experiments/score.py` and `paired.py`. Arm G needs the layer's hooks installed in the session that starts the workers, and no other worker running meanwhile.
