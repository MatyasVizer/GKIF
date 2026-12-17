"""Protocol tests use a hand-authored local server, not a real inference model."""

import base64
import json
import socket
import threading
import time
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from gkif.common import Invalid, sha
from gkif.local_model import (LocalModelError, OllamaClient, strict_json,
                              validate_output, validate_schema_shape)


MODEL = 'fixture-local:latest'
DIGEST = 'a' * 64
OUTPUT_SCHEMA = {'type': 'object', 'properties': {
    'items': {'type': 'array', 'items': {'type': 'string', 'enum': ['one', 'two']}, 'maxItems': 4}},
    'required': ['items'], 'additionalProperties': False}
MESSAGES = [{'role': 'system', 'content': 'Return the supplied JSON shape.'},
            {'role': 'user', 'content': 'This is a fictional local protocol fixture.'}]


class OllamaFixture:
    """An inspectable protocol fixture with controlled malformed responses."""
    def __init__(self):
        self.requests = []
        self.counts = {}
        self.guard = threading.Lock()
        self.digest = DIGEST
        self.remote_inventory = False
        self.remote_show = False
        self.runtime_version = '0.40.fixture'
        self.show = {'capabilities': ['completion'], 'model_info': {'fixture.context_length': 32768},
                     'thinking': {'values': [False, True], 'default': True},
                     'details': {'format': 'gguf', 'quantization_level': 'Q4_K_M'}}
        self.chat_content = json.dumps({'items': ['one']})
        self.chat_hook = None
        self.response_hook = None
        self.overrides = {}
        self.slow_path = None

    def __enter__(self):
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *args):
                pass

            def do_GET(self):
                self.handle_request()

            def do_POST(self):
                self.handle_request()

            def handle_request(self):
                raw = self.rfile.read(int(self.headers.get('Content-Length', 0)))
                payload = json.loads(raw) if raw else None
                with fixture.guard:
                    fixture.counts[self.path] = fixture.counts.get(self.path, 0) + 1
                    fixture.requests.append({'method': self.command, 'path': self.path,
                                             'payload': payload, 'wire': raw})
                status, body, extra_headers = fixture.answer(self.command, self.path, payload)
                encoded = body if isinstance(body, bytes) else json.dumps(body).encode('utf-8')
                self.send_response(status)
                self.send_header('Content-Type', extra_headers.pop('Content-Type', 'application/json'))
                self.send_header('Content-Length', str(len(encoded)))
                self.send_header('Connection', 'close')
                for key, value in extra_headers.items():
                    self.send_header(key, value)
                self.end_headers()
                try:
                    if self.path == fixture.slow_path:
                        for offset in range(0, len(encoded), 8):
                            self.wfile.write(encoded[offset:offset + 8])
                            self.wfile.flush()
                            time.sleep(0.04)
                    else:
                        self.wfile.write(encoded)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval': .01}, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def answer(self, method, path, payload):
        if path in self.overrides:
            status, body, headers = self.overrides[path]
            return status, body, dict(headers)
        if path == '/api/version':
            return 200, {'version': self.runtime_version}, {}
        if path == '/api/tags':
            row = {'name': MODEL, 'model': MODEL, 'digest': self.digest, 'size': 100000,
                   'details': {'format': 'gguf', 'quantization_level': 'Q4_K_M'}}
            if self.remote_inventory:
                row['remote_host'] = 'https://remote.invalid'
                row['remote_model'] = 'remote-model'
            return 200, {'models': [row]}, {}
        if path == '/api/show':
            body = dict(self.show)
            if self.remote_show:
                body['remote_host'] = 'https://remote.invalid'
            return 200, body, {}
        if path == '/api/chat':
            content = self.chat_hook(payload) if self.chat_hook else self.chat_content
            body = {'model': payload['model'], 'done': True, 'done_reason': 'stop',
                    'message': {'role': 'assistant', 'content': content},
                    'prompt_eval_count': 123, 'eval_count': 8, 'total_duration': 1000000}
            if self.response_hook:
                self.response_hook(body)
            return 200, body, {}
        return 404, {'error': 'Unknown fixture endpoint'}, {}


class LocalModelTests(unittest.TestCase):
    def call(self, server, client=None, schema=None):
        client = client or OllamaClient(server.port, timeout=2)
        return client.chat(MODEL, MESSAGES, schema or OUTPUT_SCHEMA)

    def test_exact_trace_and_no_proxy_redirect_or_tool_surface(self):
        with OllamaFixture() as server, patch.dict('os.environ', {'HTTP_PROXY': 'http://remote.invalid:1', 'HTTPS_PROXY': 'http://remote.invalid:1'}):
            result = self.call(server)
            self.assertEqual(result['output'], {'items': ['one']})
            request = result['request']
            self.assertFalse(request['stream'])
            self.assertFalse(request['truncate'])
            self.assertFalse(request['shift'])
            self.assertFalse(request['think'])
            self.assertNotIn('tools', request)
            trace = result['provenance']
            self.assertEqual(trace['model_digest'], DIGEST)
            self.assertEqual(trace['runtime_version'], '0.40.fixture')
            self.assertFalse(trace['input_consumption_verified'])
            chat = next(c for c in trace['http_calls'] if c['path'] == '/api/chat')
            wire = next(c['wire'] for c in server.requests if c['path'] == '/api/chat')
            self.assertEqual(sha(wire), trace['request_sha256'])
            self.assertEqual(wire.decode(), chat['request_body'])
            raw_response = base64.b64decode(chat['response_body_base64'])
            self.assertEqual(sha(raw_response), chat['response_sha256'])
            self.assertEqual(json.loads(raw_response), result['response'])
            self.assertTrue(chat['response_complete'])
            self.assertEqual({r['path'] for r in server.requests}, {'/api/version', '/api/tags', '/api/show', '/api/chat'})

    def test_doctor_is_inventory_not_an_inference_claim(self):
        with OllamaFixture() as server:
            result = OllamaClient(server.port, timeout=2).doctor()
            self.assertTrue(result['ok'])
            self.assertEqual(result['models'][0]['digest'], DIGEST)
            self.assertNotIn('/api/chat', server.counts)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            unused = sock.getsockname()[1]
        unavailable = OllamaClient(unused, timeout=.2).doctor()
        self.assertFalse(unavailable['ok'])
        self.assertIn('error', unavailable)

    def test_remote_inventory_and_details_fail_before_chat(self):
        for attribute in ['remote_inventory', 'remote_show']:
            with self.subTest(attribute=attribute), OllamaFixture() as server:
                setattr(server, attribute, True)
                with self.assertRaises(LocalModelError) as error:
                    self.call(server)
                self.assertEqual(error.exception.code, 'remote_model')
                self.assertNotIn('/api/chat', server.counts)

    def test_uninstalled_or_cloud_model_never_pulled(self):
        with OllamaFixture() as server:
            client = OllamaClient(server.port, timeout=2)
            with self.assertRaises(LocalModelError) as error:
                client.chat('missing:latest', MESSAGES, OUTPUT_SCHEMA)
            self.assertEqual(error.exception.code, 'model_not_installed')
            before = len(server.requests)
            with self.assertRaises(LocalModelError):
                client.chat('example:cloud', MESSAGES, OUTPUT_SCHEMA)
            self.assertEqual(len(server.requests), before)
            self.assertNotIn('/api/chat', server.counts)
            self.assertNotIn('/api/pull', server.counts)

    def test_model_digest_changes_quarantine_existing_response(self):
        with OllamaFixture() as server:
            server.response_hook = lambda response: setattr(server, 'digest', 'b' * 64)
            with self.assertRaises(LocalModelError) as error:
                self.call(server)
            self.assertEqual(error.exception.code, 'model_changed')
            self.assertTrue(error.exception.trace['response']['done'])
            self.assertTrue(any(c['path'] == '/api/chat' and c['response_complete'] for c in error.exception.trace['http_calls']))

    def test_model_pin_persists_between_calls(self):
        with OllamaFixture() as server:
            client = OllamaClient(server.port, timeout=2)
            self.call(server, client)
            server.digest = 'b' * 64
            with self.assertRaises(LocalModelError) as error:
                self.call(server, client)
            self.assertEqual(error.exception.code, 'model_changed')
            self.assertEqual(server.counts['/api/chat'], 1)

    def test_finish_length_and_wrong_model_rejected(self):
        for field, value, code in [('done_reason', 'length', 'incomplete_generation'),
                                    ('done', False, 'incomplete_generation'),
                                    ('model', 'different:latest', 'model_mismatch')]:
            with self.subTest(field=field), OllamaFixture() as server:
                server.response_hook = lambda response, f=field, v=value: response.update({f: v})
                with self.assertRaises(LocalModelError) as error:
                    self.call(server)
                self.assertEqual(error.exception.code, code)

    def test_tool_call_and_explicit_refusal_are_distinct(self):
        for extra, code in [({'tool_calls': [{'function': {'name': 'write'}}]}, 'unexpected_tool_call'),
                             ({'refusal': 'Cannot extract'}, 'model_refusal')]:
            with self.subTest(code=code), OllamaFixture() as server:
                server.response_hook = lambda response, x=extra: response['message'].update(x)
                with self.assertRaises(LocalModelError) as error:
                    self.call(server)
                self.assertEqual(error.exception.code, code)

    def test_bad_json_and_undeclared_data_keep_exact_failed_content(self):
        for content, code in [('not JSON', 'invalid_model_json'),
                              ('{"items":[],"items":["one"]}', 'invalid_model_json'),
                              ('{"items":["invented"]}', 'output_schema'),
                              ('{"items":[],"authority":"approved"}', 'output_schema')]:
            with self.subTest(content=content), OllamaFixture() as server:
                server.chat_content = content
                with self.assertRaises(LocalModelError) as error:
                    self.call(server)
                self.assertEqual(error.exception.code, code)
                self.assertEqual(error.exception.trace['content'], content)

    def test_oversized_response_and_redirect_are_not_followed(self):
        with OllamaFixture() as server:
            server.overrides['/api/chat'] = (200, b'x' * 3000, {})
            with self.assertRaises(LocalModelError) as error:
                self.call(server, OllamaClient(server.port, timeout=2, max_response_bytes=2048))
            self.assertEqual(error.exception.code, 'response_too_large')
            call = error.exception.trace['http_calls'][-1]
            self.assertTrue(call['response_truncated'])
            self.assertFalse(call['response_complete'])
        with OllamaFixture() as server:
            server.overrides['/api/chat'] = (302, {}, {'Location': 'http://remote.invalid/never'})
            with self.assertRaises(LocalModelError) as error:
                self.call(server)
            self.assertEqual(error.exception.code, 'http_error')
            self.assertEqual(server.counts['/api/chat'], 1)

    def test_wall_deadline_stops_a_dribbling_body(self):
        with OllamaFixture() as server:
            server.slow_path = '/api/chat'
            start = time.monotonic()
            with self.assertRaises(LocalModelError) as error:
                self.call(server, OllamaClient(server.port, timeout=.2))
            self.assertEqual(error.exception.code, 'timeout')
            self.assertLess(time.monotonic() - start, 1.0)
            self.assertFalse(error.exception.trace['http_calls'][-1]['response_complete'])

    def test_schema_subset_and_options_fail_before_network(self):
        with OllamaFixture() as server:
            client = OllamaClient(server.port, timeout=2)
            with self.assertRaises(Invalid):
                client.chat(MODEL, MESSAGES, {'$ref': 'https://remote.invalid/schema'})
            with self.assertRaises(Invalid):
                client.chat(MODEL, MESSAGES, OUTPUT_SCHEMA, {'num_ctx': True})
            with self.assertRaises(Invalid):
                client.chat(MODEL, MESSAGES, OUTPUT_SCHEMA, {'remote_host': 'x'})
            self.assertFalse(server.requests)

    def test_json_duplicate_nonfinite_surrogate_and_boolean_integer(self):
        for raw in ['{"x":1,"x":2}', '{"x":NaN}', '{"x":1e9999}', '"\\ud800"']:
            with self.subTest(raw=raw), self.assertRaises(LocalModelError):
                strict_json(raw)
        with self.assertRaises(LocalModelError):
            validate_output(True, {'type': 'integer'})
        with self.assertRaises(Invalid):
            validate_schema_shape({'type': 'string', 'pattern': '(a+)+$'})


if __name__ == '__main__':
    unittest.main()

