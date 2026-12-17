"""Learning/control-plane tests with synthetic sources and protocol fixtures."""

import copy
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from gkif.common import Invalid, atomic_json, read_json, sha
from gkif.governance import Governance
from gkif.index import build
from gkif.learning import (cancel_job, job_status, jobs, run_learning, start_learning,
                           _Lease, _discovery_input, _sample)
from tests.test_local_model import DIGEST, MODEL, OllamaFixture


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ('# Collection log\n'
          'Transfer MOV-7 sent artifact V-12 to gallery East Hall on 2026-12-01.\n'
          'A proposed move of V-13 was cancelled.\n')
DOMAIN = {'name': 'Illustrative museum movement ontology',
          'kinds': [{'id': 'transfer_event', 'definition': 'A documented movement event.'},
                    {'id': 'exhibit', 'definition': 'An individually identified museum object.'},
                    {'id': 'gallery', 'definition': 'A named display area, not an organization.'}],
          'predicates': [
              {'id': 'MOVE_TRANSFERS', 'domain': 'transfer_event', 'range': 'exhibit',
               'definition': 'An event explicitly moved this object; exclude cancelled plans.',
               'required_qualifiers': ['date']},
              {'id': 'DISPLAYED_AT', 'domain': 'exhibit', 'range': 'gallery',
               'definition': 'The record assigns this object to the gallery in the stated time scope.',
               'required_qualifiers': ['date']}],
          'contracts': [{'id': 'trace_transfer', 'description': 'Find recorded destination paths without asserting current location.',
                         'seed_kind': 'transfer_event', 'routes': [
                             {'id': 'destination', 'predicates': ['MOVE_TRANSFERS', 'DISPLAYED_AT'],
                              'cardinality': 'all_observed'}]}]}


def fixture_answer(request):
    data = json.loads(request['messages'][1]['content'])
    if data['task'] == 'propose_domain_schema':
        return json.dumps(DOMAIN)
    passage = next((p for p in data['passages'] if 'Transfer MOV-7 sent artifact V-12' in p['body']), None)
    if passage is None:
        return json.dumps({'mentions': [], 'claims': [], 'abstentions': [
            {'passage_id': data['target_passage_id'], 'reason': 'No supported movement claim in this bounded context.'}],
            'schema_gaps': []})
    pid = passage['id']
    evidence = [{'passage_id': pid, 'quote': 'Transfer MOV-7 sent artifact V-12 to gallery East Hall on 2026-12-01.'}]
    qualifier = [{'name': 'date', 'value': '2026-12-01', 'passage_id': pid, 'quote': '2026-12-01'}]
    return json.dumps({'mentions': [
        {'id': 'm1', 'kind': 'transfer_event', 'passage_id': pid, 'quote': 'MOV-7'},
        {'id': 'm2', 'kind': 'exhibit', 'passage_id': pid, 'quote': 'V-12'},
        {'id': 'm3', 'kind': 'gallery', 'passage_id': pid, 'quote': 'East Hall'}],
        'claims': [
            {'subject': 'm1', 'predicate': 'MOVE_TRANSFERS', 'object': 'm2', 'evidence': evidence,
             'polarity': 'positive', 'modality': 'asserted', 'qualifiers': qualifier},
            {'subject': 'm2', 'predicate': 'DISPLAYED_AT', 'object': 'm3', 'evidence': evidence,
             'polarity': 'positive', 'modality': 'asserted', 'qualifiers': qualifier}],
        'abstentions': [], 'schema_gaps': []})


class LearningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.kb = self.root / 'kb'
        self.kb.mkdir()
        self.state = self.root / 'state'
        (self.kb / 'collection.md').write_text(SOURCE, encoding='utf-8')
        build(self.kb, self.state)

    def tearDown(self):
        self.tmp.cleanup()

    def execute(self, server, **kwargs):
        server.chat_hook = server.chat_hook or fixture_answer
        return run_learning(self.state, MODEL, port=server.port, **kwargs)

    def wait_final(self, job_id):
        until = time.monotonic() + 5
        while time.monotonic() < until:
            record = job_status(self.state, job_id)
            if record['status'] not in {'queued', 'running'}:
                return record
            time.sleep(.01)
        self.fail('Protocol fixture job did not finish promptly')

    def test_dynamic_domain_preview_and_exact_attempt_provenance(self):
        with OllamaFixture() as server:
            result = self.execute(server, max_passages=1)
        self.assertEqual(result['status'], 'completed', result.get('error'))
        self.assertTrue(result['preview_under_draft_schema'])
        self.assertEqual(result['model_digest'], DIGEST)
        self.assertEqual(result['progress']['candidates_created'], 2)
        with closing(Governance(self.state)) as governance:
            schema = governance.schema(result['schema_id'])
            self.assertEqual(schema['status'], 'pending')
            self.assertEqual(schema['payload'], DOMAIN)
            candidates = governance.candidates()['candidates']
            self.assertEqual(len(candidates), 2)
            self.assertTrue(all(c['authority'] == 'NAVIGATION_ONLY' and c['status'] == 'pending' for c in candidates))
            self.assertIsNone(governance.status()['published_release'])
            with self.assertRaises(Invalid):
                governance.review_candidate(candidates[0]['id'], 0, 'synthetic reviewer', 'accept', 'Fixture review before schema approval')
            provenance = candidates[0]['derivations'][0]['provenance']
        attempt_path = self.state / provenance['attempt_path']
        self.assertEqual(sha(attempt_path.read_bytes()), provenance['attempt_file_sha256'])
        attempt = read_json(attempt_path)
        self.assertEqual(attempt['model_result']['provenance']['model_digest'], DIGEST)
        self.assertTrue(attempt['model_result']['content'])
        self.assertEqual(attempt['schema_status_at_request'], 'pending')
        self.assertTrue((attempt_path.parent / (attempt['id'] + '.outcome.json')).exists())
        self.assertEqual(result['coverage']['unprocessed'], 0)
        self.assertFalse(result['coverage']['exhaustive_relation_coverage'])

    def test_adjacent_context_and_duplicate_candidates_are_preserved(self):
        (self.kb / 'collection.md').write_text('# Scope\nThe next entry is a source record.\n' + SOURCE + '# Review\nThe cancelled plan is not a completed movement.\n')
        build(self.kb, self.state)
        with OllamaFixture() as server:
            result = self.execute(server, max_passages=0)
            extraction = [json.loads(r['payload']['messages'][1]['content']) for r in server.requests
                          if r['path'] == '/api/chat' and json.loads(r['payload']['messages'][1]['content'])['task'] == 'extract_source_assertions']
        self.assertEqual(result['status'], 'completed', result.get('error'))
        self.assertTrue(any(len(r['passages']) == 3 for r in extraction))
        self.assertTrue(all('document_title' in r for r in extraction))
        self.assertEqual(result['progress']['completed'], result['progress']['total'])
        self.assertGreater(result['progress']['duplicates'], 0)
        with closing(Governance(self.state)) as governance:
            self.assertEqual(governance.candidates()['total'], 2)

    def test_invalid_anchor_is_visible_without_an_authoritative_edge(self):
        def malformed(request):
            value = json.loads(fixture_answer(request))
            if 'claims' in value:
                for claim in value['claims']:
                    claim['evidence'][0]['quote'] = 'This source sentence never existed.'
            return json.dumps(value)
        with OllamaFixture() as server:
            server.chat_hook = malformed
            result = self.execute(server, max_passages=1)
        self.assertEqual(result['status'], 'completed_with_errors')
        self.assertEqual(result['progress']['invalid_claims'], 2)
        self.assertEqual(result['progress']['completed'], 1)
        self.assertGreater(result['progress']['validation_errors'], 0)
        with closing(Governance(self.state)) as governance:
            self.assertEqual(governance.candidates()['total'], 0)
            self.assertIsNone(governance.status()['published_release'])
        trace = read_json(self.state / result['attempts'][-1]['path'])
        self.assertIn('never existed', trace['model_result']['content'])

    def test_explicit_occurrence_keeps_repeated_mention_labels_short(self):
        (self.kb / 'collection.md').write_text(SOURCE + 'Review MOV-7, V-12 and East Hall.\n')
        build(self.kb, self.state)
        def repeated(request):
            value = json.loads(fixture_answer(request))
            for mention in value.get('mentions', []):
                mention['occurrence'] = 1
            return json.dumps(value)
        with OllamaFixture() as server:
            server.chat_hook = repeated
            result = self.execute(server, max_passages=1)
        self.assertEqual(result['status'], 'completed', result.get('error'))
        with closing(Governance(self.state)) as governance:
            candidate = next(c for c in governance.candidates()['candidates'] if c['payload']['predicate'] == 'MOVE_TRANSFERS')
        subject = candidate['payload']['subject']
        self.assertEqual(subject['quote'], 'MOV-7')
        self.assertEqual(subject['occurrence'], 1)
        self.assertEqual(subject['occurrence_count'], 2)
        self.assertEqual(candidate['authority'], 'NAVIGATION_ONLY')

    def test_invalid_schema_route_stops_before_extraction(self):
        bad = copy.deepcopy(DOMAIN)
        bad['contracts'][0]['routes'][0]['predicates'] = ['DISPLAYED_AT', 'MOVE_TRANSFERS']
        with OllamaFixture() as server:
            server.chat_hook = lambda request: json.dumps(bad)
            result = self.execute(server, max_passages=1)
            self.assertEqual(server.counts['/api/chat'], 1)
        self.assertEqual(result['status'], 'failed')
        self.assertIn('types do not compose', result['error']['message'])
        with closing(Governance(self.state)) as governance:
            self.assertEqual(governance.schemas()['schemas'], [])
            self.assertEqual(governance.candidates()['total'], 0)

    def test_refusal_failure_and_successful_empty_are_different(self):
        with closing(Governance(self.state)) as governance:
            snapshot = governance.profile()['snapshot']
            schema = governance.stage_schema(DOMAIN, snapshot, {'fixture': True})
        for kind in ['empty', 'refusal', 'malformed']:
            with self.subTest(kind=kind), OllamaFixture() as server:
                if kind == 'empty':
                    server.chat_hook = lambda request: json.dumps({'mentions': [], 'claims': [], 'abstentions': [], 'schema_gaps': []})
                elif kind == 'refusal':
                    server.chat_hook = fixture_answer
                    server.response_hook = lambda response: response['message'].update(refusal='I decline this request.')
                else:
                    server.chat_hook = lambda request: '{broken'
                result = self.execute(server, mode='extract', schema_id=schema['id'], max_passages=1)
                if kind == 'empty':
                    self.assertEqual(result['status'], 'completed')
                    self.assertEqual(result['progress']['completed'], 1)
                    self.assertEqual(result['progress']['failed'], 0)
                else:
                    self.assertEqual(result['status'], 'completed_with_errors')
                    self.assertEqual(result['progress']['completed'], 0)
                    self.assertEqual(result['progress']['failed'], 1)
                    self.assertEqual(result['coverage']['unprocessed'], 1)
                self.assertEqual(result['progress']['model_refusals'], int(kind == 'refusal'))

    def test_repeated_extraction_does_not_override_rejection(self):
        with OllamaFixture() as server:
            first = self.execute(server, max_passages=1)
            with closing(Governance(self.state)) as governance:
                candidate = governance.candidates()['candidates'][0]
                governance.review_candidate(candidate['id'], 0, 'fixture reviewer', 'reject', 'Synthetic rejection')
            second = self.execute(server, mode='extract', schema_id=first['schema_id'], max_passages=1)
        self.assertEqual(second['progress']['candidates_created'], 0)
        self.assertEqual(second['progress']['duplicates'], 2)
        with closing(Governance(self.state)) as governance:
            retained = governance.candidate(candidate['id'])
            self.assertEqual(retained['status'], 'rejected')
            self.assertEqual(retained['authority'], 'NAVIGATION_ONLY')
            self.assertEqual(len(retained['derivations']), 2)

    def test_cancel_stops_next_request_and_state_lock_serializes_jobs(self):
        entered = threading.Event()
        release = threading.Event()
        def waiting(request):
            entered.set()
            if not release.wait(3):
                raise RuntimeError('Test release was not signalled')
            return fixture_answer(request)
        with OllamaFixture() as server:
            server.chat_hook = waiting
            started = start_learning(self.state, MODEL, max_passages=1, port=server.port)
            self.assertTrue(entered.wait(3))
            with self.assertRaises(Invalid):
                start_learning(self.state, MODEL, max_passages=1, port=server.port)
            cancelled = cancel_job(self.state, started['id'])
            self.assertTrue(cancelled['cancel_requested'])
            release.set()
            result = self.wait_final(started['id'])
            self.assertEqual(server.counts['/api/chat'], 1)
        self.assertEqual(result['status'], 'cancelled')
        self.assertEqual(result['progress']['attempted'], 0)
        self.assertEqual(result['coverage']['unprocessed'], 1)
        with closing(Governance(self.state)) as governance:
            self.assertEqual(governance.candidates()['total'], 0)
            self.assertTrue(all(s['status'] == 'pending' for s in governance.schemas()['schemas']))

    def test_lock_is_cross_process_and_crashed_job_remains_visible(self):
        lease = _Lease(self.state)
        try:
            code = 'from gkif.learning import _Lease\nfrom gkif.common import Invalid\nimport sys\ntry:\n _Lease(sys.argv[1])\nexcept Invalid:\n print("locked")\nelse:\n raise SystemExit(2)\n'
            check = subprocess.run([sys.executable, '-c', code, str(self.state)], cwd=ROOT, capture_output=True, text=True, timeout=5)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertEqual(check.stdout.strip(), 'locked')
        finally:
            lease.close()
        code = ('from gkif.learning import _prepare\nimport os,sys\n'
                'lease,record=_prepare(sys.argv[1],sys.argv[2],"full",None,1,1,11434)\n'
                'print(record["id"],flush=True)\nos._exit(0)\n')
        child = subprocess.run([sys.executable, '-c', code, str(self.state), MODEL], cwd=ROOT, capture_output=True, text=True, timeout=5)
        self.assertEqual(child.returncode, 0, child.stderr)
        identifier = child.stdout.strip()
        recovered = job_status(self.state, identifier)
        self.assertEqual(recovered['status'], 'interrupted')
        self.assertEqual(recovered['error']['code'], 'interrupted')
        self.assertFalse(recovered['resumable'])
        self.assertEqual(jobs(self.state)[0]['id'], identifier)

    def test_sampling_and_discovery_coverage_are_explicit(self):
        for i in range(5):
            folder = self.kb / ('collection' + str(i))
            folder.mkdir()
            (folder / 'note.md').write_text('# Regional catalogue ' + str(i) + '\n' + ('A documented source entry.\n' * 40))
        build(self.kb, self.state)
        with closing(Governance(self.state)) as governance:
            profile = governance.profile()
        sample = _sample(profile, 4)
        self.assertEqual(len({p['path'] for p in sample}), 4)
        self.assertEqual([p['id'] for p in sample], [p['id'] for p in _sample(profile, 4)])
        messages, output_format, sampled, manifest = _discovery_input(profile, 24)
        self.assertEqual(manifest['total_passages'], len(profile['passages']))
        self.assertEqual(manifest['used'], len(sampled))
        self.assertIn('statistics', json.loads(messages[1]['content']))
        self.assertEqual(len(_sample(profile, 0)), len(profile['passages']))

    def test_small_selection_reports_unprocessed_corpus(self):
        (self.kb / 'other.md').write_text('# General notes\nNothing here asserts an object movement.\n')
        build(self.kb, self.state)
        with OllamaFixture() as server:
            result = self.execute(server, max_passages=1)
        self.assertEqual(result['progress']['total'], 2)
        self.assertEqual(result['progress']['selected'], 1)
        self.assertEqual(result['coverage']['unprocessed'], 1)
        self.assertEqual(result['coverage']['unattempted'], 1)

    def test_snapshot_change_during_inference_does_not_rewrite_old_inputs(self):
        rebuilt = []
        def changed(request):
            value = fixture_answer(request)
            task = json.loads(request['messages'][1]['content'])['task']
            if task == 'extract_source_assertions' and not rebuilt:
                (self.kb / 'collection.md').write_text(SOURCE.replace('East Hall', 'West Hall'))
                rebuilt.append(build(self.kb, self.state)['snapshot'])
            return value
        with OllamaFixture() as server:
            server.chat_hook = changed
            result = self.execute(server, max_passages=1)
        self.assertEqual(result['status'], 'completed', result.get('error'))
        self.assertFalse(result['snapshot_is_current'])
        self.assertNotEqual(result['snapshot'], rebuilt[0])
        with closing(Governance(self.state)) as governance:
            candidates = governance.candidates()['candidates']
            self.assertTrue(candidates)
            self.assertTrue(all(candidate['stale'] for candidate in candidates))

    def test_cpu_timeout_configuration_is_recorded_and_bounded(self):
        with patch.dict(os.environ, {'GKIF_OLLAMA_TIMEOUT_SECONDS': '29'}):
            with self.assertRaises(Invalid):
                run_learning(self.state, MODEL)
        with patch.dict(os.environ, {'GKIF_OLLAMA_TIMEOUT_SECONDS': '900'}), OllamaFixture() as server:
            result = self.execute(server, max_passages=1)
        self.assertEqual(result['ollama_timeout_seconds'], 900)
        self.assertEqual(result['doctor_timeout_seconds'], 10)


if __name__ == '__main__':
    unittest.main()

