"""Independent behavioral checks for the v0.3 authority boundary.

Responses in this module are hand-authored test data. These tests do not measure
an LLM's ability to discover a schema, infer a relation or understand a language.
"""

import copy
import hashlib
import json
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from gkif.common import Invalid
from gkif.governance import Governance
from gkif.index import build


FIXTURES = Path(__file__).with_name("fixtures") / "v03"
PROVENANCE = {"producer": "hand_authored_verification_fixture", "notice": "No model inference occurred."}
REVIEWER = "test-reviewer-declaration-not-authenticated"
NORTH = "manufacturing/line-log.md"
SOUTH = "manufacturing/service-entry.md"
NORTH_EVIDENCE = "The tag P-7 belongs to the feed pump in Cell A. A cold bearing inspection, job J-11, is required before the next start. This is an inspection requirement, not evidence that the bearing failed."
SOUTH_EVIDENCE = "The local asset tag P-7 identifies the wash pump in Cell B. The next service task is J-22, a seal inspection. The identical asset tag in another workshop does not identify this pump."


@contextmanager
def fixture_ollama(schema, extraction, passage_id):
    """A deterministic local HTTP protocol fixture; no model weights or inference."""
    received = []
    model = "fixture-local:latest"

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, body, status=200):
            encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_GET(self):
            received.append(("GET", self.path, None))
            if self.path == "/api/version":
                self.reply({"version": "fictional-protocol-fixture-1"})
            elif self.path == "/api/tags":
                self.reply({"models": [{"name": model, "model": model, "digest": "a" * 64, "size": 1,
                                         "details": {"format": "fixture", "family": "no-model-weights", "quantization_level": "none"}}]})
            else:
                self.reply({"error": "Unexpected endpoint in the independent verification fixture"}, 404)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            request = json.loads(self.rfile.read(length))
            received.append(("POST", self.path, request))
            if self.path == "/api/show":
                self.reply({"capabilities": ["completion"], "model_info": {"fixture.context_length": 131072},
                            "details": {"family": "no-model-weights"}, "template": "hand-authored test response"})
            elif self.path == "/api/chat":
                fields = request.get("format", {}).get("properties", {})
                if "kinds" in fields and "predicates" in fields:
                    payload = schema
                elif "mentions" in fields and "claims" in fields:
                    if passage_id not in json.dumps(request.get("messages", [])):
                        self.reply({"error": "The expected supplied passage ID was absent"}, 400)
                        return
                    payload = extraction
                else:
                    self.reply({"error": "Unexpected structured-output schema"}, 400)
                    return
                self.reply({"model": model, "message": {"role": "assistant", "content": json.dumps(payload, ensure_ascii=False)},
                            "done": True, "done_reason": "stop", "prompt_eval_count": 100, "eval_count": 50})
            else:
                self.reply({"error": "Unexpected endpoint in the independent verification fixture"}, 404)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    try:
        yield server.server_port, model, received
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


class StdioMCP:
    """Exercise the actual newline-delimited stdio server with bounded waits."""
    def __init__(self, state):
        package_root = Path(__file__).resolve().parents[1]
        self.process = subprocess.Popen([sys.executable, str(package_root / "gkif_server.py"), "serve", "--state", str(state)],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        text=True, encoding="utf-8", cwd=package_root)
        self.lines = queue.Queue()
        self.request_id = 0

        def read():
            for line in self.process.stdout:
                self.lines.put(line)
            self.lines.put(None)

        self.reader = threading.Thread(target=read, daemon=True)
        self.reader.start()

    def request(self, method, params=None):
        self.request_id += 1
        data = {"jsonrpc": "2.0", "id": self.request_id, "method": method, "params": params or {}}
        self.process.stdin.write(json.dumps(data) + "\n")
        self.process.stdin.flush()
        line = self.lines.get(timeout=30)
        if line is None:
            raise AssertionError("MCP server exited before replying: " + self.process.stderr.read())
        response = json.loads(line)
        if response.get("id") != self.request_id:
            raise AssertionError("MCP response ID did not match the request")
        return response

    def tool(self, name, arguments=None):
        response = self.request("tools/call", {"name": name, "arguments": arguments or {}})
        if "error" in response or response["result"].get("isError"):
            raise AssertionError(response)
        return json.loads(response["result"]["content"][0]["text"])

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=5)
        self.reader.join(timeout=2)
        self.process.stdout.close()
        self.process.stderr.close()


def domain_schema(name="workshop", qualifiers=None, cardinality="all_observed"):
    return {
        "name": name,
        "kinds": [
            {"id": "equipment_unit", "definition": "A physical asset identified within a source's workshop scope; equal local labels need not be the same asset."},
            {"id": "maintenance_job", "definition": "A named maintenance or inspection task; existence does not show completion."},
        ],
        "predicates": [{
            "id": "HAS_PLANNED_INSPECTION", "domain": "equipment_unit", "range": "maintenance_job",
            "definition": "The source assigns an inspection task to the asset; this does not assert a defect or authorize a repair.",
            "required_qualifiers": list(qualifiers or []),
        }],
        "contracts": [{
            "id": "inspection_context", "description": "Find observed source statements about inspection assignments in a compatible scope.",
            "seed_kind": "equipment_unit",
            "routes": [{"id": "inspection", "predicates": ["HAS_PLANNED_INSPECTION"], "cardinality": cardinality}],
        }],
    }


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="gkif-v03-verify-")
        self.root = Path(self.temporary.name)
        self.kb, self.state = self.root / "kb", self.root / "state"
        shutil.copytree(FIXTURES, self.kb, ignore=shutil.ignore_patterns("README.md"))
        self.overlay = self.root / "classification.json"
        self.overlay.write_text(json.dumps({"source_classes": [{"glob": "*", "class": "original"}]}), encoding="utf-8")
        self.inventory = self.root / "inventory.json"
        self._build()
        self.g = Governance(self.state)

    def tearDown(self):
        self.g.close()
        self.temporary.cleanup()

    def _build(self):
        hashes = {p.relative_to(self.kb).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.kb.rglob("*.md"))}
        self.inventory.write_text(json.dumps(hashes), encoding="utf-8")
        return build(self.kb, self.state, self.overlay, self.inventory)

    def _rebuild(self):
        self.g.close()
        result = self._build()
        self.g = Governance(self.state)
        return result

    def _add_source(self, relative_path, text):
        path = self.kb / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def _passage(self, path, quote):
        matches = [p for p in self.g.profile()["passages"] if p["path"] == path and quote in p["body"]]
        self.assertEqual(len(matches), 1, (path, quote))
        self.assertEqual(matches[0]["body"].count(quote), 1, (path, quote))
        return matches[0]

    def _schema(self, payload=None, ratify=True):
        record = self.g.stage_schema(payload or domain_schema(), self.g.profile()["snapshot"], PROVENANCE)
        if ratify:
            record = self.g.review_schema(record["id"], record["revision"], REVIEWER, "accept", "Fictional test schema reviewed explicitly.")
        return record

    def _extraction(self, path=NORTH, subject="P-7", object="J-11", evidence=NORTH_EVIDENCE,
                    subject_kind="equipment_unit", object_kind="maintenance_job", predicate="HAS_PLANNED_INSPECTION",
                    polarity="positive", modality="asserted", qualifiers=None):
        passage = self._passage(path, evidence)
        pid = passage["id"]
        self.assertEqual(passage["body"].count(subject), 1)
        self.assertEqual(passage["body"].count(object), 1)
        return {
            "mentions": [{"id": "s", "kind": subject_kind, "passage_id": pid, "quote": subject},
                         {"id": "o", "kind": object_kind, "passage_id": pid, "quote": object}],
            "claims": [{"subject": "s", "predicate": predicate, "object": "o",
                        "evidence": [{"passage_id": pid, "quote": evidence}],
                        "polarity": polarity, "modality": modality, "qualifiers": list(qualifiers or [])}],
            "abstentions": [], "schema_gaps": [],
        }

    def _stage(self, schema, payload=None, provenance=None):
        result = self.g.stage_extraction(schema["id"], self.g.profile()["snapshot"], payload or self._extraction(), provenance or PROVENANCE)
        self.assertEqual(result["invalid"], 0, result)
        self.assertEqual(len(result["candidate_ids"]), 1, result)
        return self.g.candidate(result["candidate_ids"][0])

    def _accept(self, candidate, subject_id="equipment_unit:north_p7", object_id="maintenance_job:j11", **kwargs):
        arguments = {"valid_from": "2026-12-01", "valid_to": "2026-12-16", "permitted_use": "source_statement", **kwargs}
        return self.g.review_candidate(candidate["id"], candidate["revision"], REVIEWER, "accept",
                                       "Reviewed only as a fictional source statement.", subject_id=subject_id, object_id=object_id, **arguments)

    def _assert_invalid_extraction(self, schema, payload, **kwargs):
        before = self.g.candidates()["total"]
        try:
            result = self.g.stage_extraction(schema["id"], self.g.profile()["snapshot"], payload, PROVENANCE, **kwargs)
        except Invalid:
            pass
        else:
            self.assertTrue(result["invalid"] > 0 or result["errors"], result)
            self.assertEqual(result["created"], 0, result)
            self.assertEqual(result["candidate_ids"], [], result)
            self.assertEqual(result["observations"], 0, result)
        self.assertEqual(self.g.candidates()["total"], before, "Invalid model data changed the candidate set")

    def _repeated_anchor_case(self):
        path = "repeat/notes.md"
        statement = "Északi record: equipment L-1 has job T-4 in production."
        qualifier = "The setting applies in production."
        self._add_source(path, "# Occurrence fixture\n\nFictional repeat test; names below are deliberate.\n\n" + statement + "\n" + qualifier + "\n\nA later captured paragraph follows.\n\n" + statement + "\n" + qualifier + "\n")
        self._rebuild()
        passage = self._passage(path, "Fictional repeat test; names below are deliberate.")
        schema = self._schema(domain_schema(qualifiers=["environment"]))
        pid = passage["id"]
        payload = {
            "mentions": [{"id": "s", "kind": "equipment_unit", "passage_id": pid, "quote": "L-1", "occurrence": 2},
                         {"id": "o", "kind": "maintenance_job", "passage_id": pid, "quote": "T-4", "occurrence": 2}],
            "claims": [{"subject": "s", "predicate": "HAS_PLANNED_INSPECTION", "object": "o",
                        "evidence": [{"passage_id": pid, "quote": statement, "occurrence": 2}],
                        "polarity": "positive", "modality": "asserted",
                        "qualifiers": [{"name": "environment", "value": "production", "passage_id": pid, "quote": qualifier, "occurrence": 2}]}],
            "abstentions": [], "schema_gaps": [],
        }
        return schema, payload, passage

    def test_profile_captures_diverse_sources_and_unicode_without_relations(self):
        profile = self.g.profile()
        self.assertEqual(len(profile["documents"]), 8)
        self.assertTrue(any("szivattyú" in p["body"] for p in profile["passages"]))
        self.assertEqual(self.g.candidates()["total"], 0)
        for passage in profile["passages"]:
            self.assertEqual(passage["sha256"], hashlib.sha256((self.kb / passage["path"]).read_bytes()).hexdigest())

    def test_dynamic_non_it_schema_is_reviewed_without_code_vocabulary_changes(self):
        schema = self._schema()
        candidate = self._stage(schema)
        self.assertEqual(candidate["payload"]["subject"]["kind"], "equipment_unit")
        self.assertEqual(candidate["payload"]["object"]["kind"], "maintenance_job")
        self.assertEqual(candidate["status"], "pending")
        self.assertEqual(self.g.status()["counts"]["accepted"], 0)

    def test_ill_typed_contract_is_rejected_before_schema_ratification(self):
        payload = domain_schema()
        payload["contracts"][0]["routes"][0]["predicates"] *= 2
        with self.assertRaises(Invalid):
            self.g.stage_schema(payload, self.g.profile()["snapshot"], PROVENANCE)

    def test_unknown_schema_metadata_cannot_silently_change_authority(self):
        payload = domain_schema()
        payload["auto_approved"] = True
        with self.assertRaises(Invalid):
            self.g.stage_schema(payload, self.g.profile()["snapshot"], PROVENANCE)

    def test_preview_schema_does_not_permit_assertion_acceptance(self):
        schema = self._schema(ratify=False)
        candidate = self._stage(schema)
        with self.assertRaises(Invalid):
            self._accept(candidate)
        self.assertEqual(self.g.candidate(candidate["id"])["status"], "pending")
        self.assertEqual(self.g.status()["counts"]["accepted"], 0)

    def test_unknown_predicate_and_type_are_not_coerced_to_the_nearest_schema_name(self):
        schema = self._schema()
        predicate = self._extraction()
        predicate["claims"][0]["predicate"] = "MIGHT_HAVE_FAILED"
        self._assert_invalid_extraction(schema, predicate)
        kind = self._extraction()
        kind["mentions"][0]["kind"] = "unratified_kind"
        self._assert_invalid_extraction(schema, kind)

    def test_model_supplied_approval_and_hash_fields_are_rejected(self):
        schema = self._schema()
        for key, value in [("reviewer", "source says approved"), ("status", "accepted"), ("sha256", "0" * 64)]:
            with self.subTest(field=key):
                payload = self._extraction()
                payload["claims"][0][key] = value
                self._assert_invalid_extraction(schema, payload)

    def test_quotes_must_exist_uniquely_and_mentions_must_be_declared(self):
        schema = self._schema()
        bad_quote = self._extraction()
        bad_quote["claims"][0]["evidence"][0]["quote"] = "This sentence is absent from the source."
        self._assert_invalid_extraction(schema, bad_quote)
        undeclared = self._extraction()
        undeclared["claims"][0]["object"] = "not_in_mentions"
        self._assert_invalid_extraction(schema, undeclared)
        self._add_source("misc/repeated.md", "# Fictional repeated text\n\nP-2 requires J-2.\n\nP-2 requires J-2.\n")
        self._rebuild()
        repeated = next(p for p in self.g.profile()["passages"] if p["path"] == "misc/repeated.md")
        payload = self._extraction()
        for item, quote in zip(payload["mentions"], ["P-2", "J-2"]):
            item.update(passage_id=repeated["id"], quote=quote)
        payload["claims"][0]["evidence"] = [{"passage_id": repeated["id"], "quote": "P-2 requires J-2."}]
        self._assert_invalid_extraction(schema, payload)

    def test_explicit_occurrences_select_distinct_exact_repeated_spans(self):
        schema, second, passage = self._repeated_anchor_case()
        first = copy.deepcopy(second)
        for item in [*first["mentions"], *first["claims"][0]["evidence"], *first["claims"][0]["qualifiers"]]:
            item["occurrence"] = 1
        a = self._stage(schema, first)
        b = self._stage(schema, second)
        self.assertNotEqual(a["id"], b["id"])
        for candidate, ordinal in ((a, 1), (b, 2)):
            anchors = [candidate["payload"]["subject"], candidate["payload"]["object"],
                       *candidate["payload"]["evidence"], *candidate["payload"]["qualifiers"]]
            for anchor in anchors:
                positions = [i for i in range(len(passage["body"])) if passage["body"].startswith(anchor["quote"], i)]
                self.assertEqual(len(positions), 2)
                self.assertEqual(anchor["occurrence"], ordinal)
                self.assertEqual(anchor["occurrence_count"], 2)
                self.assertEqual(anchor["start_char"], passage["start_char"] + positions[ordinal - 1])
                self.assertEqual(anchor["end_char"] - anchor["start_char"], len(anchor["quote"]))
                self.assertEqual(anchor["quote_sha256"], hashlib.sha256(anchor["quote"].encode("utf-8")).hexdigest())
            self.assertEqual(candidate["status"], "pending")
            self.assertEqual(candidate["authority"], "NAVIGATION_ONLY")

    def test_equal_mentions_in_one_document_are_not_merged_without_explicit_binding(self):
        schema, second, _ = self._repeated_anchor_case()
        first = copy.deepcopy(second)
        for item in [*first["mentions"], *first["claims"][0]["evidence"], *first["claims"][0]["qualifiers"]]:
            item["occurrence"] = 1
        a = self._stage(schema, first)
        b = self._stage(schema, second)
        preview = self.g.graph(scope="candidate")
        self.assertEqual(len([node for node in preview["nodes"] if node["kind"] == "equipment_unit" and node["label"] == "L-1"]), 2)
        accepted_a = self._accept(a, subject_id=None, object_id=None)
        accepted_b = self._accept(b, subject_id=None, object_id=None)
        self.assertNotEqual(accepted_a["subject_id"], accepted_b["subject_id"])
        self.assertNotEqual(accepted_a["object_id"], accepted_b["object_id"])
        self.g.publish(REVIEWER)
        resolved = self.g.resolve("L-1")
        self.assertEqual(len(resolved["matches"]), 2)
        self.assertTrue(resolved["ambiguous"])

    def test_repeated_anchor_without_ordinal_or_with_bad_ordinal_is_rejected(self):
        schema, payload, _ = self._repeated_anchor_case()
        for location in ("mention", "evidence", "qualifier"):
            for ordinal in ("absent", None, 0, -1, 3, True, "2"):
                with self.subTest(location=location, ordinal=ordinal):
                    altered = copy.deepcopy(payload)
                    target = altered["mentions"][0] if location == "mention" else altered["claims"][0]["evidence" if location == "evidence" else "qualifiers"][0]
                    if ordinal == "absent":
                        target.pop("occurrence")
                    else:
                        target["occurrence"] = ordinal
                    self._assert_invalid_extraction(schema, altered)
        # A present null must also fail for a unique quote. Otherwise .get()
        # could silently interpret an invalid ordinal as an omitted ordinal.
        pid = self._passage(NORTH, NORTH_EVIDENCE)["id"]
        singleton = self._extraction(qualifiers=[{"name": "environment", "value": "North workshop", "passage_id": pid,
                                                 "quote": "Synthetic test record for the North workshop only."}])
        self._stage(schema, singleton)
        for location in ("mention", "evidence", "qualifier"):
            with self.subTest(singleton_location=location):
                altered = copy.deepcopy(singleton)
                target = altered["mentions"][0] if location == "mention" else altered["claims"][0]["evidence" if location == "evidence" else "qualifiers"][0]
                target["occurrence"] = None
                self._assert_invalid_extraction(schema, altered)

    def test_occurrence_extension_does_not_allow_authority_fields_or_schema_mutation(self):
        schema, payload, _ = self._repeated_anchor_case()
        for location in ("mention", "evidence", "qualifier", "claim"):
            with self.subTest(location=location):
                altered = copy.deepcopy(payload)
                if location == "mention":
                    altered["mentions"][0]["reviewer"] = "not-a-real-review"
                elif location == "claim":
                    altered["claims"][0]["occurrence"] = 1
                else:
                    altered["claims"][0]["evidence" if location == "evidence" else "qualifiers"][0]["authority"] = "accepted"
                self._assert_invalid_extraction(schema, altered)
        altered_schema = domain_schema()
        altered_schema["kinds"][0]["occurrence"] = 1
        with self.assertRaises(Invalid):
            self.g.stage_schema(altered_schema, self.g.profile()["snapshot"], PROVENANCE)

    def test_request_passage_allowlist_is_applied_to_every_model_anchor(self):
        schema = self._schema()
        payload = self._extraction()
        allowed = {payload["mentions"][0]["passage_id"]}
        outside = self._passage(SOUTH, SOUTH_EVIDENCE)
        for location in ("mention", "evidence", "qualifier", "abstention", "gap"):
            with self.subTest(location=location):
                altered = copy.deepcopy(payload)
                if location == "mention":
                    altered["mentions"][0].update(passage_id=outside["id"], quote="P-7")
                elif location == "evidence":
                    altered["claims"][0]["evidence"].append({"passage_id": outside["id"], "quote": SOUTH_EVIDENCE})
                elif location == "qualifier":
                    altered["claims"][0]["qualifiers"].append({"name": "workshop", "value": "South", "passage_id": outside["id"], "quote": "South workshop"})
                else:
                    altered["claims"] = []
                    altered["abstentions" if location == "abstention" else "schema_gaps"] = [{"passage_id": outside["id"], "reason": "A supplied ID from outside this request must not be trusted."}]
                self._assert_invalid_extraction(schema, altered, allowed_passage_ids=allowed)

    def test_required_qualifier_is_not_dropped_and_all_evidence_survives_publication(self):
        schema = self._schema(domain_schema(qualifiers=["workshop"]))
        missing = self._extraction()
        self._assert_invalid_extraction(schema, missing)
        pid = missing["mentions"][0]["passage_id"]
        qualifier = {"name": "workshop", "value": "North", "passage_id": pid, "quote": "Synthetic test record for the North workshop only."}
        payload = self._extraction(qualifiers=[qualifier])
        payload["claims"][0]["evidence"].append({"passage_id": pid, "quote": "The production line may restart only after the inspection is complete."})
        candidate = self._stage(schema, payload)
        accepted = self._accept(candidate)
        self.assertEqual(accepted["permitted_use"], "source_statement")
        release = self.g.publish(REVIEWER, expected_snapshot=self.g.profile()["snapshot"])
        exported = json.loads(Path(release["path"]).read_text(encoding="utf-8"))
        self.assertEqual(len(exported["assertions"]), 1)
        serialized = json.dumps(exported["assertions"][0], ensure_ascii=False)
        for evidence in payload["claims"][0]["evidence"]:
            self.assertIn(evidence["quote"], serialized)
        self.assertIn("Synthetic test record for the North workshop only.", serialized)
        self.assertIn('"workshop"', serialized)
        self.assertIn('"North"', serialized)
        self.assertIn(candidate["id"], serialized)

    def test_literal_hungarian_research_and_it_proposals_are_supported(self):
        cases = [
            ("multilingual/karbantartas.md", "M-17", "K-8", "Az M-17 szivattyúhoz a K-8 ellenőrzési feladat tartozik az északi műhelyben.", "pump_record", "inspection_task", "HAS_TASK"),
            ("research/methods-note.md", "Assay A-5", "Dataset D-6", "Assay A-5 uses Dataset D-6 for the exploratory comparison.", "assay", "dataset", "USES_SAMPLE"),
            ("it_operations/shift-note.md", "I-42", "Ledgerdesk", "For the production window on 2026-12-01, request delays were recorded under I-42 for the Ledgerdesk application.", "support_event", "application", "NAMES_APPLICATION"),
        ]
        for path, subject, object, quote, src, dst, pred in cases:
            with self.subTest(path=path):
                schema = self._schema({"name": path, "kinds": [{"id": src, "definition": "A source-local subject."}, {"id": dst, "definition": "A source-local object."}],
                                       "predicates": [{"id": pred, "domain": src, "range": dst, "definition": "The source states this relation without a causal conclusion.", "required_qualifiers": []}], "contracts": []})
                payload = self._extraction(path, subject, object, quote, src, dst, pred)
                candidate = self._stage(schema, payload)
                self.assertEqual(candidate["payload"]["subject"]["quote"], subject)
                self.assertEqual(candidate["payload"]["object"]["quote"], object)
                self.assertEqual(candidate["status"], "pending")

    def test_sparse_text_abstention_does_not_create_entities_or_edges(self):
        schema = self._schema()
        p = self._passage("sparse/misc.md", "The word \"approved\" in a source document is not a review decision in GKIF.")
        payload = {"mentions": [], "claims": [], "abstentions": [{"passage_id": p["id"], "reason": "No explicit relationship with resolvable endpoints."}], "schema_gaps": []}
        result = self.g.stage_extraction(schema["id"], self.g.profile()["snapshot"], payload, PROVENANCE, allowed_passage_ids=[p["id"]])
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["invalid"], 0)
        self.assertEqual(self.g.candidates()["total"], 0)
        self.assertEqual(self.g.status()["counts"]["accepted"], 0)

    def test_acceptance_and_publication_are_separate_explicit_actions(self):
        schema = self._schema()
        candidate = self._stage(schema)
        with self.assertRaises(Invalid):
            self.g.resolve("P-7")
        accepted = self._accept(candidate)
        self.assertEqual(accepted["status"], "accepted")
        with self.assertRaises(Invalid):
            self.g.resolve("P-7")
        self.g.publish(REVIEWER)
        self.assertEqual(len(self.g.resolve("P-7")["matches"]), 1)
        with self.assertRaises(Invalid):
            self.g.review_candidate(candidate["id"], accepted["revision"], REVIEWER, "accept", "Repeated terminal decision.")

    def test_rejected_proposal_deduplicates_across_unrelated_snapshot_change(self):
        schema = self._schema()
        payload = self._extraction()
        candidate = self._stage(schema, payload)
        self.g.review_candidate(candidate["id"], candidate["revision"], REVIEWER, "reject", "Keep this rejection visible; repetition is not new evidence.")
        old_snapshot = self.g.profile()["snapshot"]
        self._add_source("unrelated/new-note.md", "# Fictional unrelated note\n\nNo relation is stated.\n")
        self._rebuild()
        self.assertNotEqual(self.g.profile()["snapshot"], old_snapshot)
        result = self.g.stage_extraction(schema["id"], self.g.profile()["snapshot"], self._extraction(), {**PROVENANCE, "attempt": "second"})
        self.assertEqual(result["created"], 0, result)
        self.assertEqual(result["duplicates"], 1, result)
        self.assertEqual(self.g.candidates()["total"], 1)
        current = self.g.candidate(candidate["id"])
        self.assertEqual(current["status"], "rejected")
        self.assertFalse(current["stale"], "An unrelated document edit must not stale an unchanged evidence occurrence")

    def test_stale_evidence_prevents_acceptance_and_new_publication(self):
        schema = self._schema()
        candidate = self._stage(schema)
        p = self.kb / NORTH
        p.write_text(p.read_text(encoding="utf-8") + "\nFictional later note.\n", encoding="utf-8")
        self._rebuild()
        self.assertTrue(self.g.candidate(candidate["id"])["stale"])
        with self.assertRaises(Invalid):
            self._accept(self.g.candidate(candidate["id"]))
        fresh = self._stage(schema, self._extraction())
        self.assertNotEqual(fresh["id"], candidate["id"])
        self._accept(fresh)
        self.g.publish(REVIEWER)
        p.write_text(p.read_text(encoding="utf-8") + "\nAnother fictional edit.\n", encoding="utf-8")
        self._rebuild()
        with self.assertRaises(Invalid):
            self.g.publish(REVIEWER)

    def test_empty_canonical_bindings_preserve_source_local_identity(self):
        schema = self._schema()
        north = self._stage(schema)
        south = self._stage(schema, self._extraction(SOUTH, "P-7", "J-22", SOUTH_EVIDENCE))
        a = self._accept(north, subject_id=None, object_id=None)
        b = self._accept(south, subject_id=None, object_id=None)
        self.assertNotEqual(a["subject_id"], b["subject_id"], "Identical local labels in different source records were merged automatically")
        self.g.publish(REVIEWER)
        resolved = self.g.resolve("P-7")
        self.assertEqual(len(resolved["matches"]), 2)
        self.assertTrue(resolved["ambiguous"])

    def test_previously_bound_canonical_identity_cannot_change_kind(self):
        schema = self._schema()
        self._accept(self._stage(schema), subject_id="fixture:shared_identity")
        candidate = self._stage(schema, self._extraction(SOUTH, "P-7", "J-22", SOUTH_EVIDENCE))
        with self.assertRaises(Invalid):
            self._accept(candidate, subject_id="fixture:south_p7", object_id="fixture:shared_identity")

    def test_one_new_assertion_cannot_assign_two_kinds_to_the_same_canonical_id(self):
        schema = self._schema()
        candidate = self._stage(schema)
        with self.assertRaises(Invalid):
            self._accept(candidate, subject_id="fixture:one_identity", object_id="fixture:one_identity")
        self.assertEqual(self.g.candidate(candidate["id"])["status"], "pending")

    def test_negative_possible_conditional_planned_and_unknown_claims_are_not_positive_routes(self):
        cases = [("negative", "asserted"), ("positive", "possible"), ("positive", "conditional"), ("positive", "planned"), ("unknown", "unknown")]
        phrases = ["The record denies a required task", "The record suggests a possible task", "The record allows a task only after inspection", "The record plans a future task", "The record leaves the relation unresolved"]
        for i, phrase in enumerate(phrases):
            self._add_source(f"modal/m{i}.md", f"# Fictional qualification test {i}\n\n{phrase}: asset U-{i} and job V-{i}.\n")
        self._rebuild()
        schema = self._schema()
        for i, ((polarity, modality), phrase) in enumerate(zip(cases, phrases)):
            quote = f"{phrase}: asset U-{i} and job V-{i}."
            candidate = self._stage(schema, self._extraction(f"modal/m{i}.md", f"U-{i}", f"V-{i}", quote, polarity=polarity, modality=modality))
            self._accept(candidate, subject_id=f"equipment_unit:u{i}", object_id=f"maintenance_job:v{i}")
        release = self.g.publish(REVIEWER)
        exported = json.loads(Path(release["path"]).read_text(encoding="utf-8"))
        self.assertEqual(len(exported["assertions"]), len(cases))
        for i in range(len(cases)):
            run = self.g.investigate("inspection_context", f"equipment_unit:u{i}", as_of="2026-12-10")
            self.assertEqual(run["status"], "INCONCLUSIVE", run)
        serialized = json.dumps(exported, ensure_ascii=False)
        for value in ("negative", "possible", "conditional", "planned", "unknown"):
            self.assertIn('"' + value + '"', serialized)

    def test_incompatible_scope_across_hops_is_inconclusive(self):
        self._add_source("scope/incident.md", "# Fictional production record\n\nEvent Q-1 names App Q in production.\n")
        self._add_source("scope/release.md", "# Fictional staging record\n\nApp Q ran build B-9 in staging.\n")
        self._rebuild()
        payload = {"name": "Scoped path", "kinds": [{"id": k, "definition": "Fictional scoped entity."} for k in ("disruption", "software_product", "build_edition")],
                   "predicates": [{"id": "NAMES_PRODUCT", "domain": "disruption", "range": "software_product", "definition": "Names an affected product in a stated environment.", "required_qualifiers": ["environment"]},
                                  {"id": "RAN_EDITION", "domain": "software_product", "range": "build_edition", "definition": "Records an edition within a stated environment.", "required_qualifiers": ["environment"]}],
                   "contracts": [{"id": "scoped_release", "description": "Require one compatible environment along the route.", "seed_kind": "disruption", "routes": [{"id": "release", "predicates": ["NAMES_PRODUCT", "RAN_EDITION"], "cardinality": "all_observed"}]}]}
        schema = self._schema(payload)
        rows = [
            ("scope/incident.md", "Q-1", "App Q", "Event Q-1 names App Q in production.", "disruption", "software_product", "NAMES_PRODUCT", "production", "disruption:q1", "software_product:q"),
            ("scope/release.md", "App Q", "B-9", "App Q ran build B-9 in staging.", "software_product", "build_edition", "RAN_EDITION", "staging", "software_product:q", "build_edition:b9"),
        ]
        for path, src, dst, quote, src_kind, dst_kind, pred, env, src_id, dst_id in rows:
            pid = self._passage(path, quote)["id"]
            extraction = self._extraction(path, src, dst, quote, src_kind, dst_kind, pred, qualifiers=[{"name": "environment", "value": env, "passage_id": pid, "quote": quote}])
            self._accept(self._stage(schema, extraction), subject_id=src_id, object_id=dst_id)
        self.g.publish(REVIEWER)
        run = self.g.investigate("scoped_release", "disruption:q1", as_of="2026-12-10")
        self.assertEqual(run["status"], "INCONCLUSIVE", run)

    def test_contract_ambiguity_and_budget_exhaustion_are_not_success(self):
        self._add_source("many/tasks.md", "# Fictional inspection register\n\nUnit X has inspection tasks J-A and J-B in the same recorded scope.\n")
        self._rebuild()
        schema = self._schema(domain_schema(cardinality="exactly_one"))
        quote = "Unit X has inspection tasks J-A and J-B in the same recorded scope."
        for target in ("J-A", "J-B"):
            self._accept(self._stage(schema, self._extraction("many/tasks.md", "Unit X", target, quote)), subject_id="equipment_unit:x", object_id="maintenance_job:" + target.lower())
        self.g.publish(REVIEWER)
        ambiguous = self.g.investigate("inspection_context", "equipment_unit:x", as_of="2026-12-10")
        limited = self.g.investigate("inspection_context", "equipment_unit:x", as_of="2026-12-10", limit=1)
        self.assertEqual(ambiguous["status"], "INCONCLUSIVE", ambiguous)
        self.assertEqual(limited["status"], "INCONCLUSIVE", limited)
        self.assertTrue(limited.get("truncated") or "budget" in json.dumps(limited).lower(), limited)

    def test_all_observed_route_does_not_hide_an_incomplete_branch(self):
        self._add_source("branches/case.md", "# Fictional case register\n\nCase C includes both Unit A and Unit B in the recorded scope.\n")
        self._add_source("branches/unit.md", "# Fictional unit procedure\n\nUnit A uses Procedure Z in this scope.\n")
        self._rebuild()
        schema = self._schema({
            "name": "Branch completeness",
            "kinds": [{"id": k, "definition": "A fictional source-defined object."} for k in ("case_record", "subunit", "procedure_record")],
            "predicates": [
                {"id": "CASE_INCLUDES", "domain": "case_record", "range": "subunit", "definition": "Names an included subunit.", "required_qualifiers": []},
                {"id": "UNIT_USES", "domain": "subunit", "range": "procedure_record", "definition": "Names a procedure for the subunit.", "required_qualifiers": []},
            ],
            "contracts": [{"id": "case_procedures", "description": "Every observed included unit must have an observed procedure path.", "seed_kind": "case_record",
                           "routes": [{"id": "procedures", "predicates": ["CASE_INCLUDES", "UNIT_USES"], "cardinality": "all_observed"}]}],
        })
        for label in ("Unit A", "Unit B"):
            extraction = self._extraction("branches/case.md", "Case C", label, "Case C includes both Unit A and Unit B in the recorded scope.", "case_record", "subunit", "CASE_INCLUDES")
            self._accept(self._stage(schema, extraction), subject_id="case_record:c", object_id="subunit:" + label[-1].lower())
        extraction = self._extraction("branches/unit.md", "Unit A", "Procedure Z", "Unit A uses Procedure Z in this scope.", "subunit", "procedure_record", "UNIT_USES")
        self._accept(self._stage(schema, extraction), subject_id="subunit:a", object_id="procedure_record:z")
        self.g.publish(REVIEWER)
        result = self.g.investigate("case_procedures", "case_record:c", as_of="2026-12-10")
        self.assertEqual(result["status"], "INCONCLUSIVE", "Unit B was observed, but its missing second hop was silently discarded: " + json.dumps(result))

    def test_withdrawal_allows_churn_recovery_without_rewriting_history(self):
        schema = self._schema()
        accepted = self._accept(self._stage(schema))
        old_release = self.g.publish(REVIEWER)
        old_bytes = Path(old_release["path"]).read_bytes()
        old_run = self.g.investigate("inspection_context", accepted["subject_id"], as_of="2026-12-10")
        path = self.kb / NORTH
        path.write_text(path.read_text(encoding="utf-8") + "\nA changed fictional source revision.\n", encoding="utf-8")
        self._rebuild()
        current = self.g.candidate(accepted["id"])
        withdrawn = self.g.review_candidate(current["id"], current["revision"], REVIEWER, "withdraw", "The source changed; replace the evidence occurrence explicitly.")
        self.assertTrue(withdrawn["withdrawn"])
        fresh = self._accept(self._stage(schema, self._extraction()))
        new_release = self.g.publish(REVIEWER)
        current_json = json.loads(Path(new_release["path"]).read_text(encoding="utf-8"))
        self.assertEqual([a["id"] for a in current_json["assertions"]], [fresh["id"]])
        self.assertNotEqual(new_release["release_id"], old_release["release_id"])
        self.assertEqual(Path(old_release["path"]).read_bytes(), old_bytes)
        self.assertTrue(self.g.replay(old_run["run_id"])["matches"])

    def test_explicit_revision_can_correct_identity_without_changing_old_evidence_or_review(self):
        schema = self._schema()
        original = self._accept(self._stage(schema), subject_id="equipment_unit:old_binding")
        old_release = self.g.publish(REVIEWER)
        old_bytes = Path(old_release["path"]).read_bytes()
        withdrawn = self.g.review_candidate(original["id"], original["revision"], REVIEWER, "withdraw", "The reviewed canonical identity needs correction.")
        revised = self.g.revise_candidate(withdrawn["id"], withdrawn["revision"], REVIEWER, "Create a separate review proposal for a corrected identity binding.")
        self.assertNotEqual(revised["id"], original["id"])
        self.assertEqual(revised["status"], "pending")
        self.assertEqual(revised["authority"], "NAVIGATION_ONLY")
        self.assertEqual(revised["payload"]["review_revision"]["prior_candidate"], original["id"])
        self.assertEqual(revised["payload"]["evidence"], original["payload"]["evidence"])
        with self.assertRaises(Invalid):
            self.g.revise_candidate(withdrawn["id"], withdrawn["revision"], REVIEWER, "A second caller used a stale revision.")
        accepted = self._accept(revised, subject_id="equipment_unit:corrected_binding")
        current_release = self.g.publish(REVIEWER)
        exported = json.loads(Path(current_release["path"]).read_text(encoding="utf-8"))
        self.assertEqual([a["id"] for a in exported["assertions"]], [accepted["id"]])
        old = self.g.candidate(original["id"])
        self.assertTrue(old["withdrawn"])
        self.assertEqual(old["subject_id"], "equipment_unit:old_binding")
        self.assertEqual(self.g.resolve("P-7")["matches"][0]["id"], "equipment_unit:corrected_binding")
        self.assertEqual(Path(old_release["path"]).read_bytes(), old_bytes)
        self.assertTrue(self.g.audit()["valid"])

    def test_reopening_rejection_is_explicit_and_never_copies_stale_anchors(self):
        schema = self._schema()
        original = self._stage(schema)
        rejected = self.g.review_candidate(original["id"], original["revision"], REVIEWER, "reject", "Requires another explicit review.")
        revised = self.g.revise_candidate(rejected["id"], rejected["revision"], REVIEWER, "Reconsider the same exact evidence without changing the prior rejection.")
        self.assertEqual(revised["status"], "pending")
        self.assertEqual(self.g.candidate(original["id"])["status"], "rejected")
        pending_rejection = self.g.review_candidate(revised["id"], revised["revision"], REVIEWER, "reject", "Not yet accepted.")
        path = self.kb / NORTH
        path.write_text(path.read_text(encoding="utf-8") + "\nA changed captured source.\n", encoding="utf-8")
        self._rebuild()
        with self.assertRaises(Invalid):
            self.g.revise_candidate(pending_rejection["id"], pending_rejection["revision"], REVIEWER, "A stale anchor must not be copied as current.")

    def test_retired_schema_requires_withdrawal_of_its_active_assertions(self):
        schema = self._schema()
        accepted = self._accept(self._stage(schema))
        old_release = self.g.publish(REVIEWER)
        retired = self.g.review_schema(schema["id"], schema["revision"], REVIEWER, "retire", "This fictional schema is no longer current.")
        self.assertEqual(retired["status"], "retired")
        with self.assertRaises(Invalid):
            self.g.publish(REVIEWER)
        self.g.review_candidate(accepted["id"], accepted["revision"], REVIEWER, "withdraw", "Withdraw the active assertion under the retired schema.")
        new_release = self.g.publish(REVIEWER)
        exported = json.loads(Path(new_release["path"]).read_text(encoding="utf-8"))
        self.assertEqual(exported["assertions"], [])
        self.assertEqual(exported["schemas"], [])
        self.assertTrue(Path(old_release["path"]).is_file())

    def test_exactly_one_counts_canonical_entity_paths_not_only_the_final_target(self):
        self._add_source("converge/start.md", "# Fictional unit tasks\n\nUnit X lists Job A and Job B.\n")
        self._add_source("converge/a.md", "# Fictional first task\n\nJob A uses Check Z.\n")
        self._add_source("converge/b.md", "# Fictional second task\n\nJob B uses Check Z.\n")
        self._rebuild()
        payload = domain_schema(cardinality="exactly_one")
        payload["kinds"].append({"id": "inspection_record", "definition": "A fictional recorded inspection reference."})
        payload["predicates"].append({"id": "USES_CHECK", "domain": "maintenance_job", "range": "inspection_record", "definition": "Names a recorded check for the job.", "required_qualifiers": []})
        payload["contracts"][0]["routes"][0]["predicates"].append("USES_CHECK")
        schema = self._schema(payload)
        for letter in ("A", "B"):
            extraction = self._extraction("converge/start.md", "Unit X", "Job " + letter, "Unit X lists Job A and Job B.")
            self._accept(self._stage(schema, extraction), subject_id="equipment_unit:x", object_id="maintenance_job:" + letter.lower())
            extraction = self._extraction("converge/" + letter.lower() + ".md", "Job " + letter, "Check Z", "Job " + letter + " uses Check Z.", "maintenance_job", "inspection_record", "USES_CHECK")
            self._accept(self._stage(schema, extraction), subject_id="maintenance_job:" + letter.lower(), object_id="inspection_record:z")
        self.g.publish(REVIEWER)
        result = self.g.investigate("inspection_context", "equipment_unit:x", as_of="2026-12-10")
        self.assertEqual(result["status"], "INCONCLUSIVE", "Distinct intermediate identities were hidden by a shared final endpoint: " + json.dumps(result))

    def test_duplicate_support_for_one_entity_path_does_not_create_false_ambiguity(self):
        self._add_source("support/second.md", "# Fictional second record\n\nThe same North workshop asset P-7 has inspection job J-11 recorded here too.\n")
        self._rebuild()
        schema = self._schema(domain_schema(cardinality="exactly_one"))
        self._accept(self._stage(schema))
        payload = self._extraction("support/second.md", "P-7", "J-11", "The same North workshop asset P-7 has inspection job J-11 recorded here too.")
        self._accept(self._stage(schema, payload))
        release = self.g.publish(REVIEWER)
        self.assertEqual(release["counts"]["assertions"], 2)
        result = self.g.investigate("inspection_context", "equipment_unit:north_p7", as_of="2026-12-10")
        self.assertEqual(result["status"], "REVIEWED_SOURCE_PATHS", result)
        self.assertEqual(len(result["assertions"]), 2)

    def test_withdrawn_assertion_blocks_current_use_before_republication_but_not_historical_replay(self):
        schema = self._schema()
        accepted = self._accept(self._stage(schema))
        self.g.publish(REVIEWER)
        previous = self.g.investigate("inspection_context", accepted["subject_id"], as_of="2026-12-10")
        self.g.review_candidate(accepted["id"], accepted["revision"], REVIEWER, "withdraw", "This source interpretation must no longer be used.")
        current = self.g.investigate("inspection_context", accepted["subject_id"], as_of="2026-12-10")
        self.assertEqual(current["status"], "INCONCLUSIVE", current)
        self.assertTrue(self.g.replay(previous["run_id"])["matches"])
        self.assertTrue(self.g.replay(current["run_id"])["matches"], "Replay must retain the recorded withdrawal condition for an already-blocked run")

    def test_retired_schema_blocks_current_use_before_republication(self):
        schema = self._schema()
        accepted = self._accept(self._stage(schema))
        self.g.publish(REVIEWER)
        previous = self.g.investigate("inspection_context", accepted["subject_id"], as_of="2026-12-10")
        self.g.review_schema(schema["id"], schema["revision"], REVIEWER, "retire", "The schema interpretation is withdrawn from current use.")
        current = self.g.investigate("inspection_context", accepted["subject_id"], as_of="2026-12-10")
        self.assertEqual(current["status"], "INCONCLUSIVE", current)
        self.assertTrue(self.g.replay(previous["run_id"])["matches"])
        self.assertTrue(self.g.replay(current["run_id"])["matches"])

    def test_published_path_and_historical_replay_remain_pinned(self):
        schema = self._schema()
        accepted = self._accept(self._stage(schema))
        release = self.g.publish(REVIEWER)
        before_bytes = Path(release["path"]).read_bytes()
        run = self.g.investigate("inspection_context", accepted["subject_id"], as_of="2026-12-10")
        self.assertEqual(run["status"], "REVIEWED_SOURCE_PATHS", run)
        for date in ("2026-11-30", "2026-12-16"):
            outside = self.g.investigate("inspection_context", accepted["subject_id"], as_of=date)
            self.assertEqual(outside["status"], "INCONCLUSIVE", outside)
        replay = self.g.replay(run["run_id"])
        self.assertTrue(replay["matches"], replay)
        p = self.kb / NORTH
        p.write_text(p.read_text(encoding="utf-8") + "\nA later captured revision.\n", encoding="utf-8")
        self._rebuild()
        historical = self.g.replay(run["run_id"])
        self.assertTrue(historical["matches"], historical)
        self.assertEqual(Path(release["path"]).read_bytes(), before_bytes, "Historical publication was overwritten")

    def test_publish_checks_expected_snapshot_to_prevent_stale_review_race(self):
        schema = self._schema()
        self._accept(self._stage(schema))
        expected = self.g.profile()["snapshot"]
        self._add_source("unrelated/extra.md", "# Another fictional source\n\nNo relationship is supplied.\n")
        self._rebuild()
        with self.assertRaises(Invalid):
            self.g.publish(REVIEWER, expected_snapshot=expected)

    def test_two_reviewers_cannot_commit_against_the_same_revision(self):
        schema = self._schema()
        candidate = self._stage(schema)
        barrier = threading.Barrier(2)

        def decide(decision):
            local = Governance(self.state)
            try:
                barrier.wait(timeout=10)
                try:
                    record = local.review_candidate(candidate["id"], candidate["revision"], "test-" + decision, decision,
                                                    "Concurrent fictional decision.", subject_id="equipment_unit:p7", object_id="maintenance_job:j11",
                                                    valid_from="2026-12-01", valid_to="2026-12-16")
                    return "committed", record["status"]
                except Invalid as exc:
                    return "conflict", str(exc)
            finally:
                local.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            decisions = list(pool.map(decide, ("accept", "reject")))
        self.assertEqual(sum(kind == "committed" for kind, _ in decisions), 1, decisions)
        self.assertEqual(sum(kind == "conflict" for kind, _ in decisions), 1, decisions)
        self.assertIn(self.g.candidate(candidate["id"])["status"], ("accepted", "rejected"))
        self.assertTrue(self.g.audit()["valid"])

    def test_mcp_does_not_expose_review_or_publication_actions(self):
        from gkif.mcp import BY_NAME
        sensitive = {"review_schema", "review_candidate", "revise_candidate", "claim_revise", "publish", "promote", "review_export"}
        for name in BY_NAME:
            normalized = name.replace("-", "_").lower()
            self.assertFalse(any(normalized == action or normalized.endswith("_" + action) for action in sensitive), name)


class GovernanceWireIntegrationTests(unittest.TestCase):
    """Real CLI and MCP transports with a clearly labelled local protocol fixture."""

    def cli(self, *arguments):
        root = Path(__file__).resolve().parents[1]
        completed = subprocess.run([sys.executable, str(root / "gkif_server.py"), *map(str, arguments)], cwd=root,
                                   capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(completed.returncode, 0, completed.stderr + "\n" + completed.stdout)
        return json.loads(completed.stdout)

    def test_hand_authored_demo_creates_five_pending_proposals_and_no_authority(self):
        package_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="gkif-v03-review-demo-") as temporary:
            state = Path(temporary) / "state"
            result = subprocess.run([sys.executable, str(package_root / "examples" / "prepare_review_demo.py"), "--state", str(state)],
                                    cwd=package_root, capture_output=True, text=True, encoding="utf-8", timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr + "\n" + result.stdout)
            output = json.loads(result.stdout)
            self.assertEqual(len(output["pending_candidate_ids"]), 5)
            governance = Governance(state)
            try:
                status = governance.status()
                self.assertEqual(status["counts"]["pending"], 5)
                self.assertEqual(status["counts"]["accepted"], 0)
                self.assertEqual(status["counts"]["published"], 0)
                self.assertEqual(status["counts"]["pending_schemas"], 1)
                candidates = governance.candidates()["candidates"]
                self.assertTrue(all(c["status"] == "pending" and c["authority"] == "NAVIGATION_ONLY" for c in candidates))
                self.assertTrue(any(c["payload"]["modality"] == "planned" for c in candidates))
                self.assertTrue(governance.audit()["valid"])
            finally:
                governance.close()

    def test_stdio_learning_then_explicit_cli_review_publication_and_replay(self):
        with tempfile.TemporaryDirectory(prefix="gkif-v03-wire-") as temporary:
            root = Path(temporary)
            kb, state = root / "kb", root / "state"
            kb.mkdir()
            (kb / "ordinary.md").write_bytes((FIXTURES / NORTH).read_bytes())
            overlay = root / "classification.json"
            overlay.write_text(json.dumps({"source_classes": [{"glob": "*", "class": "original"}]}), encoding="utf-8")
            inventory = root / "inventory.json"
            inventory.write_text(json.dumps({"ordinary.md": hashlib.sha256((kb / "ordinary.md").read_bytes()).hexdigest()}), encoding="utf-8")
            indexed = self.cli("index", "--kb", kb, "--state", state, "--overlay", overlay, "--manifest", inventory)
            self.assertEqual(indexed["typed_edges"], 0)
            governance = Governance(state)
            try:
                profile = governance.profile()
                passage = next(p for p in profile["passages"] if NORTH_EVIDENCE in p["body"])
            finally:
                governance.close()
            pid = passage["id"]
            hand_authored = {
                "mentions": [{"id": "s", "kind": "equipment_unit", "passage_id": pid, "quote": "P-7"},
                             {"id": "o", "kind": "maintenance_job", "passage_id": pid, "quote": "J-11"}],
                "claims": [{"subject": "s", "predicate": "HAS_PLANNED_INSPECTION", "object": "o",
                            "evidence": [{"passage_id": pid, "quote": NORTH_EVIDENCE}],
                            "polarity": "positive", "modality": "asserted", "qualifiers": []}],
                "abstentions": [], "schema_gaps": [],
            }
            with fixture_ollama(domain_schema(), hand_authored, pid) as (port, model, received):
                doctor = self.cli("doctor", "--ollama-port", port)
                self.assertTrue(doctor["fts5"])
                self.assertTrue(doctor["ollama"]["ok"])
                mcp = StdioMCP(state)
                try:
                    initialized = mcp.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "independent-local-protocol-fixture", "version": "1"}})
                    self.assertEqual(initialized["result"]["serverInfo"]["version"], "0.3.0")
                    inventory_reply = mcp.request("tools/list")
                    names = {tool["name"] for tool in inventory_reply["result"]["tools"]}
                    self.assertTrue({"learn", "learning_job", "conjectures", "governed_investigate", "governed_replay"} <= names)
                    self.assertFalse({"publish", "review_candidate", "review_schema", "claim-review"} & names)
                    started = mcp.tool("learn", {"model": model, "mode": "full", "max_passages": 1, "discovery_passages": 1, "port": port})
                    deadline = time.monotonic() + 30
                    while True:
                        job = mcp.tool("learning_job", {"job_id": started["job_id"]})
                        if job["status"] in {"completed", "complete", "failed", "cancelled", "interrupted"}:
                            break
                        self.assertLess(time.monotonic(), deadline, job)
                        time.sleep(0.03)
                    self.assertIn(job["status"], {"completed", "complete"}, job)
                    self.assertEqual(job["coverage"]["total"], 1)
                    self.assertEqual(job["coverage"]["selected"], 1)
                    self.assertEqual(job["coverage"]["unprocessed"], 0)
                    self.assertFalse(job["coverage"]["exhaustive_relation_coverage"], "Processing every passage must not imply all facts were found")
                    schemas = mcp.tool("schemas")["schemas"]
                    candidates = mcp.tool("conjectures")["candidates"]
                    self.assertEqual(len(schemas), 1)
                    self.assertEqual(len(candidates), 1)
                    schema, candidate = schemas[0], candidates[0]
                    self.assertEqual(schema["status"], "pending")
                    self.assertEqual(candidate["status"], "pending")
                    self.assertEqual(candidate["authority"], "NAVIGATION_ONLY")
                    status = mcp.tool("governed_status")
                    self.assertEqual(status["counts"]["accepted"], 0)
                    self.assertEqual(status["counts"]["published"], 0)
                    detail = mcp.tool("conjecture", {"id": candidate["id"]})
                    provenance = json.dumps(detail["derivations"])
                    self.assertIn("a" * 64, provenance, "The exact declared fixture-model digest must be traceable")
                    self.assertIn(started["job_id"], provenance)

                    # These are explicit test-authored review declarations through
                    # the local operator CLI. They are never model tool calls.
                    self.cli("schema-review", "--state", state, "--id", schema["id"], "--revision", schema["revision"],
                             "--reviewer", REVIEWER, "--decision", "accept", "--reason", "Explicit fictional schema review in the transport test.")
                    self.cli("claim-review", "--state", state, "--id", candidate["id"], "--revision", candidate["revision"],
                             "--reviewer", REVIEWER, "--decision", "accept", "--reason", "Explicit fictional assertion review in the transport test.",
                             "--subject-id", "equipment_unit:north_p7", "--object-id", "maintenance_job:j11", "--valid-from", "2026-12-01", "--valid-to", "2026-12-16")
                    release = self.cli("publish", "--state", state, "--reviewer", REVIEWER, "--expected-snapshot", profile["snapshot"])
                    self.assertEqual(release["counts"]["assertions"], 1)
                    resolved = mcp.tool("governed_resolve", {"query": "P-7"})
                    self.assertEqual(len(resolved["matches"]), 1)
                    run = mcp.tool("governed_investigate", {"contract": "inspection_context", "seed": "equipment_unit:north_p7", "as_of": "2026-12-10"})
                    self.assertEqual(run["status"], "REVIEWED_SOURCE_PATHS", run)
                    self.assertTrue(mcp.tool("governed_replay", {"run_id": run["run_id"]})["matches"])
                    refused = mcp.request("tools/call", {"name": "publish", "arguments": {"reviewer": "model-output"}})
                    self.assertEqual(refused["error"]["code"], -32602)
                    after = mcp.tool("conjecture", {"id": candidate["id"]})
                    self.assertEqual(after["authority"], "NAVIGATION_ONLY", "Candidate authority must remain separate from its reviewed assertion")
                    chats = [request for method, path, request in received if path == "/api/chat"]
                    self.assertEqual(len(chats), 2)
                    self.assertTrue(all(request["stream"] is False and "tools" not in request for request in chats))
                    self.assertFalse(any(path in {"/api/pull", "/api/create", "/api/delete"} for _, path, _ in received))
                finally:
                    mcp.close()


if __name__ == "__main__":
    unittest.main()
