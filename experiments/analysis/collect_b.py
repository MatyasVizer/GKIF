"""Move answers of a wave out of the agents' folder: DEST/bNN/answers.json -> RUNS/<name>/bNN.json."""
import shutil, sys
from pathlib import Path
dest, runs, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
batches = [int(x) for x in sys.argv[4:]]
target = runs / name; target.mkdir(parents=True, exist_ok=True)
for b in batches:
    src = dest / f"b{b:02d}" / "answers.json"
    if not src.exists():
        print("MISSING", src); continue
    out = target / f"b{b:02d}.json"
    if out.exists():
        raise SystemExit(f"{out} exists")
    shutil.move(str(src), str(out)); print("moved", out)
# anything else an agent left behind in the batch folders
for b in batches:
    extra = [p.name for p in (dest / f"b{b:02d}").iterdir() if p.name != "BRIEF.md"]
    if extra: print("left in", f"b{b:02d}", extra)
