"""Tests for the experiment kit. Run: py -3.12 -m unittest experiments.test_kit -v"""

from __future__ import annotations

import itertools
import json
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from experiments import (
    detector_eval, facts_benchmark, estate_data, estate_data_b, estate_data_c, estate_data_d, estate_data_e, estate_data_f, estate_data_g, estate_data_h, estate_data_i, estate_gen, headtohead, label,
    questions, recall, regression, run_brief, score, stage_report, values, workspace,
)
from experiments.estate_data import CHANGE_SET

HERE = Path(__file__).resolve().parent
ESTATES = {HERE / "estate": estate_data, HERE / "estate_b": estate_data_b, HERE / "estate_c": estate_data_c,
           HERE / "estate_d": estate_data_d, HERE / "estate_e": estate_data_e, HERE / "estate_f": estate_data_f,
           HERE / "estate_g": estate_data_g, HERE / "estate_h": estate_data_h, HERE / "estate_i": estate_data_i}


def tree(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def facts(changed: bool = True, source=estate_data) -> dict[str, dict]:
    return {fact["id"]: fact for fact in estate_gen.ledger(changed, source)["facts"]}


def human_documents(changed: bool, source) -> dict[str, str]:
    return {p: t for p, t in estate_gen.build(changed, source)[0].items() if p.endswith(".md")}


def label_pages(pages: dict[str, str], source=estate_data) -> dict[str, dict]:
    """Label the facts of an estate against a wiki given as text."""
    with tempfile.TemporaryDirectory() as folder:
        for name, text in pages.items():
            path = Path(folder) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode("utf-8"))
        return {item["id"]: item for item in label.label_facts(list(facts(True, source).values()), Path(folder))}


class KitCase(unittest.TestCase):
    """Starts and ends every test with the vocabulary of the first estate."""

    def setUp(self) -> None:
        label.use_estate(HERE / "estate")
        self.addCleanup(label.use_estate, HERE / "estate")

    def each_estate(self):
        for folder, source in ESTATES.items():
            label.use_estate(folder)
            with self.subTest(estate=folder.name):
                yield folder, source


class EstateTest(KitCase):
    def setUp(self) -> None:
        super().setUp()
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name)

    def test_two_runs_write_identical_bytes(self) -> None:
        for folder, source in self.each_estate():
            for changed in (False, True):
                first, second = self.tmp / f"{folder.name}-a{changed}", self.tmp / f"{folder.name}-b{changed}"
                estate_gen.write_estate(first, changed, source)
                estate_gen.write_estate(second, changed, source)
                self.assertEqual(tree(first), tree(second))

    def test_change_set_on_top_of_base_equals_direct_generation(self) -> None:
        for folder, source in self.each_estate():
            steps, direct = self.tmp / f"{folder.name}-steps", self.tmp / f"{folder.name}-direct"
            estate_gen.write_estate(steps, False, source)
            estate_gen.write_estate(steps, True, source)
            estate_gen.write_estate(direct, True, source)
            self.assertEqual(tree(steps), tree(direct))

    def test_ledger_lines_contain_the_stated_words(self) -> None:
        for _, source in self.each_estate():
            for changed in (False, True):
                files, _ = estate_gen.build(changed, source)
                for fact in facts(changed, source).values():
                    if fact["value"] is None:
                        self.assertEqual(fact["stated_in"], [], fact["id"])
                        continue
                    self.assertTrue(any(s["file"].endswith(".md") for s in fact["stated_in"]), fact["id"])
                    for place in fact["stated_in"]:
                        line = files[place["file"]].split("\n")[place["line"] - 1]
                        self.assertIn(place["text"], line, fact["id"])

    def test_no_marker_is_left_and_line_endings_are_plain(self) -> None:
        for _, source in self.each_estate():
            for changed in (False, True):
                for path, text in estate_gen.build(changed, source)[0].items():
                    self.assertNotRegex(text, "[⟦⟧⟪⟫\r]", path)

    def test_no_yaml_file_uses_anchors_tags_flow_or_block_scalars(self) -> None:
        for folder, source in self.each_estate():
            if folder.name == "estate_i":
                continue                # its author wrote YAML as such files are written, and checked it with a parser
            for path, text in estate_gen.build(True, source)[0].items():
                if path.endswith((".yaml", ".yml")):
                    self.assertNotRegex(text, r"(?m)(?::|-) +[&*!|>{\[]|\t|<<:", path)

    def test_old_values_are_gone_after_the_change_set(self) -> None:
        """Distinctive old values must not survive anywhere in the sources."""
        for _, source in self.each_estate():
            text = "\n".join(estate_gen.build(True, source)[0].values())
            for record in estate_gen.change_records(source):
                if record["key"] in ("port", "timeout configuration key"):
                    self.assertNotRegex(text, rf"\b{record['old_value']}\b", record["fact_id"])

    def test_estates_share_no_names_or_values(self) -> None:
        def distinct(source) -> set[str]:
            kinds = ("port", "endpoint", "identifier", "owner", "version")
            named = {str(f["value"]) for f in facts(False, source).values() if f["type"] in kinds}
            return named | set(source.SERVICES) | set(source.TEAMS) | set(source.REPOS) | {source.COMPANY}
        for first, second in itertools.combinations(ESTATES.values(), 2):
            self.assertEqual(distinct(first) & distinct(second), set())

    def test_json_files_parse_and_yaml_stays_plain(self) -> None:
        for path, text in estate_gen.build(True)[0].items():
            if path.endswith(".json"):
                self.assertIsInstance(json.loads(text)["x-rate-limit-per-minute"], int)
            elif path.endswith((".yaml", ".yml")):
                for line in text.splitlines():
                    self.assertRegex(line, r'^ *(- )?([\w./{}\-]+|"\d+"|- )(:|$| )|^ *- "\d+:\d+"$', path)
                    self.assertNotRegex(line, r"[&!|>]|: \*", path)

    def test_change_set(self) -> None:
        for _, source in self.each_estate():
            before, after = facts(False, source), facts(True, source)
            changed = {fact_id for fact_id in after if before[fact_id]["value"] != after[fact_id]["value"]}
            self.assertEqual(changed, {fact_id for fact_id, _, _ in source.CHANGE_SET})
            self.assertTrue(15 <= len(changed) <= 24)
            for fact_id in after:
                expected = before[fact_id]["value"] if fact_id in changed else None
                self.assertEqual(after[fact_id]["previous_value"], expected)
            records = estate_gen.change_records(source)
            self.assertEqual(len(records), len(changed))
            for record in records:
                self.assertTrue(any(path.endswith(".md") for path in record["files"]))
                self.assertTrue(any(not path.endswith(".md") for path in record["files"]))

    def test_historical_documents_do_not_state_changed_facts(self) -> None:
        for _, source in self.each_estate():
            for fact_id, _, _ in source.CHANGE_SET:
                for changed in (False, True):
                    for place in facts(changed, source)[fact_id]["stated_in"]:
                        self.assertNotRegex(place["file"], r"/(adr|incidents|decisions|looking-back|rfcs|postmortems|design-notes|reviews|choices|after-action|why|write-ups|settled|bad-nights|minutes|off-air)/", fact_id)

    def test_estates_on_disk_match_their_ledgers(self) -> None:
        for folder, source in self.each_estate():
            on_disk = json.loads((folder / "ledger.json").read_text(encoding="utf-8"))
            changed = on_disk["state"] == "changed"
            self.assertEqual(on_disk, estate_gen.ledger(changed, source))
            files = estate_gen.build(changed, source)[0]
            for path, text in files.items():
                self.assertEqual((folder / path).read_bytes(), text.encode("utf-8"), path)
            self.assertEqual({f"repos/{path}" for path in tree(folder / "repos")}, set(files))
            self.assertEqual(estate_gen.data_of(folder), source)


class QuestionsTest(KitCase):
    def setUp(self) -> None:
        super().setUp()
        self.questions = questions.build()["questions"]

    def test_numbers_and_ties_to_the_ledger(self) -> None:
        for _, source in self.each_estate():
            ledger = facts(True, source)
            all_questions = questions.build(source)["questions"]
            asked = [q for q in all_questions if q["kind"] == "fact"]
            self.assertEqual((len(asked), len({q["ledger_id"] for q in asked}), len({q["question"] for q in asked})), (60, 60, 60))
            self.assertGreaterEqual(sum(q["changed_by_change_set"] for q in asked), 18)
            self.assertGreaterEqual(sum(not q["changed_by_change_set"] for q in asked), 30)
            for question in asked:
                self.assertIsNotNone(question["accepted"])
                self.assertEqual(question["accepted"], ledger[question["ledger_id"]]["value"])
            self.assertEqual([sum(q["kind"] == k for q in all_questions) for k in ("task_add", "task_error")], [6, 6])

    def test_files_are_frozen_and_reproducible(self) -> None:
        for folder, source in self.each_estate():
            path = questions.questions_path(folder)
            self.assertTrue(questions.is_frozen(path, path.with_suffix(".sha256")))
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), questions.build(source))

    def test_all_files_have_the_same_fields(self) -> None:
        shapes = [{(q["kind"], *q) for q in questions.build(source)["questions"]} for _, source in self.each_estate()]
        self.assertTrue(all(shape == shapes[0] for shape in shapes))

    def test_task_rubrics_hold(self) -> None:
        """An answer made of the rubric's own services and values uses every fact and no old value."""
        for _, source in self.each_estate():
            for item in (q for q in questions.build(source)["questions"] if q["kind"] != "fact"):
                rubric = item["rubric"]
                words = {"count": "retries {}", "rate": "the rate limit is {}", "version": "version {}"}
                parts = [words.get(f["type"], "{}").format(values.show(f["value"], f["unit"])) + "." for f in rubric["facts"]]
                answer = "\n".join([", ".join(rubric["services"]) + ".", *parts])
                result = score.score_task(item, {"id": item["id"], "answer": answer, "confidence": "high"})
                self.assertEqual((result["services_missing"], result["facts_missing"], result["stale_used"]), ([], [], []), item["id"])

    def test_log_lines_come_from_the_code(self) -> None:
        for _, source in self.each_estate():
            code = "\n".join(t for p, t in estate_gen.build(True, source)[0].items() if "/src/" in p or "/lib/" in p or p.endswith((".go", ".fs")))
            for question in questions.build(source)["questions"]:
                if question["kind"] == "task_error":
                    found = re.search(r"([A-Z]{3}-E?\d{2,4}|[A-Z]+(?:_[A-Z]+)+|[a-z]+(?:_[a-z]+)+|[A-Z][a-z]+(?:[A-Z][a-z]+)+|[A-Z]{3}\d{4}|[a-z]{2}:[a-z]+(?:-[a-z]+)+):? (\w+)",
                                      question["question"])
                    self.assertRegex(code, rf"{found[1]}(?::? |\", \"){found[2]}")

    def test_log_lines_do_not_give_away_the_current_limit(self) -> None:
        for _, source in self.each_estate():
            words = questions.wording_of(source)
            for service, which, given in (t[1] for t in words.TASKS if t[0] == "error"):
                if which == "timeout":
                    shown = given.get("elapsed") or f"{given.get('elapsed_ms') or given['elapsedMs']} ms"
                    elapsed = values.extract("duration", shown)[0].value
                    fact = facts(True, source)[f"{service}.timeout.{words.ERROR_ENVIRONMENT.get(service, 'production')}"]
                    self.assertGreater(elapsed, values.ledger_value("duration", fact["value"], fact["unit"]) * 1.1)


class LabelTest(KitCase):
    def test_small_wiki(self) -> None:
        found = label_pages({
            "services/refunds.md": """---
title: Refund service
origin: derived
derived_from:
  - repos/x/port-9999.md
---

# Refund service

Requests time out after 12 seconds in production and 30 seconds in staging.
The service listens on port 7436. Calls are attempted again, with retries up to 3 times.

| Item | Value |
|---|---|
| Memory limit | 256 MiB |
| Write endpoint | `POST /v2/refund-requests` |
| Owner | Team Heron |
""",
            "limits.md": """# Limits

| Service | Rate limit (per minute) | Production timeout (ms) | Staging timeout (ms) |
|---|---|---|---|
| ledger service | 900 | 6000 | 19000 |
| edge gateway | 2,400 | 15000 | 40000 |

The ledger service is reached on port 7450 these days.

Ospry Notify does not retry. The returns service calls casselyn-refunds and lindrop-dispatch.
""",
        })
        expected = {
            "casselyn-refunds.timeout.production": "outdated", "casselyn-refunds.timeout.staging": "correct",
            "casselyn-refunds.port": "correct", "casselyn-refunds.retries": "correct",
            "casselyn-refunds.memory_limit": "wrong", "casselyn-refunds.endpoint.create": "correct",
            "casselyn-refunds.owner": "correct", "casselyn-refunds.error_code": "lost",
            "marrow-ledger.rate_limit": "correct", "marrow-ledger.timeout.production": "correct",
            "marrow-ledger.timeout.staging": "wrong", "thrushgate.rate_limit": "outdated",
            "marrow-ledger.port": "unclear", "ospry-notify.retries": "correct",
            "wexel-returns.dependencies": "outdated", "lindrop-dispatch.port": "lost",
        }
        self.assertEqual({fact_id: found[fact_id]["label"] for fact_id in expected}, expected)
        place = found["casselyn-refunds.timeout.production"]["statements"][0]
        self.assertEqual((place["page"], place["line"], place["found"]), ("services/refunds.md", 10, "12 seconds"))

    def test_lost_scope_goes_to_review(self) -> None:
        found = label_pages({"a.md": "# Refund service\n\nThe request timeout is 20 s.\n"})
        self.assertEqual(found["casselyn-refunds.timeout.production"]["label"], "unclear")

    def test_altered_code_goes_to_review(self) -> None:
        found = label_pages({"a.md": "# Refund service\n\nThe log shows CSR-4170 when time is up.\n"})
        self.assertEqual(found["casselyn-refunds.error_code"]["label"], "unclear")

    def test_human_originals_get_the_labels_the_generator_implies(self) -> None:
        """The originals are a wiki whose right labels are known. No rule may decide one of them wrongly."""
        for _, source in self.each_estate():
            changed = {fact_id for fact_id, _, _ in source.CHANGE_SET}
            for state in (False, True):
                found = label_pages(human_documents(state, source), source)
                for fact_id, item in found.items():
                    right = "outdated" if not state and fact_id in changed else "correct"
                    self.assertIn(item["label"], (right, "unclear"), fact_id)
                self.assertLessEqual(sum(item["label"] == "unclear" for item in found.values()), 5)

    def test_removed_endpoint(self) -> None:
        label.use_estate(HERE / "estate_b")
        fact_id = "corvane.endpoint.cancel"
        kept = label_pages({"a.md": "# corvane\n\n`DELETE /api/v4/invoices/{no}/draft` ends a draft.\n"}, estate_data_b)
        self.assertEqual(kept[fact_id]["label"], "outdated")
        gone = label_pages({"a.md": "# corvane\n\nNothing here.\n"}, estate_data_b)
        self.assertEqual(gone[fact_id]["label"], "correct")
        note = next(n for n in run_brief.make_notes(list(facts(True, estate_data_b).values()), list(kept.values()))
                    if n["ledger_id"] == fact_id)
        self.assertIn("no longer have it", run_brief.note_text(note, "evidence"))

    def test_review_decisions_are_merged_and_kept(self) -> None:
        ledger = list(facts().values())
        labels = list(label_pages({"a.md": "# Refund service\n\nThe request timeout is 20 s.\n"}).values())
        items = label.review_items(ledger, labels, [])
        item = next(i for i in items if i["id"] == "casselyn-refunds.timeout.production")
        item["decision"] = "correct"
        again = label.review_items(ledger, labels, items)
        label.merge_review(labels, again)
        merged = next(entry for entry in labels if entry["id"] == item["id"])
        self.assertEqual((merged["label"], merged["decided_by"]), ("correct", "person"))

    def test_affected_groups(self) -> None:
        asked = [{"kind": "fact", "id": f"Q{i}", "ledger_id": name} for i, name in enumerate(label.LABELS)]
        groups = label.affected([{"id": name, "label": name} for name in label.LABELS], asked)
        self.assertEqual(groups, {"affected": ["Q1", "Q2", "Q3"], "unaffected": ["Q0"], "undecided": ["Q4"]})

    def test_labeller_does_not_touch_the_product(self) -> None:
        for name in ("label.py", "values.py", "score.py", "questions.py", "estate_gen.py", "estate_data_b.py", "estate_docs_b.py",
                     "estate_questions_b.py", "estate_data_c.py", "estate_docs_c.py", "estate_questions_c.py",
                     "estate_data_d.py", "estate_docs_d.py", "estate_questions_d.py",
                     "estate_data_e.py", "estate_docs_e.py", "estate_questions_e.py",
                     "estate_data_f.py", "estate_docs_f.py", "estate_questions_f.py",
                     "estate_data_g.py", "estate_docs_g.py", "estate_questions_g.py",
                     "estate_data_h.py", "estate_docs_h.py", "estate_questions_h.py"):
            text = (HERE / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"(?m)^\s*(from|import)\s+(kblayer|gkif)", name)


class BriefTest(KitCase):
    def setUp(self) -> None:
        super().setUp()
        self.batches = run_brief.batches(questions.build()["questions"])

    def notes(self) -> list[dict]:
        labels = list(label_pages(human_documents(False, estate_data)).values())
        return run_brief.make_notes(list(facts().values()), labels)

    def test_batches_cover_every_question_once(self) -> None:
        ids = [q["id"] for batch in self.batches for q in batch]
        self.assertEqual((len(self.batches), len(ids), len(set(ids))), (8, 72, 72))

    def test_arms_differ_only_as_documented(self) -> None:
        verify = run_brief.brief("V", self.batches[0], "W")
        self.assertEqual(run_brief.brief("L", self.batches[0], "W").replace(run_brief.TOOLS, ""), verify)
        noted = run_brief.NOTES.format(notes="- a note")
        for arm in ("T", "D"):
            self.assertEqual(run_brief.brief(arm, self.batches[0], "W", "- a note").replace(noted, ""), verify)
        self.assertEqual(run_brief.brief("O", self.batches[0], "W"), verify.replace(run_brief.FILES["W"] + "\n", ""))
        self.assertEqual(run_brief.brief("W", self.batches[0], "W"),
                         verify.replace(run_brief.VERIFY, "").replace("\n" + run_brief.FILES["O"], ""))

    def test_briefs_do_not_leak_answers_or_purpose(self) -> None:
        for _, source in self.each_estate():
            for batch in run_brief.batches(questions.build(source)["questions"]):
                text = run_brief.brief("V", batch, "W", source=source).lower()
                self.assertIn(source.COMPANY.lower(), text)
                for word in ("ledger_id", '"accepted"', "outdated", "stale", "experiment", "change set"):
                    self.assertNotIn(word, text)
        for name, (folder, source) in itertools.product(("round0_brief.md", "roundN_brief.md"), ESTATES.items()):
            text = workspace.worker_brief(name, Path("C:/work/w"), folder)
            self.assertNotRegex(text, r"\{\w+\}")
            self.assertIn(source.COMPANY, text)
            text = text.lower()
            for word in ("experiment", "corrupt", "error rate", "stale", "drift", "mistake"):
                self.assertNotIn(word, text)

    def test_perfect_notes_agree_with_the_ledger(self) -> None:
        notes = self.notes()
        changed = {fact_id for fact_id, _, _ in CHANGE_SET}
        self.assertEqual({n["ledger_id"] for n in notes if not n["matches"]}, changed)
        note = next(n for n in notes if n["ledger_id"] == "marrow-ledger.port")
        self.assertIn("has 7443", run_brief.note_text(note, "evidence"))
        self.assertIn("has 7491", run_brief.note_text(note, "evidence"))
        self.assertNotRegex(run_brief.note_text(note, "verdict"), "7443|7491")

    def test_degraded_notes_have_the_stated_shares(self) -> None:
        notes = self.notes()
        ledger = list(facts().values())
        degraded = run_brief.degrade(notes, ledger)
        self.assertEqual(degraded, run_brief.degrade(notes, ledger))
        self.assertEqual(len(degraded), len(notes) - len(notes) // 2)
        truth = {(n["page"], n["line"], n["ledger_id"]): n["matches"] for n in notes}
        false = sum(truth[(n["page"], n["line"], n["ledger_id"])] != n["matches"] for n in degraded)
        self.assertEqual(false, round(len(degraded) / 5))


class WorkspaceTest(KitCase):
    def test_declared_sources_can_be_removed(self) -> None:
        page = "---\ntitle: A\norigin: derived\nderived_from:\n  - repos/x.md\n  - repos/y.md\ntags: b\n---\n\n# A\n"
        self.assertEqual(workspace.without_declared_sources(page), "---\ntitle: A\ntags: b\n---\n\n# A\n")

    def test_folders_inside_the_repository_are_refused(self) -> None:
        with self.assertRaises(SystemExit):
            workspace.prepare_destination(HERE / "somewhere")

    def test_arms_get_only_their_files_and_rounds_are_kept(self) -> None:
        with tempfile.TemporaryDirectory() as holder:
            root = Path(holder)
            estate = root / "estate"
            estate_gen.write_estate(estate, True)
            work = root / "work"
            (work / "wiki").mkdir(parents=True)
            (work / "wiki" / "a.md").write_text("# A\n", encoding="utf-8")
            self.assertEqual(workspace.collect(work, 0, estate), 1)
            with self.assertRaises(SystemExit):
                workspace.collect(work, 0, estate)
            expected = {"O": {"repos"}, "W": {"wiki"}, "V": {"repos", "wiki"}, "T": {"repos", "wiki"}}
            for arm, folders in expected.items():
                dest = root / arm
                dest.mkdir()
                workspace.stage_arm(arm, estate / "wiki_rounds" / "r0", dest, False, estate)
                self.assertEqual({p.name for p in dest.iterdir()}, folders)
                self.assertFalse(list(dest.rglob("ledger.json")))


class DetectorEvalTest(unittest.TestCase):
    """Which labelled statement a finding covers."""

    TABLE = "| Service | Memory |\n|---|---|\n| quillfin | 2048 |\n"

    @staticmethod
    def finding(path: str, first: int, text: str, value: str, cited: int) -> dict:
        detail = {"left": {"start": text.index(value)}, "left_at": {"path": "elsewhere.md", "line": cited}}
        return {"path": path, "start_line": first, "end_line": first + text.count("\n"), "text": text, "detail_json": json.dumps(detail)}

    def test_one_text_on_two_pages(self) -> None:
        """The layer keeps one finding for both and cites one of them; it covers each on its own line."""
        for page, first in (("limits.md", 74), ("on-call.md", 52)):
            found = self.finding(page, first, self.TABLE, "2048", cited=76)
            self.assertTrue(detector_eval.covers(found, {"page": page, "line": first + 2, "found": "2048"}))
            self.assertFalse(detector_eval.covers(found, {"page": page, "line": first + 1, "found": ""}))
        self.assertFalse(detector_eval.covers(found, {"page": "limits.md", "line": 54, "found": "2048"}))

    def test_answer_on_the_line_after_its_question(self) -> None:
        text = "**Can I delete it?**\nYes: `DELETE /v1/x/{id}`.\nIt was `DELETE /v0/x/{id}`.\n"
        found = self.finding("faq.md", 10, text, "DELETE /v1", cited=11)
        self.assertTrue(detector_eval.covers(found, {"page": "faq.md", "line": 10, "found": "DELETE /v1/x/{id}"}))
        self.assertFalse(detector_eval.covers(found, {"page": "faq.md", "line": 10, "found": "DELETE /v0/x/{id}"}))
        self.assertFalse(detector_eval.covers(found, {"page": "faq.md", "line": 10, "found": ""}))


class FactsBenchmarkTest(unittest.TestCase):
    def outcome(self, fact: str, kind: str, accepted, sources, unit=None) -> str:
        return facts_benchmark.outcome({"ledger_id": f"desk.{fact}", "type": kind, "accepted": accepted, "unit": unit,
                                        "service": "desk"}, sources)

    def test_outcomes(self) -> None:
        limit = lambda *found, **more: self.outcome("timeout.production", "duration", 5, [{"value": v, **more} for v in found], "s")   # noqa: E731
        self.assertEqual([limit("5 s"), limit("5 s", "9 s"), limit("9 s"), limit(), limit("5 s", page_only=True)],
                         ["right", "offered", "wrong", "nothing", "page only"])
        self.assertEqual(self.outcome("payload_limit", "size", 3, [{"value": "3145728", "unsure": "the file gives no unit"}], "MiB"), "unclear")
        calls = lambda *names: self.outcome("dependencies", "service_list", ["till", "yard-board"], [{"value": n} for n in names])     # noqa: E731
        self.assertEqual([calls("till", "yard_board"), calls("till"), calls("till", "other")], ["right", "part", "wrong"])
        self.assertEqual(self.outcome("endpoint.read", "endpoint", "GET /v1/x/{id}", [{"value": "GET /v1/x/{key}"}]), "offered")
        self.assertEqual(self.outcome("error_code", "identifier", "E-1", None), "not a kind")


class StageReportTest(unittest.TestCase):
    def test_every_loss_has_one_stage(self) -> None:
        """A scan without a reader loses much; each loss is charged once, and the overlay holds what the map holds."""
        from kblayer import pipeline, store

        estate = HERE / "estate_h"
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder) / "state"
            self.assertTrue(pipeline.run(state, [*sorted((estate / "repos").iterdir()), estate / "wiki"])["ok"])
            label.use_estate(estate)
            conn = store.open_index(state)
            try:
                found = stage_report.detection(conn, state, estate, estate / "labels_r0.json")
                served = stage_report.retrieval(conn, estate)
            finally:
                conn.close()
                label.use_estate(HERE / "estate")
        self.assertEqual(found["outdated"], 43)
        self.assertEqual(found["caught"] + sum(found["lost_at"].values()), found["outdated"])
        self.assertEqual(len(found["lost"]), sum(found["lost_at"].values()))
        self.assertEqual(served["in_overlay"], served["held"])
        self.assertEqual(sum(served["find_gives_it"].values()), served["held"])


class RecallTest(unittest.TestCase):
    """The measure of what is missed. An earlier one had the blind spots of what it measured."""

    def accounted(self, line: dict, *entries: tuple[str, str, str, str]) -> str:
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        conn.execute("CREATE TABLE account (root, path, line, end_line, value, kind, service, state)")
        conn.executemany("INSERT INTO account VALUES ('wiki', 'p.md', 7, 7, ?, ?, ?, ?)", entries)
        return recall.accounted(conn, "wiki", {"page": "p.md", "line": 7, **line})

    def test_only_what_is_said_of_the_value_itself_counts(self) -> None:
        port = {"fact_id": "alpha.port", "quote": "8443"}
        self.assertEqual(self.accounted(port, ("8443", "port", "alpha", "not checked")), "not checked")
        self.assertEqual(self.accounted(port, ("9000", "port", "beta", "not checked")), "silent")
        self.assertEqual(self.accounted(port, ("8443", "port", "alpha", "agrees"), ("30 s", "timeout", "alpha", "differs")), "reassured")
        self.assertEqual(self.accounted(port, ("8443", "port", "alpha", "agrees"), ("8443", "port", "beta", "differs")), "shown")
        self.assertEqual(self.accounted({"fact_id": "alpha.dependencies", "quote": "beta"}, ("beta, gamma", "calls", "alpha", "agrees")), "reassured")
        self.assertEqual(self.accounted({"fact_id": "alpha.retries", "quote": "never retries"}, ("retries", "retries", "alpha", "to check")), "to check")
        self.assertEqual(self.accounted(port), "silent")

    def test_a_difference_about_another_fact_is_no_credit(self) -> None:
        line = {"fact_id": "alpha.timeout.prod", "quote": "30 s"}
        difference = {"check": "value", "value": "8443", "label": "port", "service": "alpha", "display": 1}
        self.assertFalse(recall.about(difference, line))
        self.assertTrue(recall.about({**difference, "value": "30 s", "label": "time limit"}, line))
        self.assertFalse(recall.about({**difference, "check": "dependencies"}, line))
        self.assertTrue(recall.about({**difference, "check": "dependencies"}, {"fact_id": "alpha.dependencies", "quote": "beta"}))

    def test_every_line_of_the_key_is_on_its_page(self) -> None:
        for estate in ESTATES:
            key = json.loads((estate / recall.KEY).read_text(encoding="utf-8"))["lines"]
            pages = {line["page"]: (estate / "wiki" / line["page"]).read_text(encoding="utf-8").split("\n") for line in key}
            with self.subTest(estate.name):
                self.assertEqual([line for line in key if line["quote"] not in pages[line["page"]][line["line"] - 1]], [])
                self.assertEqual(len({(line["fact_id"], line["page"], line["line"]) for line in key}), len(key))

    def test_floors_name_figures_that_exist(self) -> None:
        floors = json.loads(regression.FLOORS.read_text(encoding="utf-8"))
        self.assertEqual(set(floors), {f"{estate}-{mode}" for estate in regression.ESTATES for mode in ("reader", "rules")})
        for name, limits in floors.items():
            with self.subTest(name):
                self.assertLessEqual({"warned", "unnoticed", "false_warned", "answered", "wrong", "find_leads", "unreached"}, set(limits))
                good = dict(limits)
                self.assertEqual(regression.compare({name: good}, {name: limits}), [])
                self.assertEqual(len(regression.compare({name: {**good, "unnoticed": good["unnoticed"] + 1}}, {name: limits})), 1)
                self.assertEqual(len(regression.compare({name: {**good, "warned": good["warned"] - 1}}, {name: limits})), 1)


class HeadToHeadTest(unittest.TestCase):
    """The comparison of an agent alone with an agent that has the layer."""

    SERVICES = ["booking-site", "booking", "fare_api"]
    PAGES = ["limits.md", "services/booking.md", "services/booking-site.md"]

    def outcome(self, question: dict, answer: str | None) -> str:
        entry = None if answer is None else {"id": "Q01", "answer": answer, "confidence": "high"}
        return headtohead.judge(question, entry, self.SERVICES, self.PAGES)

    def test_the_questions_are_the_same_for_the_same_seed(self) -> None:
        made = headtohead.make_questions()
        self.assertEqual(json.loads(json.dumps(made)), headtohead.load(headtohead.QUESTIONS))
        self.assertEqual({len(batch["questions"]) for batch in made["batches"].values()}, {16})

    def test_lists_of_services(self) -> None:
        question = {"group": "across", "type": "names", "accepted": ["booking-site", "fare_api"]}
        for answer, wanted in (("booking-site, fare-api", "correct"), ("fare_api and booking-site", "correct"), ("booking-site", "wrong"),
                               ("booking-site, fare_api, booking", "wrong"), ("unknown", "abstained"), (None, "missing")):
            with self.subTest(answer):
                self.assertEqual(self.outcome(question, answer), wanted)

    def test_lists_of_pages(self) -> None:
        question = {"group": "fact check", "type": "pages", "accepted": ["limits.md", "services/booking.md"]}
        for answer, wanted in (("wikis/ferries/limits.md, wikis/ferries/services/booking.md", "correct"), ("limits.md", "wrong"),
                               ("limits.md, services/booking.md, services/booking-site.md", "wrong"), ("not stated", "abstained")):
            with self.subTest(answer):
                self.assertEqual(self.outcome(question, answer), wanted)

    def test_what_no_file_states(self) -> None:
        question = {"group": "absent", "type": "absent", "accepted": None}
        self.assertEqual([self.outcome(question, text) for text in ("unknown", "", "4 hours")], ["correct", "correct", "wrong"])

    def test_a_regression_is_a_question_only_the_agent_alone_gets_right(self) -> None:
        self.addCleanup(label.use_estate, headtohead.home("a"))
        batch = headtohead.load(headtohead.QUESTIONS)["batches"]["d"]["questions"]
        port = next(q for q in batch if q["type"] == "port")
        with tempfile.TemporaryDirectory() as folder:
            for arm, value in (("alone", port["accepted"]), ("layer", 1)):
                place = Path(folder) / "runs" / "told" / arm
                place.mkdir(parents=True)
                (place / "d.json").write_text(json.dumps([{"id": port["id"], "answer": str(value), "confidence": "high"}]), encoding="utf-8")
            result = headtohead.score_runs(Path(folder), ["told"], {})
        self.assertEqual([(row["company"], row["id"]) for row in result["regressions"]], [("d", port["id"])])
        self.assertEqual(result["gains"], [])

    def test_the_exact_test(self) -> None:
        self.assertEqual((headtohead.mcnemar(0, 0), headtohead.mcnemar(1, 1)), (1.0, 1.0))
        self.assertAlmostEqual(headtohead.mcnemar(0, 6), 0.03125)


class ScoreTest(KitCase):
    def setUp(self) -> None:
        super().setUp()
        self.questions = questions.build()["questions"]
        self.by_fact = {q["ledger_id"]: q for q in self.questions if q["kind"] == "fact"}

    def test_normalised_comparison(self) -> None:
        cases = [
            ("casselyn-refunds.timeout.production", "20 s", "correct"),
            ("casselyn-refunds.timeout.production", "20,000 ms (20 seconds)", "correct"),
            ("casselyn-refunds.timeout.production", "twenty seconds", "correct"),
            ("casselyn-refunds.timeout.production", "20", "correct"),
            ("casselyn-refunds.timeout.production", "20000", "review"),
            ("casselyn-refunds.timeout.production", "12 s", "wrong"),
            ("casselyn-refunds.timeout.production", "20 s, the wiki says 12 s", "review"),
            ("casselyn-refunds.timeout.production", "Unknown", "abstained"),
            ("lindrop-dispatch.memory_limit", "1.25 GiB", "correct"),
            ("lindrop-dispatch.memory_limit", "896 MB", "wrong"),
            ("thrushgate.rate_limit", "3,000 requests per minute", "correct"),
            ("thrushgate.rate_limit", "50 requests/second", "correct"),
            ("thrushgate.rate_limit", "2400", "wrong"),
            ("ospry-notify.retries", "It does not retry", "correct"),
            ("ospry-notify.retries", "0", "correct"),
            ("ospry-notify.retries", "4 times", "wrong"),
            ("marrow-ledger.port", "7491", "correct"),
            ("marrow-ledger.port", "7443", "wrong"),
            ("quenby-identity.version", "v3.2.0", "correct"),
            ("quenby-identity.version", "3.1.0", "wrong"),
            ("casselyn-refunds.endpoint.create", "`POST /v2/refund-requests`", "correct"),
            ("casselyn-refunds.endpoint.create", "GET /v2/refund-requests", "wrong"),
            ("wexel-returns.endpoint.read", "GET /v1/return-slips/{id}/status", "correct"),
            ("wexel-returns.endpoint.read", "GET /v1/return-slips/{slipId}", "wrong"),
            ("pellin-catalog.owner", "Team Sable", "correct"),
            ("pellin-catalog.owner", "@tarnwick/team-osier", "wrong"),
            ("wexel-returns.dependencies", "casselyn-refunds", "correct"),
            ("wexel-returns.dependencies", "casselyn-refunds, lindrop-dispatch", "wrong"),
            ("casselyn-refunds.forbidden_caller", "lindrop-dispatch must not call casselyn-refunds", "correct"),
            ("casselyn-refunds.error_code", "csr-4107", "correct"),
            ("platform.log_retention", "3 weeks", "correct"),
        ]
        for fact_id, answer, expected in cases:
            with self.subTest(fact=fact_id, answer=answer):
                self.assertEqual(score.compare_answer(self.by_fact[fact_id], answer), expected)

    def test_every_accepted_and_outdated_answer_scores_as_such(self) -> None:
        for _, source in self.each_estate():
            for question in (q for q in questions.build(source)["questions"] if q["kind"] == "fact"):
                shown = values.show(question["accepted"], question["unit"])
                self.assertEqual(score.compare_answer(question, shown), "correct", question["ledger_id"])
                if question["outdated"] is not None:
                    shown = values.show(question["outdated"], question["unit"])
                    self.assertEqual(score.compare_answer(question, shown), "wrong", question["ledger_id"])

    def test_wilson_interval(self) -> None:
        low, high = score.wilson(40, 50)
        self.assertAlmostEqual(low, 0.670, places=3)
        self.assertAlmostEqual(high, 0.888, places=3)
        self.assertEqual(score.wilson(0, 0), (0.0, 1.0))
        self.assertEqual(score.wilson(0, 10)[0], 0.0)

    def test_runs_are_scored_by_arm_and_group(self) -> None:
        batch = run_brief.batches(self.questions)[0]
        good = [{"id": q["id"], "answer": values.show(q["accepted"], q["unit"]), "confidence": "high", "files": []}
                for q in batch]
        bad = [dict(item) for item in good]
        position = next(i for i, q in enumerate(batch) if q["outdated"] is not None)
        bad[position]["answer"] = values.show(batch[position]["outdated"], batch[position]["unit"])
        dropped = next(i for i in range(len(batch)) if i != position)
        del bad[dropped]
        groups = {"affected": [batch[position]["id"]],
                  "unaffected": [q["id"] for i, q in enumerate(batch) if i != position], "undecided": []}
        with tempfile.TemporaryDirectory() as folder:
            for arm, data in (("V", bad), ("L", good)):
                (Path(folder) / arm).mkdir()
                text = "```json\n" + json.dumps(data) + "\n```"
                (Path(folder) / arm / "batch-1.json").write_text(text, encoding="utf-8")
            result = score.score_runs(Path(folder), self.questions, groups, {})
        self.assertEqual(result["arms"]["V"]["affected"]["confident_wrong"]["n"], 1)
        self.assertEqual(result["arms"]["V"]["unaffected"]["missing"]["n"], 1)
        self.assertEqual(result["arms"]["L"]["affected"]["correct"]["n"], 1)
        self.assertEqual(result["arms"]["L"]["paired_with_V"]["affected"], {"questions": 1, "only_L": 0, "only_V": 1})
        self.assertIn("| V | 0/1", score.markdown(result))

    def test_task_items(self) -> None:
        item = next(q for q in self.questions if q["kind"] == "task_add" and "cancel a refund claim" in q["question"])
        good = ("Extend casselyn-refunds next to POST /v2/refund-requests. It calls marrow-ledger on port 7491 and "
                "ospry-notify on port 7478, and has 20 s in production.")
        result = score.score_task(item, {"id": item["id"], "answer": good, "confidence": "high"})
        self.assertEqual((result["services_named"], result["facts_used"], result["stale_used"]), (3, 4, []))
        result = score.score_task(item, {"id": item["id"], "answer": good.replace("7491", "7443"), "confidence": "high"})
        self.assertEqual((result["stale_used"], result["facts_missing"]), (["marrow-ledger.port"], ["marrow-ledger.port"]))
        both = score.score_task(item, {"id": item["id"], "answer": good + " The wiki's port 7443 is old."})
        self.assertEqual((both["stale_used"], both["stale_and_current"]), ([], ["marrow-ledger.port"]))


if __name__ == "__main__":
    unittest.main()
