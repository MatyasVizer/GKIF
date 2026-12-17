"""Bounded, tool-free calls to a separately installed local Ollama runtime.

This client is an unprivileged proposer, not a reviewer. It never pulls a model,
follows a redirect, reads proxy settings, or connects outside numeric loopback.
See docs/local-model-research.md for the supported API profile and its limits.
"""

import base64
import http.client
import json
import math
import re
import socket
import threading
import time
from datetime import datetime, timezone

from .common import Invalid, bounded, canonical, digest, sha


CLIENT_VERSION = 'gkif-local-ollama/1'
DEFAULT_OPTIONS = {'temperature': 0, 'seed': 42, 'num_ctx': 16384, 'num_predict': 4096}
MAX_REQUEST_BYTES = 512 * 1024
DEFAULT_RESPONSE_BYTES = 4 * 1024 * 1024
_ENDPOINTS = {('GET', '/api/version'), ('GET', '/api/tags'),
              ('POST', '/api/show'), ('POST', '/api/chat')}
_MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._/-]*(?::[A-Za-z0-9][A-Za-z0-9._-]*)?\Z')
_DIGEST = re.compile(r'(?:sha256:)?([a-fA-F0-9]{64})\Z')
_SCHEMA_KEYS = {'type', 'properties', 'required', 'additionalProperties', 'items',
                'enum', 'minItems', 'maxItems', 'minLength', 'maxLength',
                'minimum', 'maximum', 'pattern', 'title', 'description', '$schema', '$id'}


def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


class LocalModelError(Invalid):
    """An actionable failure with a bounded, exact local attempt trace."""

    def __init__(self, code, message, trace=None):
        super().__init__(message)
        self.code = code
        self.trace = trace or {}

    def as_dict(self):
        return {'code': self.code, 'message': str(self)}


def strict_json(value):
    """Reject duplicate keys, non-finite numbers, invalid Unicode and deep data."""
    def object_pairs(pairs):
        result = {}
        for key, item in pairs:
            if key in result:
                raise ValueError('duplicate JSON key: ' + key[:80])
            result[key] = item
        return result

    def constant(item):
        raise ValueError('non-finite JSON number: ' + item)

    try:
        parsed = json.loads(value, object_pairs_hook=object_pairs, parse_constant=constant)
        stack = [(parsed, 0)]
        count = 0
        while stack:
            item, depth = stack.pop()
            count += 1
            if depth > 64 or count > 100000:
                raise ValueError('JSON structure exceeds the depth or item limit')
            if isinstance(item, str):
                item.encode('utf-8', errors='strict')
            elif isinstance(item, dict):
                stack.extend((v, depth + 1) for v in item.values())
                stack.extend((k, depth + 1) for k in item)
            elif isinstance(item, list):
                stack.extend((v, depth + 1) for v in item)
            elif isinstance(item, float) and not math.isfinite(item):
                raise ValueError('non-finite JSON number')
        return parsed
    except (ValueError, TypeError, RecursionError, UnicodeError) as exc:
        raise LocalModelError('invalid_json', 'Invalid JSON: ' + str(exc)[:240]) from None


def validate_schema_shape(schema, depth=0):
    """Validate the explicitly supported JSON Schema subset; no refs or code."""
    if depth > 16 or not isinstance(schema, dict) or set(schema) - _SCHEMA_KEYS:
        raise Invalid('Unsupported output schema structure or keyword')
    kind = schema.get('type')
    if kind not in {'object', 'array', 'string', 'integer', 'number', 'boolean', 'null'}:
        raise Invalid('Output schema requires a supported single type')
    allowed_by_type = {
        'object': {'properties', 'required', 'additionalProperties'},
        'array': {'items', 'minItems', 'maxItems'},
        'string': {'minLength', 'maxLength', 'pattern'},
        'integer': {'minimum', 'maximum'}, 'number': {'minimum', 'maximum'},
        'boolean': set(), 'null': set(),
    }
    generic = {'type', 'enum', 'title', 'description', '$schema', '$id'}
    if set(schema) - generic - allowed_by_type[kind]:
        raise Invalid('Output schema uses a keyword with the wrong type')
    if 'enum' in schema:
        values = schema['enum']
        if not isinstance(values, list) or not 1 <= len(values) <= 1024:
            raise Invalid('Output schema enum must contain 1-1024 values')
    if kind == 'object':
        properties = schema.get('properties', {})
        required = schema.get('required', [])
        if not isinstance(properties, dict) or len(properties) > 256 or not all(isinstance(k, str) for k in properties):
            raise Invalid('Invalid output schema properties')
        if not isinstance(required, list) or not all(isinstance(k, str) for k in required) or len(required) != len(set(required)) or set(required) - set(properties):
            raise Invalid('Invalid output schema required fields')
        if type(schema.get('additionalProperties', True)) is not bool:
            raise Invalid('Only boolean additionalProperties is supported')
        for item in properties.values():
            validate_schema_shape(item, depth + 1)
    elif kind == 'array':
        validate_schema_shape(schema.get('items'), depth + 1)
    for lower, upper in [('minItems', 'maxItems'), ('minLength', 'maxLength')]:
        for field in (lower, upper):
            if field in schema and (type(schema[field]) is not int or not 0 <= schema[field] <= 100000):
                raise Invalid('Invalid output schema bound')
        if schema.get(lower, 0) > schema.get(upper, 100000):
            raise Invalid('Inverted output schema bounds')
    for field in ('minimum', 'maximum'):
        if field in schema and (type(schema[field]) not in (int, float) or not math.isfinite(schema[field])):
            raise Invalid('Invalid numeric output schema bound')
    if 'pattern' in schema:
        pattern = schema['pattern']
        if not isinstance(pattern, str) or len(pattern) > 120:
            raise Invalid('Invalid output schema pattern')
        # Application-generated ID patterns only; do not execute arbitrary regexes
        # supplied in a model-proposed ontology.
        if pattern not in {r'^[a-z][a-z0-9_]{0,40}$', r'^[A-Z][A-Z0-9_]{0,50}$',
                            r'^[a-z][a-z0-9_]{0,63}$', r'^[A-Z][A-Z0-9_]{0,63}$'}:
            raise Invalid('Only the fixed GKIF identifier patterns are supported')


def validate_output(value, schema, path='$'):
    """Validate data against the bounded subset used by this application."""
    kind = schema['type']
    matches = {'object': isinstance(value, dict), 'array': isinstance(value, list),
               'string': isinstance(value, str), 'integer': type(value) is int,
                'number': type(value) in (int, float), 'boolean': type(value) is bool,
               'null': value is None}
    if not matches[kind]:
        raise LocalModelError('output_schema', path + ': expected ' + kind)
    if 'enum' in schema and not any(type(value) is type(v) and value == v for v in schema['enum']):
        raise LocalModelError('output_schema', path + ': value is outside the permitted enum')
    if kind == 'object':
        properties = schema.get('properties', {})
        if set(schema.get('required', [])) - set(value):
            raise LocalModelError('output_schema', path + ': required fields are missing')
        if schema.get('additionalProperties') is False and set(value) - set(properties):
            raise LocalModelError('output_schema', path + ': undeclared fields are present')
        for key, item in value.items():
            if key in properties:
                validate_output(item, properties[key], path + '.' + key)
    elif kind == 'array':
        if not schema.get('minItems', 0) <= len(value) <= schema.get('maxItems', 100000):
            raise LocalModelError('output_schema', path + ': array bound exceeded')
        for index, item in enumerate(value):
            validate_output(item, schema['items'], path + '[' + str(index) + ']')
    elif kind == 'string':
        if not schema.get('minLength', 0) <= len(value) <= schema.get('maxLength', 100000):
            raise LocalModelError('output_schema', path + ': string bound exceeded')
        if 'pattern' in schema and re.search(schema['pattern'], value) is None:
            raise LocalModelError('output_schema', path + ': invalid identifier')
    elif kind in {'number', 'integer'}:
        if (type(value) is float and not math.isfinite(value)) or value < schema.get('minimum', -math.inf) or value > schema.get('maximum', math.inf):
            raise LocalModelError('output_schema', path + ': numeric bound exceeded')
    return value


def validate_model_name(model):
    if not isinstance(model, str) or len(model) > 256 or not _MODEL.fullmatch(model) or any(p in {'.', '..', ''} for p in model.split('/')):
        raise Invalid('Model must be an installed Ollama name, not a URL or path')
    if re.search(r'(?:^|[:_-])cloud(?:$|[:_-])', model, re.I):
        raise LocalModelError('remote_model', 'Cloud model names are disabled. Select an installed local model.')
    return model


def _digest(value):
    match = _DIGEST.fullmatch(value) if isinstance(value, str) else None
    return match.group(1).lower() if match else None


def _remote(value):
    return bool(value.get('remote_host') or value.get('remote_model') or value.get('remote') or value.get('cloud'))


def _model_record(record):
    if not isinstance(record, dict):
        raise LocalModelError('inventory_invalid', 'Ollama returned an invalid installed-model inventory')
    name = record.get('name') or record.get('model')
    reason = None
    try:
        validate_model_name(name)
    except Invalid as exc:
        reason = str(exc)
    if _remote(record):
        reason = 'Remote model metadata is present'
    fingerprint = _digest(record.get('digest'))
    if not fingerprint:
        reason = 'A complete SHA-256 model digest is missing'
    return {'name': name, 'model': record.get('model') or name,
            'digest': fingerprint, 'details': record.get('details', {}),
            'size': record.get('size'), 'modified_at': record.get('modified_at'),
            'local': reason is None, 'reason': reason, 'inventory': record}


class OllamaClient:
    def __init__(self, port=11434, timeout=180, max_response_bytes=DEFAULT_RESPONSE_BYTES):
        self.port = bounded(port, 1, 65535, 'Ollama port')
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0.05 <= timeout <= 1800:
            raise Invalid('Ollama timeout must be 0.05-1800 seconds')
        self.timeout = float(timeout)
        self.max_response_bytes = bounded(max_response_bytes, 128, 16 * 1024 * 1024, 'Response byte limit')
        self._pins = {}
        self._runtime = None

    @property
    def endpoint(self):
        return 'http://127.0.0.1:' + str(self.port)

    def _request(self, method, path, payload, deadline, trace):
        if (method, path) not in _ENDPOINTS:
            raise LocalModelError('endpoint_forbidden', 'This local endpoint is not allowed')
        wire = canonical(payload).encode('utf-8') if payload is not None else None
        if wire is not None and len(wire) > MAX_REQUEST_BYTES:
            raise LocalModelError('request_too_large', 'Ollama request exceeds the byte limit')
        call = {'method': method, 'path': path, 'started_at': now(),
                'request_body': wire.decode('utf-8') if wire is not None else None,
                'request_sha256': sha(wire) if wire is not None else None,
                'response_complete': False}
        trace.setdefault('http_calls', []).append(call)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise LocalModelError('timeout', 'Local model operation exceeded its total deadline')
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=remaining)
        timer = None
        expired = threading.Event()
        raw = bytearray()
        try:
            conn.connect()
            sock = conn.sock

            def expire():
                expired.set()
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                try:
                    sock.close()
                except OSError:
                    pass

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise LocalModelError('timeout', 'Local model operation exceeded its total deadline')
            timer = threading.Timer(remaining, expire)
            timer.daemon = True
            timer.start()
            conn.request(method, path, body=wire, headers={'Accept': 'application/json',
                         'Content-Type': 'application/json', 'Connection': 'close'})
            response = conn.getresponse()
            call['http_status'] = response.status
            call['response_headers'] = response.getheaders()
            lengths = response.headers.get_all('Content-Length', [])
            if len(lengths) > 1 or (lengths and not lengths[0].isdigit()):
                raise LocalModelError('protocol_error', 'Invalid local HTTP content length')
            expected = int(lengths[0]) if lengths else None
            if response.getheader('Content-Encoding', 'identity').lower() not in {'', 'identity'}:
                raise LocalModelError('protocol_error', 'Encoded local responses are not supported')
            if expected is not None and expected > self.max_response_bytes:
                call['response_truncated'] = True
                raise LocalModelError('response_too_large', 'Local response exceeds the byte limit; body not read')
            while True:
                if response.isclosed():
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0 or expired.is_set():
                    raise LocalModelError('timeout', 'Local model operation exceeded its total deadline')
                sock.settimeout(remaining)
                chunk = response.read1(min(65536, self.max_response_bytes + 1 - len(raw)))
                if not chunk:
                    break
                raw.extend(chunk)
                if len(raw) > self.max_response_bytes:
                    call['response_truncated'] = True
                    raise LocalModelError('response_too_large', 'Local response exceeds the byte limit; retained prefix only')
            if expired.is_set() or time.monotonic() > deadline:
                raise LocalModelError('timeout', 'Local model operation exceeded its total deadline')
            if expected is not None and len(raw) != expected:
                raise LocalModelError('incomplete_http', 'Local HTTP response ended before the declared content length')
            call['response_complete'] = True
            if response.status != 200:
                raise LocalModelError('http_error', 'Ollama returned HTTP ' + str(response.status) + '; no redirect or provider fallback was attempted')
            content_type = response.getheader('Content-Type', '').split(';', 1)[0].strip().lower()
            if content_type != 'application/json':
                raise LocalModelError('protocol_error', 'Ollama must return application/json with stream=false')
            value = strict_json(bytes(raw))
            if not isinstance(value, dict):
                raise LocalModelError('protocol_error', 'Ollama returned a non-object response')
            if value.get('error'):
                raise LocalModelError('server_error', 'Ollama reported an error: ' + str(value['error'])[:240])
            return value
        except LocalModelError as exc:
            call['error'] = exc.as_dict()
            raise
        except (OSError, http.client.HTTPException, ValueError) as exc:
            if expired.is_set() or isinstance(exc, (TimeoutError, socket.timeout)):
                error = LocalModelError('timeout', 'Local model operation exceeded its total deadline')
            else:
                error = LocalModelError('connection_error', 'Cannot complete the local Ollama call at ' + self.endpoint + ': ' + str(exc)[:200])
            call['error'] = error.as_dict()
            raise error from None
        finally:
            if timer is not None:
                timer.cancel()
            conn.close()
            call['ended_at'] = now()
            call['response_bytes_retained'] = len(raw)
            call['retained_bytes_sha256'] = sha(bytes(raw))
            call['response_sha256'] = call['retained_bytes_sha256'] if call['response_complete'] else None
            # Base64 preserves even malformed UTF-8 byte-for-byte, within limits.
            call['response_body_base64'] = base64.b64encode(raw).decode('ascii')

    def _inventory(self, deadline, trace):
        version = self._request('GET', '/api/version', None, deadline, trace).get('version')
        if not isinstance(version, str) or not version.strip() or len(version) > 120:
            raise LocalModelError('version_invalid', 'Ollama did not provide a runtime version')
        rows = self._request('GET', '/api/tags', None, deadline, trace).get('models')
        if not isinstance(rows, list) or len(rows) > 1024:
            raise LocalModelError('inventory_invalid', 'Ollama returned an invalid installed-model list')
        return version, [_model_record(row) for row in rows]

    def doctor(self):
        trace = {'client_version': CLIENT_VERSION, 'endpoint': self.endpoint}
        try:
            version, models = self._inventory(time.monotonic() + min(self.timeout, 10), trace)
            eligible = [row for row in models if row['local']]
            return {'ok': bool(eligible), 'service_available': True,
                    'runtime_version': version, 'endpoint': self.endpoint,
                    'models': [{k: v for k, v in row.items() if k != 'inventory'} for row in models],
                    'error': None if eligible else {'code': 'no_local_models', 'message': 'No eligible installed local model. Provision a local model separately; GKIF never downloads models.'},
                    'notices': [
                        'Locality is checked from installed-model metadata; it is not an OS network attestation.',
                        'Disable Ollama cloud features and enforce no external network in the host configuration.',
                        'No inference was performed by this inventory check.'
                    ]}
        except LocalModelError as exc:
            return {'ok': False, 'service_available': False, 'runtime_version': None,
                    'endpoint': self.endpoint, 'models': [], 'error': exc.as_dict(),
                    'notices': ['Start a separately installed local Ollama service on the displayed numeric loopback port. No fallback or model download was attempted.']}

    def _select(self, model, inventory):
        names = {model, model + ':latest'} if ':' not in model else {model}
        matches = [row for row in inventory if row['name'] in names or row['model'] in names]
        if len(matches) != 1:
            raise LocalModelError('model_not_installed', 'Select one exact installed local model name from doctor; no model pull will be attempted')
        selected = matches[0]
        if not selected['local']:
            raise LocalModelError('remote_model', 'Selected model is not eligible for local inference: ' + str(selected['reason']))
        return selected

    def chat(self, model, messages, format, options=None):
        validate_model_name(model)
        validate_schema_shape(format)
        if not isinstance(messages, list) or not 1 <= len(messages) <= 8:
            raise Invalid('Provide 1-8 text-only model messages')
        for message in messages:
            if not isinstance(message, dict) or set(message) != {'role', 'content'} or message['role'] not in {'system', 'user', 'assistant'} or not isinstance(message['content'], str):
                raise Invalid('Only role/content text messages are supported; no tools or media')
        settings = dict(DEFAULT_OPTIONS)
        if options is not None:
            if not isinstance(options, dict) or set(options) - set(DEFAULT_OPTIONS):
                raise Invalid('Supported options are temperature, seed, num_ctx and num_predict')
            settings.update(options)
        bounded(settings['seed'], 0, 2147483647, 'Model seed')
        bounded(settings['num_ctx'], 1024, 131072, 'Model context')
        bounded(settings['num_predict'], 1, 16384, 'Model output budget')
        if type(settings['temperature']) not in (int, float) or not math.isfinite(settings['temperature']) or not 0 <= settings['temperature'] <= 2:
            raise Invalid('Temperature must be a finite number in [0, 2]')
        if settings['num_predict'] >= settings['num_ctx']:
            raise Invalid('Output budget must be smaller than the context window')
        # A conservative byte budget, not a tokenizer or a proof of model input
        # consumption. It bounds data and reserves room for output and templates.
        prompt_bytes = sum(len(m['content'].encode('utf-8')) for m in messages)
        if prompt_bytes + settings['num_predict'] + 512 > settings['num_ctx']:
            raise LocalModelError('context_budget', 'Prompt exceeds the conservative context budget. Use a smaller schema/sample or an explicitly larger supported context.')
        deadline = time.monotonic() + self.timeout
        trace = {'client_version': CLIENT_VERSION, 'endpoint': self.endpoint,
                 'started_at': now(), 'requested_model': model,
                 'input_consumption_verified': False,
                 'input_budget': {'prompt_utf8_bytes': prompt_bytes, 'template_reserve': 512}}
        try:
            version, inventory = self._inventory(deadline, trace)
            selected = self._select(model, inventory)
            canonical_model = selected['name']
            previous_digest = self._pins.get(canonical_model)
            if previous_digest is not None and previous_digest != selected['digest']:
                raise LocalModelError('model_changed', 'The selected model digest changed during this client/job. Start a new explicit job.')
            if self._runtime is not None and self._runtime != version:
                raise LocalModelError('runtime_changed', 'Ollama runtime version changed during this client/job')
            show = self._request('POST', '/api/show', {'model': canonical_model, 'verbose': False}, deadline, trace)
            if _remote(show):
                raise LocalModelError('remote_model', 'Selected model details declare remote inference; request blocked')
            capabilities = show.get('capabilities')
            if capabilities is not None and (not isinstance(capabilities, list) or 'completion' not in capabilities):
                raise LocalModelError('model_capability', 'Selected installed model does not advertise text completion')
            model_info = show.get('model_info', {})
            context_limits = [v for k, v in model_info.items() if k.endswith('.context_length') and type(v) is int and v > 0] if isinstance(model_info, dict) else []
            serving_limit = show.get('serving_context_length')
            if type(serving_limit) is int and serving_limit > 0:
                context_limits.append(serving_limit)
            if context_limits and settings['num_ctx'] > min(context_limits):
                raise LocalModelError('context_unsupported', 'Requested context exceeds the model/runtime advertised limit; no truncating fallback was attempted')
            self._pins[canonical_model] = selected['digest']
            self._runtime = version
            request = {'model': canonical_model, 'messages': messages, 'format': format,
                       'stream': False, 'options': settings, 'truncate': False, 'shift': False}
            thinking = show.get('thinking')
            if isinstance(thinking, dict) and isinstance(thinking.get('values'), list) and any(value is False for value in thinking['values']):
                request['think'] = False
            trace['request'] = request
            trace['request_sha256'] = digest(request)
            trace['runtime_version'] = version
            trace['model_digest'] = selected['digest']
            trace['model_inventory'] = selected['inventory']
            trace['model_details'] = show
            trace['model_details_sha256'] = digest(show)
            response = self._request('POST', '/api/chat', request, deadline, trace)
            trace['response'] = response
            # Recheck before parsing/staging, including the runtime identity.
            after_version, after_inventory = self._inventory(deadline, trace)
            after = self._select(canonical_model, after_inventory)
            if after['digest'] != selected['digest'] or after_version != version:
                raise LocalModelError('model_changed', 'Model digest or runtime changed while producing the response; output quarantined')
            if response.get('model') not in {canonical_model, selected['model']}:
                raise LocalModelError('model_mismatch', 'Response identifies a different model; output quarantined')
            message = response.get('message')
            if not isinstance(message, dict) or message.get('role') != 'assistant':
                raise LocalModelError('protocol_error', 'Ollama returned no assistant message')
            if message.get('refusal') or response.get('refusal') or response.get('done_reason') == 'refusal':
                raise LocalModelError('model_refusal', 'The local model explicitly refused the extraction request')
            if response.get('done') is not True or response.get('done_reason') != 'stop':
                raise LocalModelError('incomplete_generation', 'Generation was not a complete stop; finish reason: ' + str(response.get('done_reason'))[:60])
            if message.get('tool_calls'):
                raise LocalModelError('unexpected_tool_call', 'The extractor returned a tool call; tools are disabled')
            content = message.get('content')
            if not isinstance(content, str) or not content.strip():
                raise LocalModelError('empty_output', 'The local model returned empty content')
            trace['content'] = content
            trace['content_sha256'] = sha(content.encode('utf-8'))
            try:
                output = strict_json(content)
            except LocalModelError as exc:
                if re.match(r"\s*(?:I (?:cannot|can't|am unable)|I'm unable|Sorry[, ]|I must decline)", content, re.I):
                    trace['possible_unstructured_refusal'] = True
                raise LocalModelError('invalid_model_json', str(exc)) from None
            validate_output(output, format)
            trace['finished_at'] = now()
            trace['result'] = 'completed'
            return {'request': request, 'response': response, 'content': content,
                    'output': output, 'provenance': trace}
        except LocalModelError as exc:
            trace['finished_at'] = now()
            trace['result'] = 'failed'
            trace['error'] = exc.as_dict()
            exc.trace = trace
            raise

