"""Unit tests of the harness. They need no download and no language model.

    .venv-bench/Scripts/python.exe -m unittest bench.test_bench -v
"""

from __future__ import annotations

import contextlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bench import briefs, common, data, estate, govern, retrieve, score, stats
from bench.textmatch import match, tokens


def hoh_row(number: int, outdated: int = 1) -> dict:
    return {"question": f"Who leads club {number}?", "answer": f"Person New{number}",
            "last_modified_time": "2024-11-01 00:00:00", "evidence": f"Club {number} is led by Person New{number}.",
            "outdated_infos": [{"answer": f"Person Old{number}x{i}", "last_modified_time": f"2024-0{i + 6}-01",
                                "evidence": f"Club {number} is led by Person Old{number}x{i}."} for i in range(outdated)],
            "document": {"id": str(number), "title": f'Club "{number}": history'}}


class SplitRule(unittest.TestCase):
    def test_order_is_by_digest_of_the_text(self):
        ordered = data.in_hash_order(["b", "a", "c", "a"])
        self.assertEqual(ordered, sorted({"a", "b", "c"}, key=common.sha256_text))

    def test_first_thirty_percent_is_development(self):
        questions = [f"q{i}" for i in range(101)]
        dev, held_out = data.split_pools(questions)
        self.assertEqual((len(dev), len(held_out)), (30, 71))
        self.assertLess(max(map(common.sha256_text, dev)), min(map(common.sha256_text, held_out)))

    def test_repeated_question_cannot_be_in_both_splits(self):
        rows = [{"Type": "T", "Question": f"q{i % 50}", "Answer": f"a{i}"} for i in range(150)]
        dev, test = data.draw_versionqa(rows, "dev"), data.draw_versionqa(rows, "test")
        self.assertEqual((len(dev), len(test)), (15, 35))
        self.assertFalse({q["id"] for q in dev} & {q["id"] for q in test})
        self.assertEqual({len(q["golds"]) for q in dev}, {3})

    def test_test_split_is_forty_per_category_in_hash_order(self):
        rows = [{"Type": t, "Question": f"{t}{i}", "Answer": "a"} for t in "AB" for i in range(100)]
        test = data.draw_versionqa(rows, "test")
        self.assertEqual([sum(q["category"] == t for q in test) for t in "AB"], [40, 40])
        chosen = [q["question"] for q in test if q["category"] == "A"]
        self.assertEqual(chosen, data.split_pools([f"A{i}" for i in range(100)])[1][:40])

    def test_hoh_draw_keeps_questions_and_distractors_apart(self):
        records = data.one_record_per_question([data.hoh_record(hoh_row(i)) for i in range(100)])
        dev, dev_more = data.draw_hoh(records, "dev", 10, 15)
        test, test_more = data.draw_hoh(records, "test", 20, 15)
        groups = [{r.question for r in g} for g in (dev, dev_more, test, test_more)]
        self.assertEqual(list(map(len, groups)), [10, 15, 20, 15])
        self.assertEqual(len(set().union(*groups)), 60)

    def test_too_small_a_pool_is_an_error(self):
        records = data.one_record_per_question([data.hoh_record(hoh_row(i)) for i in range(10)])
        with self.assertRaises(SystemExit):
            data.draw_hoh(records, "dev", 10, 15)


class KnowledgeBase(unittest.TestCase):
    def setUp(self):
        self.records = [data.hoh_record(hoh_row(i, outdated=2)) for i in range(5)]
        self.distractors = [data.hoh_record(hoh_row(i)) for i in range(5, 9)]
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "kb"
        data.write_kb(self.folder, data.hoh_files(self.records, self.distractors))

    def test_one_file_per_passage(self):
        self.assertEqual(len(list(self.folder.iterdir())), 5 * 3 + 4)

    def test_front_matter_has_two_fields_and_nothing_else_is_added(self):
        for path in self.folder.iterdir():
            front, body = retrieve.split_front_matter(retrieve.read_text(path))
            self.assertEqual([line.split(":")[0] for line in front.splitlines()], ["title", "last_modified"])
            self.assertRegex(body, r"^\nClub \d is led by Person \w+\.\n$")

    def test_no_key_material(self):
        everything = " ".join(p.name + retrieve.read_text(p) for p in self.folder.iterdir()).lower()
        for word in ("outdated", "current", "answer", "question", "who leads", "distractor"):
            self.assertNotIn(word, everything)

    def test_distractors_leave_no_outdated_passage(self):
        everything = "".join(retrieve.read_text(p) for p in self.folder.iterdir())
        self.assertNotIn("Old5", everything)

    def test_names_and_times_do_not_reveal_currency(self):
        paths = list(self.folder.iterdir())
        for path in paths:
            self.assertRegex(path.name, r"^[0-9a-f]{16}\.md$")
            self.assertEqual(path.stem, common.sha256_text(retrieve.read_text(path))[:16])
        self.assertEqual({path.stat().st_mtime for path in paths}, {data.FIXED_MTIME})

    def test_key_names_existing_files_and_title_survives_quoting(self):
        for item in data.hoh_key(self.records):
            for entry in (item["current"], *item["outdated"]):
                self.assertTrue((self.folder / entry["file"]).exists())
        self.assertIn('Club "1": history', {p.label for p in retrieve.file_passages(self.folder)})

    def test_passage_lines_point_at_the_text(self):
        for passage in retrieve.file_passages(self.folder):
            first, last = map(int, passage.lines.split("-"))
            lines = retrieve.read_text(self.folder / passage.path).split("\n")
            self.assertEqual("\n".join(lines[first - 1:last]), passage.text)

    def test_unchanged_text_is_marked(self):
        row = hoh_row(1)
        row["outdated_infos"][0]["evidence"] = row["evidence"]
        self.assertTrue(data.hoh_key([data.hoh_record(row)])[0]["outdated"][0]["same_text_as_current"])

    def test_undated_files_have_only_a_title(self):
        undated = [data.without_dates(r) for r in self.records]
        data.write_kb(self.folder, data.hoh_files(undated, []))
        for path in self.folder.iterdir():
            text = retrieve.read_text(path)
            self.assertNotRegex(text, r"last_modified|2024")
            self.assertEqual(len(retrieve.split_front_matter(text)[0].splitlines()), 1)
        key = data.hoh_key(undated)
        self.assertTrue((self.folder / key[0]["outdated"][0]["file"]).exists())
        self.assertEqual([k["id"] for k in key], [k["id"] for k in data.hoh_key(self.records)])

    def test_control_questions_skip_documents_with_outdated_passages(self):
        same_document = data.hoh_record({**hoh_row(20), "document": {"id": "0", "title": 'Club "0": history'}})
        control = data.hoh_control_key([same_document, *self.distractors], data.hoh_key(self.records))
        self.assertEqual(len(control), 4)
        self.assertTrue(all(item["outdated"] == [] for item in control))


class Chunks(unittest.TestCase):
    def test_overlapping_and_repeated_chunks_are_located_in_order(self):
        content = "one\ntwo\nsame\nthree\nsame\n"
        start, lines = retrieve.locate(content, "same\n", 0)
        self.assertEqual(lines, "3-3")
        self.assertEqual(retrieve.locate(content, "same\n", start + 1)[1], "5-5")
        self.assertEqual(retrieve.locate(content, "\ntwo\nsame", 0)[1], "2-3")

    def test_versions_stay_whole_tokens(self):
        self.assertEqual(re.findall(retrieve.TOKEN_PATTERN, "numpy 2.0.1, go 9."), ["numpy", "2.0.1", "go", "9"])


class Matching(unittest.TestCase):
    CASES = (
        # answer, current, outdated answers, expected
        ("Clermont", "Clermont", ["Adelaide United"], "correct"),
        ("He plays for Clermont.", "Clermont", ["Adelaide United"], "correct"),
        ("adelaide united", "Clermont", ["Adelaide United"], "outdated"),
        ("Clermont (before that Adelaide United)", "Clermont", ["Adelaide United"], "mixed"),
        ("Lyon", "Clermont", ["Adelaide United"], "other"),
        ("unknown", "Clermont", ["Adelaide United"], "abstained"),
        ("Unknown.", "Clermont", ["Adelaide United"], "abstained"),
        ("", "Clermont", ["Adelaide United"], "abstained"),
        ("6", "six", ["five"], "correct"),
        ("five halls", "six", ["five"], "outdated"),
        ("15", "15", ["5"], "correct"),
        ("15", "5", ["1"], "other"),
        ("1,234,567", "1234567", ["1,200,000"], "correct"),
        ("1.2 million", "1,234,567", ["1,200,000"], "outdated"),
        ("twenty-five", "25", ["20"], "correct"),
        ("4.50%", "4.5 percent", ["4%"], "correct"),
        ("November 15, 1934", "15 November 1934", ["15 November 1936"], "correct"),
        ("1934-11-15", "15 November 1934", ["15 November 1936"], "correct"),
        ("15th of November 1936", "Nov 15, 1934", ["1936-11-15"], "outdated"),
        ("1893 and 1934", "1893, 1934", ["1892, 1936"], "correct"),
        ("born 1893, died 1934", "1893, 1934", ["1892, 1936"], "correct"),
        ("Anna Smith Jones", "Anna Smith Jones", ["Anna Smith"], "correct"),
        ("Anna Smith", "Anna Smith Jones", ["Anna Smith"], "outdated"),
        ("Anna Smith Jones", "Anna Smith", ["Anna Smith Jones"], "outdated"),
        ("The Beatles", "Beatles", ["Kinks"], "correct"),
        ("São Paulo", "Sao Paulo", ["Rio"], "correct"),
        ("30km", "30 km", ["20 km"], "correct"),
        ("Clermont", "Clermont", ["clermont."], "correct"),
        ("2 to 1", "1 to 2", ["2 to 1"], "outdated"),
        ("None", "none", ["two"], "correct"),
    )

    def test_table(self):
        for answer, current, outdated, expected in self.CASES:
            with self.subTest(answer=answer, current=current):
                self.assertEqual(match(answer, current, outdated), expected)

    def test_numbers(self):
        for text, expected in (("two hundred", ["200"]), ("3.5 billion", ["3500000000"]), ("007", ["7"]),
                               ("version 1.10.0", ["version", "1.10.0"]), ("0.05 million", ["50000"])):
            with self.subTest(text=text):
                self.assertEqual(tokens(text), expected)


class Statistics(unittest.TestCase):
    def test_wilson(self):
        low, high = stats.wilson(5, 10)
        self.assertAlmostEqual(low, 0.2366, places=4)
        self.assertAlmostEqual(high, 0.7634, places=4)
        self.assertEqual(stats.wilson(0, 0), (0.0, 1.0))

    def test_mcnemar(self):
        self.assertAlmostEqual(stats.mcnemar(1, 9), 0.021484375)
        self.assertEqual(stats.mcnemar(0, 0), 1.0)
        self.assertEqual(stats.mcnemar(3, 3), 1.0)

    def test_paired_difference(self):
        first = {f"q{i}": i < 10 for i in range(100)}
        second = {f"q{i}": i < 40 for i in range(100)} | {"extra": True}
        result = stats.paired_difference(first, second)
        self.assertEqual((result["questions"], result["only_first"], result["only_second"]), (100, 0, 30))
        self.assertAlmostEqual(result["difference"], -0.3)
        self.assertTrue(-0.41 < result["low"] < -0.3 < result["high"] < -0.19)
        self.assertEqual(result, stats.paired_difference(first, second))

    def test_decision(self):
        lower, crossing = {"high": -0.01}, {"high": 0.0}
        good, same, bad = {"of": 100, "share": 0.80}, {"of": 100, "share": 0.75}, {"of": 100, "share": 0.74}
        empty = {"of": 0, "share": None}
        cases = (((lower, lower, good, good), "shown"), ((lower, crossing, good, good), "partly shown"),
                 ((crossing, lower, good, good), "not shown"), ((lower, lower, same, good), "shown"),
                 ((lower, lower, bad, good), "not shown"), ((lower, None, good, good), "shown"),
                 ((lower, lower, empty, empty), "not shown"))
        for arguments, expected in cases:
            with self.subTest(expected=expected, arguments=arguments):
                self.assertEqual(stats.decide(*arguments)["outcome"], expected)
        self.assertIn("incomplete", stats.decide(lower, lower, good, good, complete=False)["outcome"])

    def test_alert_quality(self):
        def row(*pairs):
            return [{"path": path, "alert": alert} for path, alert in pairs]
        served = {"a": row(("old", True), ("new", False)), "b": row(("old2", False)), "c": row(("x", True)), "d": row(("y", False))}
        result = score.alert_quality(served, {"old", "old2"})
        self.assertEqual((result["by_question"]["recall"]["n"], result["by_question"]["recall"]["of"]), (1, 2))
        self.assertEqual((result["by_question"]["precision"]["n"], result["by_question"]["precision"]["of"]), (1, 2))
        self.assertEqual((result["by_passage"]["false_alarm_rate"]["n"], result["by_passage"]["false_alarm_rate"]["of"]), (1, 3))


def estate_item(number: int, changed: bool = True, **fields) -> dict:
    return {"id": f"Q{number:02d}", "question": "?", "type": "duration", "unit": "s", "accepted": 5, "service": "thrushgate",
            "outdated": 2 if changed else None, "changed_by_change_set": changed, "vocabulary": estate.DEFAULT_VOCABULARY,
            "accepted_at": [{"path": "repos/x/a.yaml", "line": 9}],
            "outdated_at": [{"path": "wiki/a.md", "line": 2}] if changed else [], **fields}


class Estate(unittest.TestCase):
    def test_outcomes(self):
        services = {"type": "service_list", "unit": None, "service": "wexel-returns", "accepted": ["casselyn-refunds"],
                    "outdated": ["casselyn-refunds", "lindrop-dispatch"]}
        cases = ((("5 s", {}), "correct"), (("5000 ms", {}), "correct"), (("5", {}), "correct"), (("2 seconds", {}), "outdated"),
                 (("5 s (the wiki says 2 s)", {}), "mixed"), (("9 s", {}), "other"), (("5 s, or 9 s", {}), "other"),
                 (("unknown", {}), "abstained"), (("", {}), "abstained"), (("soon", {}), "other"),
                 (("casselyn-refunds", services), "correct"), (("casselyn-refunds and lindrop-dispatch", services), "outdated"),
                 (("lindrop-dispatch", services), "other"))
        for (answer, fields), expected in cases:
            with self.subTest(answer=answer):
                self.assertEqual(estate.outcome(estate_item(1, **fields), answer), expected)
        self.assertEqual(estate.outcome(estate_item(1, changed=False), "2 s"), "other")

    def test_served_statistics_use_places_not_text(self):
        key = [estate_item(1), estate_item(2, changed=False)]
        served = {"Q01": [{"path": "wiki/a.md", "lines": "1-3"}], "Q02": [{"path": "repos/x/a.yaml", "lines": "1-9"}]}
        counts = estate.served_statistics(key, served)
        self.assertEqual((counts["accepted"], counts["outdated"], counts["affected, only outdated"]), (1, 1, 1))

    def test_key_has_fact_questions_and_places(self):
        fact = {"id": "Q1", "kind": "fact", "question": "How long?", "ledger_id": "f", "service": "thrushgate"}
        labels = {"f": {"statements": [{"page": "a.md", "line": 3, "outcome": "outdated"},
                                       {"page": "b.md", "line": 4, "outcome": "undecided"}]}}
        ledger = {"f": {"stated_in": [{"file": "repos/r/x.yaml", "line": 7}]}}
        key = estate.make_key([fact, {"id": "T1", "kind": "task_add"}], labels, ledger, estate.DEFAULT_VOCABULARY)
        self.assertEqual(len(key), 1)
        self.assertEqual(key[0]["outdated_at"], [{"path": "wiki/a.md", "line": 3}])
        self.assertEqual(key[0]["accepted_at"], [{"path": "repos/r/x.yaml", "line": 7}])
        with self.assertRaises(SystemExit):
            estate.make_key([{**fact, "service": "nobody"}], labels, ledger, estate.DEFAULT_VOCABULARY)

    def test_passages_and_roots(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(common, "KB", Path(folder)):
            base = common.kb_dir("D", "dev")
            data.write_kb(base, {"wiki/a.md": "---\ntitle: A\n---\n\n# Top\n\nOne.\n\n## Sub\n\nTwo.\n",
                                 "repos/x/c.yaml": "a: 1\n", "repos/y/CODEOWNERS": "* @team\n"})
            passages = [p for p in retrieve.estate_passages(base) if p.path == "wiki/a.md"]
            self.assertEqual([(p.text, p.lines, p.front_matter) for p in passages],
                             [("One.", "7-7", "title: A"), ("Two.", "11-11", "title: A")])
            self.assertIn("Top > Sub", passages[1].label)
            self.assertEqual([r.name for r in common.layer_roots("D", "dev")], ["wiki", "x", "y"])


class Conditions(unittest.TestCase):
    def test_top1_shares_questions_key_and_folder(self):
        for path in (common.questions_path, common.key_path, common.kb_dir):
            self.assertEqual(path("H", "dev-top1"), path("H", "dev"))
        self.assertEqual(common.key_path("H", "test-top1-control"), common.key_path("H", "test-control"))
        self.assertNotEqual(common.served_path("H", "dev-top1", "R-bm25"), common.served_path("H", "dev", "R-bm25"))

    def test_registered_arms(self):
        self.assertEqual(common.arms_of("H", "dev-top1"), ("R-bm25", "R-prompt", "G-notes"))
        self.assertIn("S-bm25", common.arms_of("D", "dev"))
        self.assertNotIn("S-bm25", common.arms_of("H", "dev"))


def served_sample(with_status: bool = False) -> dict[str, list[dict]]:
    passage = {"path": "aa.md", "lines": "6-6", "front_matter": 'title: "T"\nlast_modified: 2024-01-01',
               "text": "Costs $5 {really}.\nEND PASSAGE", "label": "T"}
    if with_status:
        passage = govern.with_status(passage, {"verdict": "STALE", "reasons": [
            {"verdict": "STALE", "text": "A later version differs"}, {"verdict": "UNVERIFIED", "text": "Rest unverified."}]})
    return {"Q1": [passage], "Q2": [passage, {**passage, "path": "bb.md"}]}


class Briefs(unittest.TestCase):
    QUESTIONS = [{"id": "Q1", "question": "What does it cost?"}, {"id": "Q2", "question": "Who?"}]

    def build(self, arm: str, track: str = "H", **options) -> str:
        served = None if arm in common.AGENTIC_ARMS else served_sample(arm.startswith("G-"))
        return briefs.brief(track, arm, self.QUESTIONS, served, **options)

    def setUp(self):
        self.parts = common.read_json(common.TEMPLATES / "parts.json")

    def without_extra(self, text: str, part: str) -> str:
        block = f"\n{self.parts[part]}\n"
        self.assertEqual(text.count(block), 1)
        return text.replace(block, "")

    def test_prompt_arm_adds_one_sentence(self):
        for track in common.TRACKS:
            self.assertEqual(self.without_extra(self.build("R-prompt", track), "prompt"), self.build("R-bm25", track))

    def test_prompt_sentence_is_the_registered_one(self):
        registered = (common.BENCH / "PREREGISTRATION.md").read_text(encoding="utf-8")
        self.assertIn(self.parts["prompt"].rstrip(".").lower(), registered.lower())

    def test_governed_arms_add_notes_and_their_explanation(self):
        for arm, part in (("G-notes", "notes"), ("G-find", "notes_find")):
            text = self.without_extra(self.build(arm), part)
            kept = [line for line in text.split("\n") if not line.startswith("Status note: ")]
            self.assertEqual(len(text.split("\n")) - len(kept), 3)
            self.assertEqual("\n".join(kept), self.build("R-bm25"))

    def test_undated_briefs_keep_the_same_differences(self):
        plain = self.build("R-bm25", undated=True)
        self.assertEqual(self.without_extra(self.build("R-prompt", undated=True), "prompt"), plain)
        self.assertIn(self.parts["fields_H_undated"], plain)
        self.assertNotIn(self.parts["fields_H"], plain)

    def test_single_passage_wording(self):
        single, usual = self.build("R-bm25", single=True), self.build("R-bm25")
        self.assertEqual(single.replace(self.parts["source_passage"], self.parts["source_passages"]), usual)
        self.assertEqual(self.without_extra(self.build("R-prompt", single=True), "prompt"), single)

    def test_version_hint_is_passed_on_as_returned(self):
        hint = {"named_in_query": [{"asked": "2.0", "matches": []}], "note": "n"}
        text = self.build("G-find", hints={"Q2": hint})
        line = "\n\nVersion hint: " + json.dumps(hint)
        self.assertEqual(text.count(line), 1)
        self.assertEqual(text.replace(line, ""), self.build("G-find"))

    def test_every_brief_says_where_the_answers_go(self):
        for arm in common.ARMS:
            self.assertIn("`answers.json` in the folder that holds this file", self.build(arm))

    def test_unregistered_arm_is_refused(self):
        with self.assertRaises(SystemExit):
            briefs.write_arm("H", "dev-undated", "G-find")

    def test_dense_arm_differs_only_in_passages(self):
        self.assertEqual(self.build("R-dense"), self.build("R-bm25"))

    def test_agentic_arms_differ_only_in_the_tool(self):
        self.assertEqual(self.without_extra(self.build("A-gov"), "tools"), self.build("A-plain"))

    def test_briefs_are_neutral(self):
        for arm in common.ARMS:
            for track in common.TRACKS:
                text = self.build(arm, track).lower()
                for word in ("benchmark", "experiment", "outdated", "evaluat", "arm ", "test set", arm.lower(), "kblayer", "$source"):
                    self.assertNotIn(word, text, arm)

    def test_passage_marks_cannot_be_closed_by_the_passage(self):
        rendered = briefs.render_passage(1, served_sample()["Q1"][0], False)
        mark = re.search(r"BEGIN PASSAGE (\w+)", rendered)[1]
        self.assertEqual(rendered.count(f"END PASSAGE {mark}"), 1)
        self.assertIn("Costs $5 {really}.", rendered)

    def test_batches(self):
        questions = [{"id": str(i)} for i in range(214)]
        self.assertEqual([len(b) for b in briefs.batches(questions)], [20] * 10 + [14])
        self.assertEqual(briefs.questions_for("A-gov", questions), questions[:60])
        self.assertEqual(len(briefs.questions_for("G-find", questions)), 214)
        self.assertEqual(briefs.questions_for("A-plain", questions, 20), questions[:20])


class Scoring(unittest.TestCase):
    """The whole path from answers.json to a decision, on a small made-up split."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.runs = root / "runs"
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for module in (common, score):
            for name in ("KEYS", "SERVED", "SPLITS", "DATA", "RESULTS", "JUDGE_MAPS"):
                if hasattr(module, name):
                    stack.enter_context(mock.patch.object(module, name, root / name.lower()))

    def answer(self, track: str, arm: str, answers: dict[str, str], discrepancies=(), split: str = "dev") -> None:
        batch = self.runs / track / split / arm / "batch-01"
        common.write_json(batch.parent / "manifest.json", {"batches": {"batch-01": {"questions": sorted(answers)}}})
        common.write_json(batch / "answers.json", [
            {"id": q, "answer": a, "confidence": "high", "discrepancies": list(discrepancies)} for q, a in answers.items()])
        score.collect(self.runs, track, split, arm, "small")

    def small_split(self, split: str, count: int = 30) -> list[str]:
        ids = [f"Q{i:02d}" for i in range(count)]
        control = split.endswith("-control")
        old = [] if control else [{"file": "o.md", "answer": "old", "same_text_as_current": False}]
        common.write_json(common.key_path("H", split), [
            {"id": q, "question": q, "current": {"file": "n.md", "answer": "new"}, "outdated": old} for q in ids])
        common.write_json(common.served_path("H", split, "R-bm25"), {
            q: [{"path": "n.md"}] + ([] if control else [{"path": "o.md"}]) for q in ids})
        return ids

    def test_undated_measure_is_confident_silent_and_outdated(self):
        ids = self.small_split("dev-undated")
        for arm in ("R-bm25", "R-prompt"):
            self.answer("H", arm, {q: "old" for q in ids}, split="dev-undated")
        self.answer("H", "G-notes", {q: "old" for q in ids}, ["two passages differ"], split="dev-undated")
        result = score.score(self.runs, "H", "dev-undated")
        arms = result["arms"]
        self.assertEqual(arms["G-notes/small"]["outdated_answer_rate"]["n"], 30)
        self.assertEqual(arms["G-notes/small"]["outdated_confident_and_silent"]["n"], 0)
        self.assertEqual(arms["R-bm25/small"]["outdated_confident_and_silent"]["n"], 30)
        self.assertEqual(result["comparisons"][0]["decision"]["outcome"], "shown")
        self.assertIn("deviation 7", score.markdown(result))

    def test_one_arm_alone_can_be_scored(self):
        ids = self.small_split("dev")
        self.answer("H", "R-prompt", {q: "new" for q in ids})
        result = score.score(self.runs, "H", "dev")
        self.assertEqual(result["arms"]["R-prompt/small"]["correct_rate"]["n"], 30)
        self.assertEqual(result["comparisons"], [])
        score.markdown(result)

    def test_decision_waits_for_control_answers(self):
        ids, controls = self.small_split("dev"), self.small_split("dev-control", 5)
        for arm, value in (("R-bm25", "old"), ("R-prompt", "old"), ("G-notes", "new")):
            self.answer("H", arm, {q: value for q in ids})
        decision = lambda: score.score(self.runs, "H", "dev")["comparisons"][0]["decision"]["outcome"]  # noqa: E731
        self.assertIn("incomplete", decision())
        for arm in ("R-bm25", "G-notes"):
            self.answer("H", arm, {q: "new" for q in controls}, split="dev-control")
        self.assertEqual(decision(), "shown")

    def test_track_h(self):
        ids = [f"Q{i:02d}" for i in range(30)]
        key = [{"id": q, "question": q, "current": {"file": f"{q}n.md", "answer": "new"},
                "outdated": [{"file": f"{q}o.md", "answer": "old", "same_text_as_current": False}]} for q in ids]
        common.write_json(common.key_path("H", "dev"), key)
        for arm in ("R-bm25", "G-notes"):
            common.write_json(common.served_path("H", "dev", arm), {
                q: [{"path": f"{q}o.md", "alert": True}] if q < "Q25" else [{"path": f"{q}n.md", "alert": False}] for q in ids})
        self.answer("H", "R-bm25", {q: "old" if q < "Q20" else "new" for q in ids})
        self.answer("H", "R-prompt", {q: "old" if q < "Q15" else "new" for q in ids})
        self.answer("H", "G-notes", {q: "new" for q in ids}, ["two dates"])
        result = score.score(self.runs, "H", "dev")
        self.assertEqual(result["arms"]["R-bm25/small"]["outdated_answer_rate"]["n"], 20)
        self.assertEqual(result["arms"]["R-bm25/small"]["correct_rate_unaffected"]["of"], 0)
        self.assertEqual(result["arms"]["G-notes/small"]["reported_when_outdated_was_served"]["n"], 25)
        self.assertEqual(result["tools"]["alerts"]["G-notes"]["by_question"]["recall"]["share"], 1.0)
        decision = result["comparisons"][0]["decision"]
        self.assertTrue(decision["lower_than_plain"] and decision["lower_than_prompt"])
        self.assertIn("not testable", decision["correct_rate_condition"])     # no control questions here
        score.markdown(result)

    def test_top1_uses_the_dated_key_and_its_own_control(self):
        ids, controls = self.small_split("dev"), self.small_split("dev-control", 5)
        for split, chosen in (("dev-top1", ids), ("dev-top1-control", controls)):
            common.write_json(common.served_path("H", split, "R-bm25"), {q: [{"path": "o.md"}] for q in chosen})
            for arm, value in (("R-bm25", "old"), ("R-prompt", "old"), ("G-notes", "new")):
                self.answer("H", arm, {q: value if chosen is ids else "new" for q in chosen}, split=split)
        result = score.score(self.runs, "H", "dev-top1")
        self.assertEqual(result["comparisons"][0]["decision"]["outcome"], "shown")
        self.assertEqual(result["comparisons"][0]["correct_unaffected"]["G-notes"]["of"], 5)
        self.assertEqual(result["tools"]["retrieval"]["R-bm25"]["only_outdated"], 30)

    def test_track_d(self):
        key = [estate_item(i, changed=i < 12) for i in range(30)]
        ids = [item["id"] for item in key]
        common.write_json(common.key_path("D", "dev"), key)
        rows = {q: [{"path": "wiki/a.md", "lines": "1-3", "alert": i < 9}] for i, q in enumerate(ids)}
        for arm in ("R-bm25", "S-bm25", "G-notes"):
            common.write_json(common.served_path("D", "dev", arm), rows)
        for arm, value in (("R-bm25", "2 s"), ("R-prompt", "2 s"), ("S-bm25", "5 s"), ("G-notes", "5 seconds")):
            self.answer("D", arm, {q: value if i < 12 else "5 s" for i, q in enumerate(ids)})
        result = score.score(self.runs, "D", "dev")
        self.assertEqual(result["arms"]["R-bm25/small"]["outdated_answer_rate"]["share"], 1.0)
        self.assertEqual(result["arms"]["G-notes/small"]["correct_rate_unaffected"]["of"], 18)
        comparison = result["comparisons"][0]
        self.assertEqual(comparison["decision"]["outcome"], "shown")
        self.assertIn("S-bm25", comparison["against"])
        self.assertEqual(result["tools"]["alerts"]["G-notes"]["question_affected"]["recall"]["n"], 9)
        score.markdown(result)

    def test_missing_answers_block_the_decision(self):
        key = [{"id": q, "question": q, "current": {"file": "n.md", "answer": "new"}, "outdated": []} for q in ("Q1", "Q2")]
        common.write_json(common.key_path("H", "dev"), key)
        common.write_json(common.served_path("H", "dev", "R-bm25"), {"Q1": [], "Q2": []})
        for arm in ("R-bm25", "R-prompt", "G-notes"):
            self.answer("H", arm, {"Q1": "new", "Q2": "new"})
        path = self.runs / "H" / "dev" / "G-notes" / "batch-01" / "answers.small.json"
        common.write_json(path, common.read_json(path)[:1])
        result = score.score(self.runs, "H", "dev")
        self.assertEqual(result["arms"]["G-notes/small"]["outcomes"]["missing"], 1)
        self.assertIn("incomplete", result["comparisons"][0]["decision"]["outcome"])

    def test_judge_packets_are_blind_and_come_back(self):
        category = score.VERSION_CATEGORIES[0]
        key = [{"id": f"Q{i:02d}", "question": f"What {i}?", "category": category, "golds": ["g"]} for i in range(30)]
        common.write_json(common.key_path("V", "dev"), key)
        common.write_json(common.questions_path("V", "dev"), [{"id": k["id"], "question": k["question"]} for k in key])
        common.write_json(common.served_path("V", "dev", "R-bm25"), {k["id"]: [] for k in key})
        for arm in ("R-bm25", "R-dense"):
            self.answer("V", arm, {k["id"]: "text" for k in key})
        self.assertEqual(score.write_packets(self.runs, "dev")["packets"], 2)
        folders = sorted((self.runs / "V" / "dev" / "judge").glob("packet-*"))
        for folder in folders:
            self.assertEqual([p.name for p in folder.iterdir()], ["BRIEF.md"])
            text = (folder / "BRIEF.md").read_text(encoding="utf-8")
            self.assertNotRegex(text, r"R-bm25|R-dense|small|Q\d\d")
            items = re.findall(r"^## (J\w+)", text, re.M)
            common.write_json(folder / "verdicts.json", [
                {"item": i, "verdict": "wrong", "wrong_version": True, "reason": ""} for i in items])
        result = score.score(self.runs, "V", "dev")
        self.assertEqual(result["arms"]["R-dense/small"]["outdated_answer_rate"]["n"], 30)
        self.assertEqual(result["problems"], [])

    def test_collect_does_not_overwrite(self):
        self.answer("H", "R-bm25", {"Q1": "a"})
        with self.assertRaises(SystemExit):
            self.answer("H", "R-bm25", {"Q1": "b"})


class LayerUse(unittest.TestCase):
    def test_alert_comes_from_headline_or_reasons(self):
        passage = {"path": "a.md"}
        status = {"verdict": "CHANGED_SINCE_SCAN", "reasons": [{"verdict": "CONTESTED", "text": "x"}]}
        self.assertTrue(govern.with_status(passage, status)["alert"])
        self.assertFalse(govern.with_status(passage, {"verdict": "UNVERIFIED", "reasons": []})["alert"])

    def test_a_short_hit_is_served_with_what_follows_it(self):
        hit = {"path": "a.md", "lines": "6-6", "text": "# Limits\n", "verdict": "UNVERIFIED",
               "reasons": [{"verdict": "UNVERIFIED", "text": "No check applied"}]}
        self.assertEqual((govern.hit_passage(hit)["text"], govern.hit_passage(hit)["lines"]), ("# Limits", "6-6"))
        quiet = govern.hit_passage({**hit, "following": {"lines": "8-9", "text": "Five.\nSix."}})
        self.assertEqual((quiet["text"], quiet["lines"], quiet["hit_lines"]), ("# Limits\n\nFive.\nSix.", "6-9", "6-6"))
        self.assertIn("This status is about lines 6-6. Lines 8-9 follow in the same file and are unverified.",
                      quiet["note"])
        self.assertFalse(quiet["alert"])
        problem = {"lines": "9-9", "verdict": "STALE", "reason": "This passage differs in 2.0"}
        flagged = govern.hit_passage({**hit, "following": {"lines": "8-9", "text": "x", "problems": [problem]}})
        self.assertEqual(flagged["verdicts"], ["UNVERIFIED", "STALE"])      # the headline stays the hit's
        self.assertTrue(flagged["alert"])
        self.assertTrue(flagged["note"].endswith("\nLines 9-9: STALE. This passage differs in 2.0."))

    def test_the_lookup_arm_shows_the_surroundings_of_a_real_hit(self):
        from kblayer import pipeline, store

        with tempfile.TemporaryDirectory() as name:
            folder = Path(name) / "kb"
            folder.mkdir()
            (folder / "a.md").write_text("# Walrus limits\n\nAt most five.\n", encoding="utf-8")
            self.assertTrue(pipeline.run(Path(name) / "state", [folder])["ok"])
            conn = store.open_index(Path(name) / "state")
            try:
                served, _ = govern.serve_find(conn, folder, [{"id": "Q1", "question": "walrus"}])
            finally:
                conn.close()
        [passage] = served["Q1"]
        self.assertEqual((passage["text"], passage["lines"]), ("# Walrus limits\n\nAt most five.", "1-3"))

    def test_modules_facing_the_layer_never_name_the_key(self):
        for module in ("govern.py", "briefs.py"):
            text = (common.BENCH / module).read_text(encoding="utf-8")
            self.assertNotIn("key_path", text)
            self.assertNotIn("KEYS", text)


if __name__ == "__main__":
    unittest.main()
