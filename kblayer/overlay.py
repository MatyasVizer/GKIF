"""The system map as a folder of plain Markdown: one page for each service and owner, linked by calls.

The folder opens as an Obsidian vault (it is nothing but Markdown files with relative links) and reads
well in any other viewer. ``overlay.json`` holds the same for programs: nodes, edges, facts, statuses.

Everything comes from ``facts.Sheet``, so the pages say what ``kblayer facts`` says. The folder must
lie outside every scanned root. Pages of an earlier overlay that are no longer needed are removed;
a folder that holds other files is refused.

Copied text stands in code spans or behind escapes (``code``, ``words``). There a viewer neither
follows a link, nor loads a picture, nor runs a tag, whatever the scanned file says.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

from kblayer import account, facts, readings, store, sysmap, verdicts

FORMAT = "kblayer-overlay-1"
MANIFEST = "overlay.json"
MAX_SETTINGS = 200
NOTICE = ("Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. "
          "The pages say what the files say, not what is true. What is missing was not read or is not stated.")
_KINDS = tuple(name for name, _, _ in facts.KINDS if name not in (
    "calls", "callers", "setting", "owner", "forbidden_callers", "errors"))
_TITLES = {name: title for name, title, _ in facts.KINDS}


# --------------------------------------------------------------------------- copied text in Markdown

def code(text: object, limit: int = 300) -> str:
    """Copied text as a code span that also fits into a table cell."""
    flat = verdicts.one_line(str(text), limit).replace("`", "\u02cb").replace("|", "\\|")
    return f"`{flat}`" if flat else ""


def words(text: object, limit: int = 200) -> str:
    """Copied text as plain words: every character that Markdown could read as markup is escaped."""
    return re.sub(r"([\\`*_{}\[\]()<>#+!|~=$%^@:/-])", r"\\\1", verdicts.one_line(str(text), limit))


def _row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    """A table without the columns that are empty in every row."""
    kept = [i for i in range(len(head)) if any(row[i] for row in rows)]
    pick = lambda row: _row([row[i] for i in kept])             # noqa: E731
    return [pick(head), _row(["---"] * len(kept)), *map(pick, rows), ""]


class _Names:
    """File names for nodes: readable, safe on every system, and different also without regard to case."""

    def __init__(self) -> None:
        self._taken: dict[str, str] = {}

    def file(self, folder: str, name: str) -> str:
        base = re.sub(r"[^a-z0-9._-]+", "-", sysmap.canonical(name).lower()).strip("-.")[:60]
        if not base or re.fullmatch(r"(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", base) or base != sysmap.canonical(name).lower():
            base = f"{base or 'name'}-{store.digest(name)[:6]}"
        path = f"{folder}/{base}.md"
        if self._taken.setdefault(path, name) != name:
            path = f"{folder}/{base}-{store.digest(name)[:6]}.md"
            self._taken[path] = name
        return path


# --------------------------------------------------------------------------- what is shown

class _Overlay:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.sheet = facts.Sheet(conn)
        known = self.sheet.known
        names = _Names()
        self.services = sorted(set(known.group.values()), key=lambda service: self.sheet.name(service).lower())
        self.file = {service: names.file("services", self.sheet.name(service)) for service in self.services}
        self.owners: dict[str, dict] = {}           # by the comparable form of the owner's name
        self.owned: dict[int, list[tuple[str, dict]]] = {}
        for service in self.services:
            entries = []
            for group in self.sheet.groups(service, "owner")[0]:
                entry = self.sheet.entry("owner", group, service)
                owner = self.owners.setdefault(group.norm, {"name": entry["value"], "services": []})
                owner["services"].append((service, entry))
                entries.append((group.norm, entry))
            self.owned[service] = entries
        for owner in self.owners.values():
            owner["file"] = names.file("teams", owner["name"])
        self.facts: list[dict] = []
        self.edges: list[dict] = []
        self.statuses: list[dict] = []

    def _link(self, service: int, start: str = "") -> str:
        return f"[{words(self.sheet.name(service))}]({start}{self.file[service]})"

    def _ground(self, entry: dict) -> str:
        """What a value rests on, with everything that weakens it."""
        parts = [words(entry["rests_on"], 300)]
        if entry.get("used_at"):
            parts.append(f"named in {code(entry['used_at'])}")
        if entry.get("unsure"):
            parts.append(f"**unsure:** {words(entry['unsure'])}")
        if entry.get("same_in_other_places"):
            parts.append(f"the same in {entry['same_in_other_places']} more places")
        return "; ".join(parts)

    def _keep(self, service: int, kind: str, entry: dict) -> None:
        self.facts.append({"service": self._id(service), "kind": kind, **entry})

    def _id(self, service: int) -> str:
        return f"service:{sysmap.canonical(self.sheet.name(service))}"

    # ---- pages

    def service_page(self, service: int) -> str:
        sheet, name = self.sheet, self.sheet.name(service)
        pages = {kind: [entry for entry in entries if "_to_check" not in entry]
                 for kind, entries in sheet.pages(service).items()}
        lines = ["---", "type: service", f"service: {json.dumps(verdicts.one_line(name, 200))}",
                 f"pages_that_differ: {sum(map(len, pages.values()))}", "---", "", f"# {words(name)}", "", f"> {NOTICE}", "",
                 words_of_layer(sheet.reading_state(service)), ""]

        rows, remarks, missing = [], [], []
        for kind in ("owner", *_KINDS):
            groups, _ = sheet.groups(service, kind)
            if not groups:
                if kind != "forbidden":
                    missing.append(_TITLES[kind])
                continue
            for group in groups:
                entry = sheet.entry(kind, group, service)
                self._keep(service, kind, entry)
                value = code(entry["value"])
                if kind == "owner":
                    value = f"[{words(entry['value'])}](../{self.owners[group.norm]['file']})"
                rows.append([_TITLES[kind], value, words(entry.get("environment", "")), code(entry.get("label", "")),
                             code(entry["at"]), code(entry.get("text", "")), self._ground(entry)])
            remark = sheet.remark(kind, groups, service)
            if remark and kind != "endpoints":
                remarks.append(f"- **{_TITLES[kind]}:** {words_of_layer(remark)}")
        lines += ["## What the source files say", ""]
        lines += _table(["Fact", "Value", "Environment", "Key", "File and line", "That line", "Rests on"], rows) if rows else ["Nothing was found.", ""]
        if remarks:
            lines += ["### Where files disagree", "", *remarks, ""]
        if missing:
            lines += [f"Not found: {', '.join(missing)}. That means not read or not stated, never \"none\".", ""]

        lines += self._differing(service, pages)
        lines += self._calls(service)
        lines += self._settings(service)
        lines += ["[Index](../index.md)", ""]
        return "\n".join(lines)

    def _differing(self, service: int, pages: dict[str, list[dict]]) -> list[str]:
        rows = []
        for kind, entries in pages.items():
            for entry in entries:
                if "_to_check" in entry:        # a probable difference is not listed as one
                    continue
                shown = {key: value for key, value in entry.items() if key[0] != "_"}
                self.statuses.append({"page": entry["at"], "service": self._id(service), "kind": kind,
                                      "status": "DIFFERS_FROM_SOURCE", **{k: v for k, v in shown.items() if k != "at"}})
                rows.append([code(entry["at"]), entry.get("label", "") and words_of_layer(entry["label"]) or _TITLES[kind],
                             code(entry["value"]), words(entry.get("environment", ""))])
        if not rows:
            return ["## Pages that say something else", "", "None is known. A page that was not compared is unverified, not right.", ""]
        return ["## Pages that say something else", "", *_table(["Page and line", "About", "The page says", "Environment"], rows)]

    def _calls(self, service: int) -> list[str]:
        sheet = self.sheet
        lines = []
        for kind, heading in (("calls", "Calls"), ("callers", "Called by")):
            groups, _ = sheet.groups(service, kind)
            lines += [f"## {heading}", ""]
            for group in groups:
                entry = sheet.entry(kind, group, service)
                other = group.facts[0].node_id
                if kind == "calls":
                    self._keep(service, kind, entry)
                    if other:
                        self.edges.append({"from": self._id(service), "to": self._id(other), "relation": "calls",
                                           **{key: entry[key] for key in ("at", "rests_on", "unsure", "used_at") if key in entry}})
                name = self._link(other, "../") if other in self.file else words(entry["value"])
                lines.append(f"- {name}: {code(entry['at'])}, {self._ground(entry)}")
            if not groups:
                lines.append("Nothing was found. That is not \"none\".")
            elif kind == "calls":
                lines += ["", words_of_layer(sheet.remark(kind, groups, service))]
            lines.append("")
        return lines

    def _settings(self, service: int) -> list[str]:
        groups, _ = self.sheet.groups(service, "setting")
        if not groups:
            return []
        rows = []
        for group in groups[:MAX_SETTINGS]:
            entry = self.sheet.entry("setting", group, service)
            self._keep(service, "setting", entry)
            rows.append([code(entry.get("label", "")), code(entry["value"]), words(entry.get("environment", "")), code(entry["at"]),
                         self._ground(entry)])
        more = [f"{len(groups) - MAX_SETTINGS} more are not shown.", ""] if len(groups) > MAX_SETTINGS else []
        return ["## Settings", "", *_table(["Key", "Value", "Environment", "File and line", "Rests on"], rows), *more]

    def owner_page(self, norm: str) -> str:
        owner = self.owners[norm]
        rows = [[self._link(service, "../"), code(entry["value"]), code(entry["at"]), self._ground(entry)]
                for service, entry in owner["services"]]
        return "\n".join(["---", "type: team", f"team: {json.dumps(verdicts.one_line(owner['name'], 200))}", "---", "",
                          f"# {words(owner['name'])}", "", f"> {NOTICE}", "", "## Services that name this owner", "",
                          *_table(["Service", "Written as", "File and line", "Rests on"], rows), "[Index](../index.md)", ""])

    def index_page(self, scan: sqlite3.Row, coverage: dict) -> str:
        rows = []
        differing = Counter(status["service"] for status in self.statuses)
        calls = Counter(edge["from"] for edge in self.edges if edge["relation"] == "calls")
        for service in self.services:
            owners = ", ".join(f"[{words(entry['value'])}]({self.owners[norm]['file']})"
                               for norm, entry in self.owned[service] if not entry.get("unsure"))
            rows.append([self._link(service), owners, str(calls[self._id(service)] or ""), str(differing[self._id(service)] or "")])
        pages = Counter(re.sub(r":\d+$", "", status["page"]) for status in self.statuses)
        lines = ["---", "type: index", "---", "", "# What the source files say", "", f"> {NOTICE}", "",
                 f"Scan {scan['scan_id']} of {scan['finished_at']}. {coverage['captured']} files captured, "
                 f"{coverage['not_captured']} entries left out.", ""]
        if counted := account.totals(self.conn):
            lines += [words_of_layer(f"On the pages: {counted['text']}. List the open ones: kblayer unchecked."), ""]
        said = readings.sentence(self.conn)
        lines += [words_of_layer(said) if said else "No assisted reader has read the files, so only what fixed rules recognise is here.", ""]
        lines += ["## Services", "", *(_table(["Service", "Owner", "Calls", "Statements on pages that differ"], rows) if rows else ["None is known.", ""])]
        if self.owners:
            lines += ["## Teams", "", *(f"- [{words(owner['name'])}]({owner['file']}): {len(owner['services'])}"
                                        for owner in sorted(self.owners.values(), key=lambda one: one["name"].lower())), ""]
        if pages:
            lines += ["## Pages with outdated statements", "",
                      *_table(["Page", "Statements"], [[code(path), str(count)] for path, count in pages.most_common()])]
        return "\n".join(lines)


def words_of_layer(text: str) -> str:
    """A sentence of this package. The names in it went through ``verdicts.show_name``."""
    return re.sub(r"([\\`*_\[\]<>|#$])", r"\\\1", verdicts.neutral(text))


# --------------------------------------------------------------------------- writing

def _earlier_files(out: Path) -> list[str]:
    """The files of an earlier overlay in ``out``; refuses a folder that holds anything else."""
    if not out.exists():
        return []
    present = [path for path in out.iterdir() if path.name != ".obsidian"]      # the viewer's own folder
    if not present:
        return []
    try:
        manifest = json.loads((out / MANIFEST).read_text(encoding="utf-8"))
        files = manifest["files"] if manifest["format"] == FORMAT else None
    except (OSError, ValueError, KeyError, TypeError):
        files = None
    if not isinstance(files, list) or not all(isinstance(name, str) for name in files):
        raise ValueError(f"{out} is not empty and holds no earlier overlay; choose another folder")
    return [name for name in files if re.fullmatch(r"(?:(?:services|teams)/)?[a-z0-9._-]+\.md", name) and ".." not in name]


def write(conn: sqlite3.Connection, out_dir: Path | str) -> dict:
    """Write the overlay of the latest scan into ``out_dir`` and return what was written."""
    out = Path(out_dir).resolve()
    roots = [row["path"] for row in conn.execute("SELECT path FROM root")]
    # The folders inside may exist already as links to somewhere else.
    for folder in (out, (out / "services").resolve(), (out / "teams").resolve()):
        store.assert_outside_roots(folder, roots)
    scan_id = store.latest_scan_id(conn)
    if scan_id is None or not facts.has_map(conn):
        raise ValueError("nothing has been scanned yet; run 'mount' or 'scan' first")
    earlier = _earlier_files(out)
    scan = conn.execute("SELECT * FROM scan WHERE scan_id = ?", (scan_id,)).fetchone()
    captured, total = conn.execute("SELECT COALESCE(SUM(state = 'captured'), 0), COUNT(*) FROM item WHERE scan_id = ?",
                                   (scan_id,)).fetchone()
    coverage = {"captured": captured, "not_captured": total - captured}

    made = _Overlay(conn)
    files = {made.file[service]: made.service_page(service) for service in made.services}
    files |= {owner["file"]: made.owner_page(norm) for norm, owner in made.owners.items()}
    files["index.md"] = made.index_page(scan, coverage)
    made.edges += [{"from": made._id(service), "to": f"team:{norm}", "relation": "owned_by",
                    **{key: entry[key] for key in ("at", "rests_on", "unsure") if key in entry}}
                   for norm, owner in made.owners.items() for service, entry in owner["services"]]
    nodes = [{"id": made._id(service), "type": "service", "name": made.sheet.name(service), "file": made.file[service]}
             for service in made.services]
    nodes += [{"id": f"team:{norm}", "type": "team", "name": owner["name"], "file": owner["file"]}
              for norm, owner in sorted(made.owners.items())]
    manifest = verdicts.neutral_payload({
        "format": FORMAT, "notice": NOTICE, "scan_id": scan_id, "scanned_at": scan["finished_at"], "coverage": coverage,
        "assisted_reading": readings.summary(conn), "nodes": nodes, "edges": made.edges, "facts": made.facts,
        "statuses": made.statuses, "files": sorted(files)})

    for name in sorted(set(earlier) - set(files)):
        (out / name).unlink(missing_ok=True)
    for name, text in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8", "backslashreplace"))
    (out / MANIFEST).write_bytes((json.dumps(manifest, ensure_ascii=False, indent=1) + "\n").encode("utf-8", "backslashreplace"))
    return {"out": store.posix(out), "open": store.posix(out / "index.md"), "services": len(made.services), "teams": len(made.owners),
            "facts": len(made.facts), "calls": sum(edge["relation"] == "calls" for edge in made.edges),
            "statements_on_pages_that_differ": len(made.statuses), "removed": len(set(earlier) - set(files))}
