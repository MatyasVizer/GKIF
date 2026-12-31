"""Sum per-agent cost by arm and model for the estate runs. Labels look like 'tb-g/b06 haiku' or 'W-haiku/b06'.

    py -3.12 -m experiments.analysis.arm_cost <folder of workflow transcripts> <out.json> <run id>...
"""
import collections, json, sys

from experiments.analysis import wf_usage as m

if len(sys.argv) < 4:
    raise SystemExit(__doc__)
BASE, OUT = sys.argv[1].rstrip("/\\") + "/", sys.argv[2]
rows = collections.defaultdict(lambda: {"agents": 0, "tool_calls": 0, "input_tokens": 0, "output_tokens": 0, "seconds": 0})
per = {}
for run in sys.argv[3:]:
    for label, u in m.usage(BASE + run).items():
        if " " in label:                       # 'tb-g/b06 haiku'
            folder, model = label.split(" "); arm = "G"; batch = folder.split("/")[1]
        else:                                   # 'W-haiku/b06'
            head, batch = label.split("/"); arm, model = head.split("-")
        kind = "tasks" if batch in ("b06", "b07", "b08") else "facts"
        key = f"{arm}-{model} {kind}"
        r = rows[key]; r["agents"] += 1
        for k in ("tool_calls", "input_tokens", "output_tokens", "seconds"):
            r[k] += u[k] or 0
        per[f"{arm}-{model}/{batch}"] = u
for key in sorted(rows):
    r = rows[key]; n = r["agents"]
    print(f"{key:18} agents {n}  per batch: tool calls {r['tool_calls']/n:5.1f}  tokens processed {r['input_tokens']/n/1000:7.0f}k  output {r['output_tokens']/n/1000:5.1f}k  seconds {r['seconds']/n:5.0f}")
json.dump({"by_arm": rows, "by_batch": per}, open(OUT, "w", encoding="utf-8"), indent=1)
