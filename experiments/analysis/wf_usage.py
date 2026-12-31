"""Per-agent cost of a workflow run, from its transcripts: tool calls, tokens, seconds."""
import json, sys, glob, os
from datetime import datetime
def usage(folder):
    labels = {}
    for line in open(os.path.join(folder, "journal.jsonl"), encoding="utf-8"):
        d = json.loads(line)
        if d.get("type") == "started":
            labels[d["agentId"]] = d.get("label", "")
    out = {}
    for agent, label in labels.items():
        path = os.path.join(folder, f"agent-{agent}.jsonl")
        if not os.path.exists(path):
            continue
        tools = 0; first = last = None; per = {}
        for line in open(path, encoding="utf-8"):
            try: d = json.loads(line)
            except Exception: continue
            ts = d.get("timestamp")
            if ts:
                t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                first = first or t; last = t
            msg = d.get("message") or {}
            if d.get("type") == "assistant":
                mid = msg.get("id")
                for part in msg.get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "tool_use":
                        tools += 1
                if mid:
                    u = msg.get("usage") or {}
                    o = u.get("output_tokens", 0)
                    i = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                    old = per.get(mid, (0, 0))
                    per[mid] = (max(old[0], i), max(old[1], o))
        in_tok = sum(v[0] for v in per.values()); out_tok = sum(v[1] for v in per.values())
        out[label] = {"tool_calls": tools, "input_tokens": in_tok, "output_tokens": out_tok,
                      "seconds": round((last - first).total_seconds()) if first and last else None}
    return out
if __name__ == "__main__":
    print(json.dumps(usage(sys.argv[1]), indent=1))
