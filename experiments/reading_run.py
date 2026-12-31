"""Stage an estate for the assisted reader, and measure it after the readers have written.

    py -3.12 -m experiments.reading_run stage  --estate experiments/estate_e --dest D:/work/read/e
    (readers write <dest>/reading/out/<group>-NN.jsonl, following <dest>/reading/INSTRUCTIONS.md)
    py -3.12 -m experiments.reading_run finish --dest D:/work/read/e --reader "<who read>" \
        --labels experiments/estate_e/labels_r0.json

``stage`` copies the wiki beside the state, scans the repositories and the wiki, optionally imports
readings made earlier (``--import-from``), exports the worklist and splits its packets into batches
(``reading/batches.json``), sources and pages apart. ``finish`` imports every file the readers
wrote, scans again so that the readings count, and runs ``detector_eval``. A reader is given the
folder ``reading`` and the packets of one batch: a source reader no pages, a page reader no
sources, and neither the labels.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def run(*args: str, check: bool = True) -> str:
    done = subprocess.run([sys.executable, *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    if check and done.returncode != 0:
        raise SystemExit(f"{' '.join(args)}\n{done.stdout}\n{done.stderr}")
    return done.stdout


def _batches(reading: Path, entries: list[dict], batch_chars: int, batch_files: int) -> list[list[str]]:
    batches, current, size = [], [], 0
    for entry in entries:
        chars = (reading / entry["packet"]).stat().st_size
        if current and (size + chars > batch_chars or len(current) >= batch_files):
            batches.append(current)
            current, size = [], 0
        current.append(entry["packet"])
        size += chars
    return batches + ([current] if current else [])


def stage(estate: Path | None, roots: list[str], dest: Path, batch_chars: int, batch_files: int,
          import_from: list[Path], reader: str) -> dict:
    if (dest / "reading" / "batches.json").exists():
        raise SystemExit(f"{dest} is already staged")
    dest.mkdir(parents=True, exist_ok=True)
    if estate is not None:
        shutil.copytree(estate / "wiki", dest / "wiki")
        roots = sorted(p.resolve().as_posix() for p in (estate / "repos").iterdir() if p.is_dir())
        roots.append((dest / "wiki").resolve().as_posix())
    (dest / "roots.json").write_text(json.dumps(roots, indent=1), encoding="utf-8")
    state = str(dest / "state")
    scan = json.loads(run("-m", "kblayer", "scan", *roots, "--state", state))
    earlier = sorted(path for folder in import_from for path in folder.glob("*.jsonl"))
    if earlier:
        run("-m", "kblayer", "read-import", "--state", state, "--reader", reader, *map(str, earlier))
    reading = dest / "reading"
    run("-m", "kblayer", "read-list", "--state", state, "--out", str(reading))
    worklist = json.loads((reading / "worklist.json").read_text(encoding="utf-8"))
    plan = []
    for group, key in (("sources", "files"), ("pages", "pages")):
        for packets in _batches(reading, worklist.get(key, []), batch_chars, batch_files):
            number = len(plan) + 1
            plan.append({"batch": number, "group": group, "packets": packets,
                         "out": f"out/{group}-{number:02d}.jsonl"})
    (reading / "out").mkdir(exist_ok=True)
    (reading / "batches.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")
    return {"dest": dest.as_posix(), "scan_ok": scan.get("ok"), "imported_earlier": len(earlier),
            "sources_to_read": len(worklist.get("files", [])), "pages_to_read": len(worklist.get("pages", [])),
            "left_out": len(worklist.get("left_out", [])) + len(worklist.get("pages_left_out", [])),
            "batches": [f"{entry['batch']}:{entry['group']}:{len(entry['packets'])}" for entry in plan]}


def finish(dest: Path, reader: str, labels: Path | None) -> dict:
    written = sorted((dest / "reading" / "out").glob("*.jsonl"))
    state = str(dest / "state")
    if written:
        run("-m", "kblayer", "read-import", "--state", state, "--reader", reader, *map(str, written))
    roots = json.loads((dest / "roots.json").read_text(encoding="utf-8"))
    scan = json.loads(run("-m", "kblayer", "scan", *roots, "--state", state))
    result = {"imported_files": len(written), "scan_ok": scan.get("ok"), "message": scan.get("message"),
              "stage_ms": {name: stage.get("ms") for name, stage in scan.get("stages", {}).items()}}
    if labels is not None:
        measured = run("-m", "experiments.detector_eval", "--state", state,
                       "--labels", str(labels), "--bad", "outdated")
        (dest / "detector.json").write_text(measured, encoding="utf-8")
        found = json.loads(measured)
        result["detector"] = {key: found[key] for key in (
            "recall", "shown_findings", "true_alarms", "false_alarms", "unlabelled") if key in found}
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    staging = commands.add_parser("stage")
    staging.add_argument("--estate", type=Path, help="an estate of this kit (repos/ and wiki/)")
    staging.add_argument("--roots", nargs="*", default=[], help="instead of --estate: folders to scan")
    staging.add_argument("--dest", type=Path, required=True)
    staging.add_argument("--batch-chars", type=int, default=60_000)
    staging.add_argument("--batch-files", type=int, default=14)
    staging.add_argument("--import-from", type=Path, nargs="*", default=[],
                         help="folders with readings written earlier for the same files")
    staging.add_argument("--reader", default="", help="who wrote the earlier readings")
    finishing = commands.add_parser("finish")
    finishing.add_argument("--dest", type=Path, required=True)
    finishing.add_argument("--reader", required=True)
    finishing.add_argument("--labels", type=Path)
    args = parser.parse_args(argv)
    if args.command == "stage":
        if (args.estate is None) == (not args.roots):
            parser.error("give --estate or --roots")
        if args.import_from and not args.reader:
            parser.error("--import-from needs --reader")
        result = stage(args.estate, [Path(root).resolve().as_posix() for root in args.roots], args.dest,
                       args.batch_chars, args.batch_files, args.import_from, args.reader)
    else:
        result = finish(args.dest, args.reader, args.labels)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
