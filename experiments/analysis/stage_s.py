"""Stage arm S (wiki and repositories, no layer): the kit's arm V, laid out like experiments/agentic.py does."""
import subprocess, sys
from pathlib import Path
REPO = Path("D:/Development/GKIF")
HERE = REPO / "experiments"
def run(*args):
    done = subprocess.run([sys.executable, *args], capture_output=True, text=True, encoding="utf-8", cwd=REPO)
    if done.returncode != 0:
        raise SystemExit(f"{' '.join(args)} failed:\n{done.stderr}")
    return done.stdout
dest = Path(sys.argv[1]); estate = sys.argv[2]; round_ = sys.argv[3]
if dest.exists() and any(dest.iterdir()):
    raise SystemExit("not empty")
run(str(HERE / "workspace.py"), "arm", "--arm", "V", "--round", round_, "--estate", estate, str(dest))
dest_text = dest.resolve().as_posix()
for batch in range(1, 9):
    text = run(str(HERE / "run_brief.py"), "--arm", "V", "--round", round_, "--batch", str(batch),
               "--workspace", dest_text, "--estate", estate)
    folder = dest / f"b{batch:02d}"; folder.mkdir()
    old = f"{dest_text}/answers.json"; new = f"{dest_text}/b{batch:02d}/answers.json"
    assert text.count(old) == 1, text.count(old)
    (folder / "BRIEF.md").write_text(text.replace(old, new), encoding="utf-8")
print("staged", dest_text, sorted(p.name for p in dest.iterdir()))
