"""Paired comparison of two arms on the fact questions of one results.json (experiments/score.py).

Rule of deviation 13: on affected questions, wrong = confident_wrong or wrong; exact two-sided McNemar on the
discordant pairs; on unaffected questions, correct counts.
"""
import json, sys
from math import comb
res = json.load(open(sys.argv[1], encoding="utf-8"))
first, second = sys.argv[2], sys.argv[3]          # e.g. G-haiku W-haiku : "first minus second"
groups = json.load(open(sys.argv[4], encoding="utf-8"))["questions"]   # the labels file
def outcomes(arm):
    return {f["id"]: f["outcome"] for f in res["arms"][arm]["facts"]}
def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p)
a, b = outcomes(first), outcomes(second)
out = {}
for group in ("affected", "unaffected", "undecided"):
    ids = [q for q in groups[group] if q in a and q in b]
    wrong = lambda o: o in ("confident_wrong", "wrong")
    fa = sum(wrong(a[q]) for q in ids); fb = sum(wrong(b[q]) for q in ids)
    only_first = sum(wrong(a[q]) and not wrong(b[q]) for q in ids)
    only_second = sum(wrong(b[q]) and not wrong(a[q]) for q in ids)
    out[group] = {
        "questions": len(ids),
        f"wrong_{first}": fa, f"wrong_{second}": fb,
        "wrong_only_first": only_first, "wrong_only_second": only_second,
        "mcnemar_exact_p": round(mcnemar(only_first, only_second), 5),
        f"correct_{first}": sum(a[q] == "correct" for q in ids),
        f"correct_{second}": sum(b[q] == "correct" for q in ids),
        f"confident_wrong_{first}": sum(a[q] == "confident_wrong" for q in ids),
        f"confident_wrong_{second}": sum(b[q] == "confident_wrong" for q in ids),
        f"abstained_{first}": sum(a[q] == "abstained" for q in ids),
        f"abstained_{second}": sum(b[q] == "abstained" for q in ids),
        f"review_{first}": sum(a[q] == "review" for q in ids),
        f"review_{second}": sum(b[q] == "review" for q in ids),
    }
print(json.dumps(out, indent=1))
