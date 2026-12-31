"""Tests for kblayer.compare, and the ``EstateCase`` fixture the verdict and api tests share."""

from __future__ import annotations

import json
from types import SimpleNamespace

from kblayer import compare, store
from kblayer.model import Atom
from tests_kblayer.helpers import TempCase

VERSION = "stand-in-1"


def value(raw: str, norm: str, label: str = "", type: str = "duration", unit: str = "") -> dict:
    """One value expected in a passage text: how it is written, what it means, its label."""
    return {"raw": raw, "norm": norm, "label": label, "type": type, "unit": unit}


def passage(text: str, *values: dict, kind: str = "para", heading: str = "") -> dict:
    return {"text": text, "values": values, "kind": kind, "heading": heading}


class EstateCase(TempCase):
    """Writes index rows directly, with a stand-in for the atoms module.

    Most tests are about what is found, so they use the loose display mode;
    ``StrictDisplayTests`` covers what the default mode shows.
    """

    show_inferred = "all"

    def setUp(self) -> None:
        super().setUp()
        self.conn = self.index()
        self.labels: dict[tuple[str, int], str] = {}
        compare._atoms = SimpleNamespace(
            EXTRACTOR_VERSION=VERSION,
            comparable=lambda a, b: a.type == b.type and a.unit == b.unit,
            same_value=lambda a, b: a.type == b.type and a.norm == b.norm,
            label=lambda text, atom: self.labels.get((text, atom.start), ""),
        )
        self.root_id = self.add_root("wiki")
        self.scan_id = self.add_scan()

    def tearDown(self) -> None:
        compare._atoms = None
        super().tearDown()

    def compare(self) -> dict:
        return compare.run(self.conn, show_inferred=self.show_inferred)

    def add_root(self, label: str) -> int:
        folder = self.roots / label
        folder.mkdir(exist_ok=True)
        return self.conn.execute(
            "INSERT INTO root(path, label) VALUES (?, ?)", (store.posix(folder), label)
        ).lastrowid

    def add_scan(self) -> int:
        self.scan_id = self.conn.execute(
            "INSERT INTO scan(started_at, finished_at, tool_version) VALUES (?, ?, 'test')",
            ("2026-12-22T10:00:00Z", "2026-12-22T10:00:05Z"),
        ).lastrowid
        return self.scan_id

    def add_file(self, path: str, *passages: dict, kind: str = "doc", root_id: int | None = None,
                 on_disk: bool = True) -> list[str]:
        """Capture a file made of the given passages; returns their body hashes."""
        root_id = root_id or self.root_id
        full = "".join(p["text"] for p in passages)
        sha = store.put_blob(self.conn, full.encode("utf-8"))
        size = mtime = None
        if on_disk:
            root = self.conn.execute("SELECT path FROM root WHERE root_id = ?", (root_id,))
            target = self.roots / root.fetchone()["path"].rsplit("/", 1)[1] / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(full.encode("utf-8"))
            size, mtime = target.stat().st_size, target.stat().st_mtime_ns
        self.conn.execute(
            "INSERT INTO item(scan_id, root_id, path, state, kind, sha256, size, mtime_ns) "
            "VALUES (?, ?, ?, 'captured', ?, ?, ?, ?)",
            (self.scan_id, root_id, path, kind, sha, size, mtime))
        known = self.conn.execute("SELECT 1 FROM doc_text WHERE sha256 = ?", (sha,)).fetchone()
        if known is None:
            self._add_passages(sha, full, passages)
        return [store.body_hash(p["text"]) for p in passages]

    def _add_passages(self, sha: str, full: str, passages: tuple[dict, ...]) -> None:
        doc_id = self.conn.execute(
            "INSERT INTO doc_text(sha256, canon_version, text) VALUES (?, 'v1', ?)", (sha, full)
        ).lastrowid
        start, line = 0, 1
        for number, item in enumerate(passages):
            text = item["text"]
            body_hash = store.put_body(self.conn, text)
            end_line = line + text.rstrip("\n").count("\n")
            self.conn.execute(
                "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line,"
                " kind, heading_path, body_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (doc_id, number, start, start + len(text), line, end_line, item["kind"],
                 item["heading"], body_hash))
            start, line = start + len(text), line + text.count("\n")
            self._add_atoms(body_hash, text, item["values"])

    def _add_atoms(self, body_hash: str, text: str, values: tuple[dict, ...]) -> None:
        added = self.conn.execute(
            "INSERT OR IGNORE INTO atom_run VALUES (?, ?, ?)", (body_hash, VERSION, len(values)))
        if not added.rowcount:
            return
        position = 0
        for item in values:
            begin = text.index(item["raw"], position)
            position = begin + len(item["raw"])
            self.labels[(text, begin)] = item["label"]
            self.conn.execute(
                "INSERT INTO atom(body_hash, type, raw, norm, unit, start, end, extractor_version)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (body_hash, item["type"], item["raw"], item["norm"], item["unit"], begin,
                 position, VERSION))

    def add_state(self, path: str, state: str, reason: str = "") -> None:
        self.conn.execute(
            "INSERT INTO item(scan_id, root_id, path, state, reason, kind) "
            "VALUES (?, ?, ?, ?, ?, 'other')", (self.scan_id, self.root_id, path, state, reason))

    def link(self, a: str, b: str, *, level: str = "passage", direction: str = "a_from_b",
             basis: str = "inferred", relation: str = "near_copy", **methods: int) -> None:
        self.conn.execute(
            "INSERT INTO link(level, a_id, b_id, relation, direction, basis, detector, evidence_json)"
            " VALUES (?, ?, ?, ?, ?, ?, 'test', ?)",
            (level, a, b, relation, direction, basis, json.dumps({"methods": methods})))

    def declare(self, pattern: str, origin: str, by: str = "command") -> None:
        self.conn.execute(
            "INSERT INTO declaration(root_id, pattern, origin, declared_by, declared_at) "
            "VALUES (NULL, ?, ?, ?, '2026-12-22T10:00:00Z')", (pattern, origin, by))

    def mention(self, name: str, *hashes: str) -> int:
        self.conn.execute("INSERT OR IGNORE INTO map_node(type, name, norm) VALUES "
                          "('service', ?, ?)", (name, name))
        node = self.conn.execute(
            "SELECT node_id FROM map_node WHERE norm = ?", (name,)).fetchone()["node_id"]
        for body_hash in hashes:
            self.conn.execute(
                "INSERT INTO map_mention VALUES (?, ?, 0, 1)", (node, body_hash))
        return node

    def blob_of(self, path: str) -> str:
        return self.conn.execute(
            "SELECT sha256 FROM item WHERE path = ? AND scan_id = ?", (path, self.scan_id)
        ).fetchone()["sha256"]

    def findings(self, type: str | None = None, shown: bool | None = None) -> list[dict]:
        rows = [dict(row) for row in self.conn.execute("SELECT * FROM finding ORDER BY finding_id")]
        for row in rows:
            row["detail"] = json.loads(row["detail_json"])
        return [r for r in rows if type in (None, r["type"]) and shown in (None, bool(r["display"]))]

    def linked_pair(self, left: dict, right: dict, **link) -> tuple[str, str]:
        """A wiki page derived from a specification, already compared."""
        [a] = self.add_file("wiki/payment.md", left)
        [b] = self.add_file("specs/pay.md", right)
        self.link(a, b, **link)
        self.compare()
        return a, b


SIXTY = passage("Intro.\nThe timeout is 60 s.\n", value("60 s", "60000", "timeout"))
THIRTY = passage("The timeout is 30 seconds.\n", value("30 seconds", "30000", "timeout"))


class LongPassageTests(EstateCase):
    """A log or a table of thousands of values must not be compared value by value by value.

    One such passage once took the comparison of a whole repository from seconds to half an
    hour. The work is counted, not timed, and stops at the limit instead of running for minutes.
    """

    LINES = 3000

    def limit_comparisons(self, limit: int) -> None:
        rule, calls = compare._atoms.comparable, iter(range(limit))

        def counted(a: Atom, b: Atom) -> bool:
            if next(calls, None) is None:
                raise AssertionError(f"more than {limit} comparisons of two values")
            return rule(a, b)

        compare._atoms.comparable = counted

    @staticmethod
    def long_passage(prefix: str, labels: list[str], first: int, lines: int) -> dict:
        values = [value(f"{prefix}{n}", str(first + n), labels[n % len(labels)], type="number")
                  for n in range(lines)]
        return passage("".join(f"{v['raw']}\n" for v in values), *values, kind="data")

    def test_a_long_log_against_a_short_source(self):
        log = self.long_passage("e", [f"lane {n} depth" for n in range(20)], 0, self.LINES)
        source = self.long_passage("s", [f"crate {n} width" for n in range(40)], 10**6, 40)
        self.limit_comparisons(20 * self.LINES)
        self.linked_pair(log, source)
        self.assertEqual(len(self.findings("value_missing", shown=False)), self.LINES)
        self.assertEqual(len(self.findings()), self.LINES)

    def test_two_long_tables_with_one_label(self):
        left = self.long_passage("e", ["lane depth"], 0, self.LINES)
        right = self.long_passage("s", ["lane depth"], 10**6, self.LINES)
        self.limit_comparisons(20 * self.LINES)
        self.linked_pair(left, right)
        found = self.findings("value_differs", shown=False)
        self.assertEqual(len(found), self.LINES)
        self.assertEqual({f["detail"]["hidden_because"] for f in found},
                         {"several values here have this label"})
        # Every value is held against the first one of the source.
        self.assertEqual({f["detail"]["right"]["norm"] for f in found}, {str(10**6)})

    def test_repeated_source_values_are_still_one_statement(self):
        """Repetitions of a value do not make a similar label unclear; a second value does."""
        left = passage("a7 \n", value("a7", "7", "read timeout limit"))
        again = [value("b8", "8", "read timeout"), value("c8", "8", "read timeouts")]
        self.linked_pair(left, passage("b8 c8 \n", *again))
        [found] = self.findings("value_differs")
        self.assertEqual((found["detail"]["aligned_by"], found["detail"]["right"]["raw"]),
                         ("label_overlap", "b8"))


class ValueTests(EstateCase):
    def test_different_value_under_the_same_label(self):
        a, b = self.linked_pair(SIXTY, THIRTY)
        [found] = self.findings()
        self.assertEqual((found["type"], found["display"]), ("value_differs", 1))
        self.assertEqual((found["left_hash"], found["right_hash"]), (a, b))
        detail = found["detail"]
        self.assertEqual((detail["left"]["raw"], detail["right"]["raw"]), ("60 s", "30 seconds"))
        self.assertEqual(detail["left"]["label"], "timeout")
        self.assertEqual(SIXTY["text"][detail["left"]["start"]:detail["left"]["end"]], "60 s")
        self.assertEqual((detail["left_at"]["line"], detail["right_at"]["line"]), (2, 1))

    def test_reformatted_equal_value_is_no_difference(self):
        self.linked_pair(passage("Timeout: 30s\n", value("30s", "30000", "timeout")), THIRTY)
        [found] = self.findings()
        self.assertEqual(found["type"], "values_match")
        self.assertEqual(found["detail"]["counts"], {"values": 1, "compared": 1, "matched": 1})

    def test_reversed_direction_is_read_correctly(self):
        [a] = self.add_file("a.md", SIXTY)
        [b] = self.add_file("b.md", THIRTY)
        self.link(b, a, direction="b_from_a")
        self.compare()
        self.assertEqual(self.findings()[0]["left_hash"], a)

    def test_unknown_direction_and_absent_text_are_not_compared(self):
        [a] = self.add_file("a.md", SIXTY)
        [b] = self.add_file("b.md", THIRTY)
        self.link(a, b, direction="unknown")
        gone = store.put_body(self.conn, "The timeout is 10 s.")
        self.link(a, gone)
        self.compare()
        self.assertEqual(self.findings(), [])

    def test_different_labels_do_not_raise_a_difference(self):
        self.linked_pair(SIXTY, passage("Interval: 5 s\n", value("5 s", "5000", "interval")),
                         relation="shares_values")
        self.assertEqual(self.findings(shown=True), [])
        self.assertEqual([f["type"] for f in self.findings()], ["value_missing"])

    def test_missing_values_are_shown_only_for_naming_types(self):
        self.linked_pair(
            passage("Port 8443, 60 s.\n", value("8443", "8443", "port", "port"),
                    value("60 s", "60000", "wait")),
            passage("Nothing to compare.\n"), basis="declared")
        shown = {f["detail"]["left"]["type"]: f["display"] for f in self.findings("value_missing")}
        self.assertEqual(shown, {"port": 1, "duration": 0})

    def test_missing_name_on_an_inferred_link_needs_a_close_counterpart(self):
        port = value("8443", "8443", "port", "port")
        name = value("pay_api", "pay_api", "", "identifier")
        half = value("30 s", "30000", "timeout")
        for text, values, relation, expected in (
            ("30 s, 8443", (half, port), "near_copy", 1),
            ("30 s; 8443", (half, port), "shares_values", 0),
            ("30 s, 8443, pay_api", (half, port, name), "near_copy", 0),
            ("only 8443", (port,), "near_copy", 0),
        ):
            with self.subTest(text=text):
                self.conn.execute("DELETE FROM link")
                [a] = self.add_file(f"{text[:4]}{len(text)}{relation}.md", passage(text, *values))
                self.conn.execute("DELETE FROM item WHERE path = 'source.md'")
                [b] = self.add_file("source.md", THIRTY)
                self.link(a, b, relation=relation)
                self.compare()
                shown = self.findings("value_missing", shown=True)
                self.assertEqual(len(shown), expected)
                self.assertTrue(all(f["display"] == 2 and "to_check" in f["detail"] for f in shown), shown)

    def test_value_found_elsewhere_in_the_source_file_is_not_reported(self):
        [a] = self.add_file("a.md", SIXTY)
        [b, _] = self.add_file("b.md", THIRTY, passage("Batch timeout: 60 seconds.\n",
                                                       value("60 seconds", "60000", "timeout")))
        self.link(a, b)
        self.compare()
        self.assertEqual(self.findings(shown=True), [])

    def test_value_stated_by_another_source_is_not_reported(self):
        [a] = self.add_file("a.md", SIXTY)
        [b] = self.add_file("b.md", THIRTY)
        [c] = self.add_file("c.md", passage("Timeout = 60s\n", value("60s", "60000", "timeout")))
        self.link(a, b)
        self.link(a, c)
        self.compare()
        self.assertEqual([f["type"] for f in self.findings(shown=True)], ["values_match"])

    def test_extra_value_beside_a_matching_one_is_not_reported(self):
        self.linked_pair(
            passage("Timeout 30 s, or 60 s.\n", value("30 s", "30000", "timeout"),
                    value("60 s", "60000", "timeout")), THIRTY)
        self.assertEqual(self.findings(shown=True), [])

    def test_swapped_values_do_not_count_as_a_match(self):
        self.linked_pair(
            passage("Timeout 5 s, interval 30 s.\n", value("5 s", "5000", "timeout"),
                    value("30 s", "30000", "interval")),
            passage("Timeout 30 s, interval 5 s.\n", value("30 s", "30000", "timeout"),
                    value("5 s", "5000", "interval")))
        self.assertEqual(self.findings("values_match"), [])
        self.assertEqual(self.findings(shown=True), [])

    def test_different_stated_environment_is_scope_not_difference(self):
        self.linked_pair(
            passage("In staging the timeout is 60 s.\n", value("60 s", "60000", "timeout")),
            passage("In production the timeout is 30 s.\n", value("30 s", "30000", "timeout")))
        [found] = self.findings("value_differs")
        self.assertEqual(found["display"], 0)
        self.assertEqual(found["detail"]["scope"]["left"]["environment"], ["staging"])

    def test_a_document_date_is_not_a_difference(self):
        self.linked_pair(
            passage("Last updated 2026-01-02\n", value("2026-01-02", "2026-01-02", "last updated", "date")),
            passage("Last updated 2026-03-04\n", value("2026-03-04", "2026-03-04", "last updated", "date")))
        self.assertEqual(self.findings(shown=True), [])

    def test_marker_on_one_side_is_recorded_hidden(self):
        self.linked_pair(
            passage("Must not exceed 30 s.\n", value("Must not", "must_not", type="negation"),
                    value("30 s", "30000", "exceed")), THIRTY)
        [marker] = [f for f in self.findings() if f["detector"] == compare.MARKER_DETECTOR]
        self.assertEqual(marker["display"], 0)
        self.assertEqual(marker["detail"]["markers"], {"left": ["negation:must_not"], "right": []})
        self.assertEqual(self.findings("values_match")[0]["detail"]["counts"]["values"], 1)

    def test_declared_original_outranks_an_inferred_direction(self):
        self.declare("wiki/*", "declared_original")
        self.linked_pair(SIXTY, THIRTY)
        self.assertEqual(self.findings(), [])


class AlignmentTests(EstateCase):
    def shown(self) -> list[tuple]:
        return [(f["type"], f["detail"].get("aligned_by")) for f in self.findings(shown=True)]

    def pair(self, left: list[tuple], right: list[tuple], type: str = "duration", **link) -> list[tuple]:
        """Compare two passages whose values are given as (raw, label)."""
        def build(name: str, items: list[tuple]) -> dict:
            text = name + " " + ", ".join(raw for raw, _ in items) + "\n"
            return passage(text, *(value(raw, raw, label, type) for raw, label in items))
        self.linked_pair(build("Here", left), build("There", right), **link)
        return self.shown()

    def test_label_words(self):
        for a, b in (("requests timeout", "request time-out"), ("max retries", "max retry"),
                     ("time out", "timeouts"), ("caches", "cache"), ("re-try", "retry")):
            self.assertEqual(compare.label_words(a), compare.label_words(b), (a, b))
        self.assertNotEqual(compare.label_words("status"), compare.label_words("statu"))

    def test_label_overlap(self):
        for a, b, enough in (("timeout", "payment timeout", True), ("", "", False),
                             ("connect timeout", "read timeout", False),
                             ("max connection", "max retries", False),
                             ("max timeout", "min timeout", False), ("max", "max timeout", False)):
            self.assertIs(compare.label_overlap(a, b) >= 50, enough, (a, b))

    def test_plural_and_partial_labels_align(self):
        self.assertEqual(self.pair([("60 s", "requests timeout"), ("9 s", "")],
                                   [("30 s", "request timeout"), ("8 s", "")]),
                         [("value_differs", "label")])

    def test_partial_label_aligns(self):
        self.assertEqual(self.pair([("60 s", "timeout"), ("9 s", "")],
                                   [("30 s", "payment timeout"), ("8 s", "")]),
                         [("value_differs", "label_overlap")])

    def test_ambiguous_partial_label_stays_silent(self):
        self.assertEqual(self.pair([("60 s", "timeout")],
                                   [("30 s", "read timeout"), ("5 s", "connect timeout")]), [])

    def test_partial_label_does_not_take_the_counterpart_of_an_exact_one(self):
        self.assertEqual(self.pair([("60 s", "timeout"), ("5 s", "connect timeout")],
                                   [("30 s", "timeout")]), [("value_differs", "label")])

    def test_several_values_under_one_label_stay_silent(self):
        self.assertEqual(self.pair([("27%", "gate"), ("42%", "gate")], [("15%", "gate")], "percent"), [])

    def test_several_durations_with_unrelated_labels_stay_silent(self):
        self.assertEqual(self.pair([("60 s", "lease"), ("9 s", "poll")],
                                   [("30 s", "timeout"), ("8 s", "backoff")]), [])

    def test_only_value_of_its_type_aligns_similar_text(self):
        self.assertEqual(self.pair([("60 s", "wait")], [("30 s", "timeout")]),
                         [("value_differs", "only_value_of_type")])

    def test_only_value_is_not_enough_for_shared_values(self):
        self.assertEqual(self.pair([("60 s", "")], [("30 s", "")], relation="shares_values"), [])

    def test_only_value_with_a_declared_file(self):
        for label, expected in (("", 1), ("subscription", 0)):
            with self.subTest(label=label):
                for table in ("link", "item"):
                    self.conn.execute(f"DELETE FROM {table}")
                [a] = self.add_file("a.md", passage(f"{label}: 90 days", value("90 days", "90", label)))
                [b] = self.add_file("b.md", passage("Rerun: 30 days", value("30 days", "30", "rerun")))
                self.link(self.blob_of("a.md"), self.blob_of("b.md"), level="doc", basis="declared",
                          relation="declared_source")
                self.link(a, b, relation="shares_values")
                self.compare()
                self.assertEqual(len(self.shown()), expected)

    def _declared_only(self, *sources: dict) -> None:
        self.add_file("a.md", SIXTY)
        self.add_file("b.md", *sources)
        self.link(self.blob_of("a.md"), self.blob_of("b.md"), level="doc", basis="declared",
                  relation="declared_source")
        self.compare()

    def test_declared_source_without_a_passage_link_is_still_compared(self):
        self._declared_only(passage("Interval: 5 s\n", value("5 s", "5000", "interval")), THIRTY)
        self.assertEqual(self.shown(), [("value_differs", "label")])

    def test_declared_source_with_two_equal_candidates_is_left_alone(self):
        self._declared_only(THIRTY, passage("Timeout: 20 s\n", value("20 s", "20000", "timeout")))
        self.assertEqual(self.findings(), [])

    def test_names_align_only_by_equal_labels(self):
        self.assertEqual(self.pair([("a_b", "engine reason")], [("c_d", "engine")], "identifier"), [])


class BothOriginalsTests(EstateCase):
    def conflict(self, text: str, path: str, kind: str = "source") -> list[dict]:
        self.declare("specs/**", "declared_original")
        [a] = self.add_file("specs/pay.md", passage(text, value("30 s", "30000", "timeout")))
        [_, b] = self.add_file(path, passage("kind: Deployment\n", kind="data"), passage(
            "timeout: 60s\n", value("60s", "60000", "timeout"), kind="data"), kind=kind)
        self.link(a, b, relation="shares_values")
        self.compare()
        return self.findings()

    def test_original_against_manifest_is_contested(self):
        [found] = self.conflict("The timeout is 30 s.\n", "deploy/production/deployment.yaml")
        self.assertEqual((found["type"], found["display"]), ("contested", 1))

    def test_other_stated_scope_is_not_a_conflict(self):
        [found] = self.conflict("In staging the timeout is 30 s.\n", "deploy/production/deployment.yaml")
        self.assertEqual((found["type"], found["display"]), ("contested", 0))

    def test_original_against_prose_is_not_compared(self):
        self.assertEqual(self.conflict("The timeout is 30 s.\n", "notes.md", kind="doc"), [])


class StrictDisplayTests(EstateCase):
    """The default display rules for findings that rest on an inferred link."""

    show_inferred = "strict"
    STRONG = {"sketch": 300, "fts": 200}

    def judge(self, left: dict = SIXTY, right: dict = THIRTY, *, path: str = "spec/openapi.yaml",
              kind: str = "source", recognised: bool = True, **link) -> list[dict]:
        [a] = self.add_file("wiki/pay.md", left)
        [b] = self.add_file(path, right, kind=kind)
        if recognised:
            node = self.mention("pay-api")
            self.conn.execute(
                "INSERT INTO map_edge(src, dst, relation, root_id, path, line, detector) "
                "VALUES (?, ?, 'exposes', ?, ?, 1, 'test')", (node, node, self.root_id, path))
        self.link(a, b, **(link or self.STRONG))
        self.compare()
        return [f for f in self.findings() if f["detector"] == compare.DETECTOR]

    def assert_hidden(self, found: list[dict], because: str) -> None:
        self.assertEqual([f["display"] for f in found], [0] * len(found))
        self.assertIn(because, found[0]["detail"]["hidden_because"])

    def test_strong_link_to_a_recognised_specification_is_shown(self):
        [found] = self.judge()
        self.assertEqual((found["type"], found["display"]), ("value_differs", 1))

    def test_declared_original_document_is_a_source(self):
        self.declare("spec/**", "declared_original")
        [found] = self.judge(path="spec/pay.md", kind="doc", recognised=False)
        self.assertEqual(found["display"], 1)

    def test_undeclared_document_is_not_a_source(self):
        self.assert_hidden(self.judge(path="spec/pay.md", kind="doc", recognised=False),
                           "not a recognised specification")

    def test_code_is_never_a_source_even_when_declared(self):
        self.assert_hidden(self.judge(path="pay.py", kind="code", basis="declared"), "program code")

    def test_unrecognised_data_file_is_not_a_source(self):
        self.assert_hidden(self.judge(recognised=False), "not a recognised specification")

    def test_one_method_is_not_enough(self):
        self.assert_hidden(self.judge(sketch=900, fts=149), "fewer than two")

    def test_shared_values_and_names_are_not_two_methods(self):
        self.assert_hidden(self.judge(shared_values=2000, map=2000), "fewer than two")

    def test_names_overlap_and_uniqueness_are_hidden(self):
        for left, right, because in (
            (value("a_b", "a_b", "calls", "identifier"), value("c_d", "c_d", "calls", "identifier"), "names"),
            (value("60 s", "60", "timeout"), value("30 s", "30", "payment timeout"), "labels are not equal"),
            (value("60 s", "60", "wait"), value("30 s", "30", "timeout"), "labels are not equal"),
        ):
            with self.subTest(because=because, label=right["label"]):
                for table in ("link", "item", "map_edge"):
                    self.conn.execute(f"DELETE FROM {table}")
                self.assert_hidden(self.judge(passage(f"Here {left['raw']} {right['label']}", left),
                                              passage(f"There {right['raw']}", right)), because)

    def test_flag_of_an_example_command_is_no_statement(self):
        """A page shows how to call a tool; a manifest runs the same tool with other flags."""
        right = passage("- --rate=5\n", value("5", "5", "rate", "number", ""))
        for command, is_flag in (("tool echo --rate=10\n", True), ("tool echo --rate 10\n", True), ("rate: 10\n", False)):
            for basis in ("inferred", "declared"):
                with self.subTest(command=command, basis=basis):
                    for table in ("link", "item", "map_edge"):
                        self.conn.execute(f"DELETE FROM {table}")
                    left = passage(command, value("10", "10", "rate", "number", ""), kind="code")
                    [found] = self.judge(left, right, basis=basis, **self.STRONG)
                    if is_flag and basis == "inferred":
                        self.assert_hidden([found], "example command")
                    else:
                        self.assertEqual((found["type"], found["display"]), ("value_differs", 1))

    def test_missing_value_needs_a_declared_source(self):
        left = passage("30 s, 8443", value("30 s", "30000", "timeout"), value("8443", "8443", "port", "port"))
        found = [f for f in self.judge(left) if f["type"] == "value_missing"]
        self.assert_hidden(found, "declared source")

    def test_scope_still_hides(self):
        self.assert_hidden(self.judge(
            passage("In staging the timeout is 60 s.", value("60 s", "60000", "timeout")),
            path="production/openapi.yaml"), "different stated scope")

    def test_match_follows_the_same_rules(self):
        same = passage("Timeout 30s", value("30s", "30000", "timeout"))
        self.assertEqual(self.judge(same)[0]["display"], 1)
        self.conn.execute("UPDATE link SET evidence_json = '{}'")
        self.compare()
        self.assertEqual([(f["type"], f["display"]) for f in self.findings()], [("values_match", 0)])

    def test_declared_links_keep_uniqueness(self):
        left = passage("Wait 60 s", value("60 s", "60000"))
        [found] = self.judge(left, recognised=False, basis="declared")
        self.assertEqual((found["display"], found["detail"]["aligned_by"]), (1, "only_value_of_type"))

    def test_declared_files_keep_uniqueness(self):
        self.judge(passage("Wait 60 s", value("60 s", "60000")), recognised=False, sketch=1)
        self.link(self.blob_of("wiki/pay.md"), self.blob_of("spec/openapi.yaml"), level="doc",
                  basis="declared")
        self.compare()
        self.assertEqual([f["display"] for f in self.findings("value_differs")], [1])

    def test_original_is_contested_only_by_recognised_truth(self):
        self.declare("wiki/**", "declared_original")
        [found] = self.judge()
        self.assertEqual((found["type"], found["display"]), ("contested", 1))
        self.conn.execute("DELETE FROM map_edge")
        self.compare()
        self.assertEqual([f["display"] for f in self.findings("contested")], [0])

    def test_a_statement_about_another_service_is_hidden(self):
        self.mention("tern-ledger")
        about = passage("The timeout of tern-ledger is 60 s.", value("60 s", "60000", "timeout"))
        self.assert_hidden(self.judge(about), "different services")
        self.conn.execute("UPDATE link SET basis = 'declared'")
        self.compare()
        self.assertEqual([f["display"] for f in self.findings("value_differs")], [0])

    def test_one_sided_subject_needs_similar_text(self):
        self.assert_hidden(self.judge(relation="shares_values", **self.STRONG), "nothing says")

    def test_a_folder_and_a_file_in_it_are_one_path(self):
        self.assert_hidden(self.judge(
            passage("Schema: depot/schema/crate.xsd", value("depot/schema/crate.xsd", "a", "schema", "identifier")),
            passage("Schema: schema/", value("schema/", "b", "schema", "identifier")), basis="declared"),
            "part of the other")

    def test_modes_record_the_same_findings(self):
        strict = {f["finding_id"] for f in self.judge(recognised=False)}
        result = compare.run(self.conn, show_inferred="all")
        self.assertEqual((result["show_inferred"], result["shown"]), ("all", 1))
        self.assertEqual({f["finding_id"] for f in self.findings()}, strict)
        stored = self.conn.execute("SELECT value FROM meta WHERE key = ?", (compare.MODE_KEY,))
        self.assertEqual(stored.fetchone()["value"], "all")
        self.assertEqual(compare.run(self.conn)["show_inferred"], "strict")
        with self.assertRaises(ValueError):
            compare.run(self.conn, show_inferred="loose")


class StaleTests(EstateCase):
    def _two_scans(self, derived: dict) -> None:
        self.add_file("specs/pay.md", passage("The timeout is 60 seconds.\n",
                                              value("60 seconds", "60000", "timeout")))
        self.add_scan()
        self.linked_pair(derived, THIRTY)

    def test_value_of_the_earlier_source_version_is_stale(self):
        self._two_scans(SIXTY)
        self.assertEqual({f["type"] for f in self.findings(shown=True)}, {"stale", "value_differs"})
        self.assertEqual(self.findings("stale")[0]["detail"]["earlier"]["scan_id"], 1)

    def test_value_never_in_the_source_is_not_stale(self):
        self._two_scans(passage("Timeout 45 s\n", value("45 s", "45000", "timeout")))
        self.assertEqual([f["type"] for f in self.findings(shown=True)], ["value_differs"])


class StatusCodeTest(TempCase):
    def test_two_codes_are_compared_only_for_one_endpoint(self):
        from kblayer import atoms

        def side(text: str):
            atom = next(atom for atom in atoms.extract(text) if atom.type == "http_status")
            return text, compare.Value(atom, "returns")

        here = side("- `/crates/{no}` returns 503 while it is full")
        for other, is_apart in (("* `GET /crates/:no` returns `400` for a bad number", False),
                                ("* `GET /lids` returns `400` for a bad number", True), ("It returns 400 then.", True)):
            with self.subTest(other):
                self.assertEqual(bool(compare._other_answer(*here, *side(other))), is_apart)


class ContestedTests(EstateCase):
    def _contest(self, left: dict, right: dict, linked: bool = False) -> list[dict]:
        [a] = self.add_file("one.md", left)
        [b] = self.add_file("two.md", right)
        self.mention("pay-api", a, b)
        if linked:
            self.link(a, b)
        self.compare()
        return self.findings("contested")

    def test_two_documents_disagree(self):
        [found] = self._contest(SIXTY, THIRTY)
        self.assertEqual(found["display"], 1)

    def test_directed_link_is_not_contested(self):
        self.assertEqual(self._contest(SIXTY, THIRTY, linked=True), [])

    def test_equal_values_and_empty_labels_are_not_contested(self):
        self.assertEqual(self._contest(
            passage("Timeout 30 s, 9 h\n", value("30 s", "30000", "timeout"), value("9 h", "9")),
            THIRTY), [])

    def test_scope_from_heading_prevents_a_conflict(self):
        for number, (left, right) in enumerate((("Production", "Staging"), ("v1", "v2"),
                                                ("January 2026", "March 2026"))):
            with self.subTest(left=left):
                a = passage(f"Timeout 60 s ({number})\n", value("60 s", "60000", "timeout"),
                            heading=left)
                b = passage(f"Timeout 30 s ({number})\n", value("30 s", "30000", "timeout"),
                            heading=right)
                [x] = self.add_file(f"a{number}.md", a)
                [y] = self.add_file(f"b{number}.md", b)
                self.mention(f"svc{number}", x, y)
                self.compare()
                self.assertEqual(self.findings("contested", shown=True), [])
                hidden = [f for f in self.findings("contested") if {f["left_hash"], f["right_hash"]} == {x, y}]
                self.assertEqual(hidden[0]["detail"]["hidden_because"], "different stated scope")

    def test_compared_version_is_not_its_own_scope(self):
        [found] = self._contest(
            passage("Postgres version 14.2\n", value("14.2", "14.2", "postgres", "version")),
            passage("Postgres version 15.1\n", value("15.1", "15.1", "postgres", "version")))
        self.assertEqual(found["display"], 1)

    def test_names_are_not_contested(self):
        self.assertEqual(self._contest(
            passage("Calls `a-api`\n", value("a-api", "a-api", "calls", "identifier")),
            passage("Calls `b-api`\n", value("b-api", "b-api", "calls", "identifier"))), [])

    def test_source_files_and_one_file_are_not_shown_as_conflicts(self):
        [a] = self.add_file("conf.yaml", SIXTY, kind="source")
        [b, c] = self.add_file("two.md", THIRTY, passage("Timeout 5 s\n", value("5 s", "5000", "timeout")))
        self.mention("pay-api", a, b, c)
        self.compare()
        [found] = self.findings("contested")
        self.assertEqual((found["display"], {found["left_hash"], found["right_hash"]}), (0, {b, c}))

    def test_too_general_label_is_skipped_and_counted(self):
        hashes = []
        for number in range(compare.MAX_LABEL_GROUP + 1):
            hashes += self.add_file(f"{number}.md", passage(
                f"Timeout {number} s\n", value(f"{number} s", str(number), "timeout")))
        self.mention("pay-api", *hashes)
        self.assertEqual(self.compare()["labels_too_general"], 1)
        self.assertEqual(self.findings(), [])


class UnverifiableTests(EstateCase):
    def test_declared_by_row_or_front_matter_without_source(self):
        self.declare("gen/**", "declared_derived")
        self.add_file("gen/deep/a.md", THIRTY)
        self.add_file("b.md", passage("---\nderived_from: old.docx\n---\n", kind="frontmatter"), SIXTY)
        self.add_file("c.md", passage("---\ngenerated: false\n---\n", kind="frontmatter"))
        self.compare()
        paths = {f["detail"]["left_at"]["path"] for f in self.findings("unverifiable")}
        self.assertEqual(paths, {"gen/deep/a.md", "b.md"})

    def test_a_link_to_a_captured_file_suppresses_it(self):
        self.declare("a.md", "declared_derived")
        self.add_file("a.md", THIRTY)
        self.add_file("b.md", SIXTY)
        self.link(self.blob_of("a.md"), self.blob_of("b.md"), level="doc")
        self.compare()
        self.assertEqual(self.findings("unverifiable"), [])

    def test_a_link_to_a_file_that_is_gone_does_not_count(self):
        self.add_file("b.md", SIXTY)
        gone = self.blob_of("b.md")
        self.add_scan()
        self.declare("a.md", "declared_derived")
        self.add_file("a.md", THIRTY)
        self.link(self.blob_of("a.md"), gone, level="doc")
        self.compare()
        self.assertEqual(len(self.findings("unverifiable")), 1)


class RunTests(EstateCase):
    def test_no_scan(self):
        self.conn.execute("UPDATE scan SET finished_at = NULL")
        self.assertIsNone(self.compare()["scan_id"])

    def test_running_twice_changes_nothing(self):
        self.linked_pair(SIXTY, THIRTY)
        before = self.findings()
        first = self.compare()
        self.assertEqual(self.findings(), before)
        self.assertEqual(self.compare(), first)

    def test_identity_survives_a_new_scan_and_resolved_findings_go(self):
        self.linked_pair(SIXTY, THIRTY)
        [old] = self.findings()
        self.add_scan()
        self.add_file("wiki/payment.md", passage("New first line.\n"), SIXTY)
        self.add_file("specs/pay.md", THIRTY)
        self.compare()
        [new] = self.findings()
        self.assertEqual(new["finding_id"], old["finding_id"])
        self.assertEqual((new["scan_id"], new["detail"]["left_at"]["line"]), (2, 3))
        self.conn.execute("DELETE FROM link")
        self.compare()
        self.assertEqual(self.findings(), [])

    def test_bodies_without_extraction_are_counted(self):
        self.add_file("a.md", THIRTY)
        self.conn.execute("DELETE FROM atom_run")
        self.assertEqual(self.compare()["bodies_without_extraction"], 1)

    def test_scope_reader_prefers_the_nearest_statement(self):
        text = "Staging uses 5 s. In production the timeout is 30 s."
        place = SimpleNamespace(passage_kind="para", heading_path="QA", path="dev/a.md")
        atom = Atom("duration", "30 s", "30000", "ms", text.index("30 s"), text.index("30 s") + 4)
        self.assertEqual(compare.scope_of(text, atom, place), {"environment": ["prod"]})
