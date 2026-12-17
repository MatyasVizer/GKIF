"""Studio 0.3: local capture, proposal review, publication and graph inspection.

The launch token protects browser requests. It is not reviewer authentication
and does not protect the state directory from other processes of the same user.
Only the directory fixed at startup may be indexed. No API accepts a file path.
"""
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import json
import secrets
import threading
import time
import webbrowser

from . import __version__
from .common import Invalid, atomic_json, read_json
from .engine import Engine
from .index import build


STATIC = Path(__file__).with_name("static")
MAX_BODY = 1024 * 1024
MAX_PATH = 8192
TRUST_NOTICE = (
    "Single-user procedural review. Reviewer names are declared labels, not "
    "authenticated identities. The launch token does not isolate an agent that "
    "can write this state directory. Published statements describe reviewed "
    "source meaning; they do not certify operational truth."
)
ACTIVE_JOBS = {"queued", "running", "starting", "cancelling", "cancel_requested"}


def _read_optional(path, default):
    try:
        return read_json(path)
    except (OSError, ValueError):
        return default


def _text(value, label, maximum=1000, optional=False):
    if optional and value in (None, ""):
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise Invalid(label + " must be a nonempty string, at most " + str(maximum) + " characters")
    if "\x00" in value:
        raise Invalid(label + " contains a null character")
    return value.strip()


def _integer(value, label, low, high):
    if isinstance(value, bool):
        raise Invalid(label + " must be an integer")
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise Invalid(label + " must be an integer") from None
    if isinstance(value, float) and number != value:
        raise Invalid(label + " must be an integer")
    if number < low or number > high:
        raise Invalid(label + " must be between " + str(low) + " and " + str(high))
    return number


def _fields(data, allowed, required=()):
    if not isinstance(data, dict):
        raise Invalid("The request must be a JSON object")
    unknown = set(data) - set(allowed)
    missing = set(required) - set(data)
    if unknown:
        raise Invalid("Unknown request fields: " + ", ".join(sorted(unknown)))
    if missing:
        raise Invalid("Missing request fields: " + ", ".join(sorted(missing)))


def _json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("Duplicate JSON field: " + key)
        result[key] = value
    return result


def _invalid_constant(value):
    raise Invalid("Non-finite JSON value: " + value)


class Workbench:
    """Application services. Connections are opened in their calling thread."""

    def __init__(self, state, kb=None, model=None, ollama_port=11434,
                 governance_factory=None, learner=None, model_factory=None, indexer=None):
        self.state = Path(state).expanduser().resolve()
        self.kb = Path(kb).expanduser().resolve() if kb is not None else None
        if self.kb is not None:
            if not self.kb.is_dir():
                raise Invalid("The fixed knowledge directory must exist")
            if self.state.is_relative_to(self.kb):
                raise Invalid("The state directory must be outside the knowledge directory")
        self.state.mkdir(parents=True, exist_ok=True)
        self.model = _text(model, "model", 256, optional=True)
        self.ollama_port = _integer(ollama_port, "Ollama port", 1, 65535)
        self._governance_factory = governance_factory
        self._learner_module = learner
        self._model_factory = model_factory
        self._indexer = indexer or build
        self._operation_lock = threading.Lock()
        self._index_running = False
        self._health_lock = threading.Lock()
        self._health_cache = None
        self._health_at = 0.0
        self._corpus_cache = None
        self._corpus_snapshot = None
        self._progress_path = self.state / "workbench-progress.json"

    def governance(self):
        factory = self._governance_factory
        if factory is None:
            from .governance import Governance
            factory = Governance
        return factory(self.state)

    def learner(self):
        if self._learner_module is None:
            from . import learning
            self._learner_module = learning
        return self._learner_module

    def job_list(self):
        return self.learner().jobs(self.state)

    def _active_jobs(self):
        return [job for job in self.job_list() if str(job.get("status", "")).lower() in ACTIVE_JOBS]

    def _emit_index(self, stage, documents, counts, sample):
        atomic_json(self._progress_path, {
            "stage": stage, "documents": documents, "predicates": counts,
            "updated_at": time.time(),
        })

    def reindex(self):
        with self._operation_lock:
            if self.kb is None:
                raise Invalid("No knowledge directory was fixed at startup; restart with --kb")
            if self._index_running or (self.state / "index.lock").exists():
                raise Invalid("An index build is already active")
            if self._active_jobs():
                raise Invalid("Cancel or finish the active learning job before re-indexing")
            self._index_running = True
            self._emit_index("starting", 0, {}, None)

            def worker():
                try:
                    self._indexer(self.kb, self.state, progress=self._emit_index)
                except Exception as exc:
                    atomic_json(self._progress_path, {
                        "stage": "failed", "error": str(exc)[:2000],
                        "updated_at": time.time(),
                    })
                finally:
                    self._index_running = False

            threading.Thread(target=worker, daemon=True, name="gkif-studio-index").start()
        return {"started": True, "mount": str(self.kb)}

    def status(self):
        current = _read_optional(self.state / "current.json", {})
        snapshot = current.get("snapshot")
        if snapshot != self._corpus_snapshot:
            self._corpus_cache = None
            self._corpus_snapshot = snapshot
        if snapshot and self._corpus_cache is None:
            try:
                with closing(Engine(self.state)) as engine:
                    self._corpus_cache = engine.status()
            except (Invalid, OSError, ValueError, KeyError) as exc:
                self._corpus_cache = {"error": str(exc)}
        try:
            with closing(self.governance()) as governance:
                status = governance.status()
        except (Invalid, OSError, ValueError, KeyError) as exc:
            status = {"snapshot": snapshot, "counts": {}, "notice": str(exc), "available": False}
        return {
            "version": __version__,
            "mount": {"configured": self.kb is not None, "path": str(self.kb) if self.kb else None},
            "current": current,
            "corpus": self._corpus_cache or {},
            "index": {
                **_read_optional(self._progress_path, {"stage": "idle"}),
                "running": self._index_running or (self.state / "index.lock").exists(),
            },
            "governance": status,
            "jobs": self.job_list()[:30],
            "default_model": self.model,
            "ollama_port": self.ollama_port,
            "trust_notice": TRUST_NOTICE,
        }

    def model_status(self, refresh=False):
        with self._health_lock:
            if not refresh and self._health_cache is not None and time.monotonic() - self._health_at < 10:
                return self._health_cache
            factory = self._model_factory
            if factory is None:
                from .local_model import OllamaClient
                factory = OllamaClient
            try:
                result = factory(port=self.ollama_port, timeout=8).doctor()
            except Exception as exc:
                result = {"ok": False, "models": [], "error": str(exc)[:2000]}
            result = {
                **result, "default_model": self.model,
                "endpoint": "http://127.0.0.1:" + str(self.ollama_port),
            }
            self._health_cache = result
            self._health_at = time.monotonic()
            return result

    def get(self, path, query):
        def q(name, default=""):
            return query.get(name, default)

        if path == "/api/status":
            return self.status()
        if path == "/api/model":
            return self.model_status(q("refresh") == "1")
        if path == "/api/jobs":
            return {"jobs": self.job_list()}
        if path == "/api/job":
            return self.learner().job_status(self.state, _text(q("id"), "job ID", 256))
        if path in {"/api/search", "/api/evidence"}:
            with closing(Engine(self.state, q("snapshot") or None)) as engine:
                if path == "/api/search":
                    return engine.search(_text(q("query"), "query", 1000), _integer(q("limit", 20), "limit", 1, 30))
                return engine.evidence(_text(q("id"), "passage ID", 256))
        with closing(self.governance()) as governance:
            if path == "/api/schemas":
                return governance.schemas()
            if path == "/api/schema":
                return governance.schema(_text(q("id"), "schema ID", 256))
            if path == "/api/candidates":
                status = q("status", "all")
                if status not in {"all", "pending", "accepted", "rejected", "stale"}:
                    raise Invalid("Unknown candidate filter")
                return governance.candidates(
                    status=status, limit=_integer(q("limit", 100), "limit", 1, 100),
                    offset=_integer(q("offset", 0), "offset", 0, 10000000),
                )
            if path == "/api/candidate":
                return governance.candidate(_text(q("id"), "candidate ID", 256))
            if path == "/api/graph":
                layer, scope = q("layer", "domain"), q("scope", "all")
                if layer not in {"domain", "evidence", "investigation"}:
                    raise Invalid("Unknown graph layer")
                if scope not in {"all", "candidate", "reviewed"}:
                    raise Invalid("Unknown graph scope")
                return governance.graph(layer=layer, scope=scope, limit=_integer(q("limit", 180), "limit", 10, 300))
            if path == "/api/resolve":
                return governance.resolve(_text(q("query"), "query", 1000), limit=30)
            if path == "/api/runs":
                return governance.runs() if hasattr(governance, "runs") else {"runs": []}
        raise KeyError("Unknown API endpoint")

    def post(self, path, data):
        if path == "/api/reindex":
            _fields(data, ())
            return self.reindex()
        if path == "/api/learn":
            _fields(data, ("model", "mode", "schema_id", "max_passages", "discovery_passages"), ("model",))
            mode = data.get("mode", "full")
            if mode not in {"full", "extract"}:
                raise Invalid("Learning mode must be full or extract")
            schema_id = _text(data.get("schema_id"), "schema ID", 256, optional=True)
            if mode == "extract" and not schema_id:
                raise Invalid("An exact schema proposal or release is required for extraction")
            with self._operation_lock:
                if self._index_running or (self.state / "index.lock").exists():
                    raise Invalid("Wait for the index build before starting extraction")
                if not (self.state / "current.json").exists():
                    raise Invalid("Index a knowledge directory before starting extraction")
                return self.learner().start_learning(
                    self.state, _text(data["model"], "model", 256),
                    mode=mode, schema_id=schema_id,
                    max_passages=_integer(data.get("max_passages", 100), "max_passages", 0, 5000),
                    discovery_passages=_integer(data.get("discovery_passages", 24), "discovery_passages", 1, 100),
                    port=self.ollama_port,
                )
        if path == "/api/cancel":
            _fields(data, ("job_id",), ("job_id",))
            return self.learner().cancel_job(self.state, _text(data["job_id"], "job ID", 256))
        with closing(self.governance()) as governance:
            if path == "/api/schema":
                _fields(data, ("payload", "parent_schema_id", "snapshot"), ("payload", "snapshot"))
                parent = _text(data.get("parent_schema_id"), "parent schema ID", 256, optional=True)
                if parent:
                    governance.schema(parent)
                return governance.stage_schema(
                    data["payload"], _text(data["snapshot"], "snapshot", 256),
                    {"method": "studio_manual_proposal", "parent_schema_id": parent},
                )
            if path == "/api/extraction":
                _fields(data, ("payload", "schema_id", "snapshot", "passage_ids"), ("payload", "schema_id", "snapshot", "passage_ids"))
                passage_ids = data["passage_ids"]
                if not isinstance(passage_ids, list) or not passage_ids or len(passage_ids) > 100:
                    raise Invalid("Select between one and 100 captured passages")
                passage_ids = [_text(value, "passage ID", 256) for value in passage_ids]
                return governance.stage_extraction(
                    _text(data["schema_id"], "schema ID", 256),
                    _text(data["snapshot"], "snapshot", 256), data["payload"],
                    {"method": "studio_manual_proposal"},
                    allowed_passage_ids=passage_ids,
                )
            if path in {"/api/review-schema", "/api/review-candidate"}:
                allowed = {"id", "expected_revision", "reviewer", "decision", "reason"}
                if path == "/api/review-candidate":
                    allowed |= {"subject_id", "object_id", "valid_from", "valid_to", "permitted_use"}
                _fields(data, allowed, ("id", "expected_revision", "reviewer", "decision", "reason"))
                decision = data["decision"]
                decisions = {"accept", "reject", "retire"} if path == "/api/review-schema" else {"accept", "reject", "withdraw"}
                if decision not in decisions:
                    raise Invalid("Unknown decision for this record type")
                args = {
                    "id": _text(data["id"], "record ID", 256),
                    "expected_revision": _integer(data["expected_revision"], "expected revision", 0, 1000000000),
                    "reviewer": _text(data["reviewer"], "reviewer label", 160),
                    "decision": decision,
                    "reason": _text(data["reason"], "review reason", 4000),
                }
                record_id = args.pop("id")
                if path == "/api/review-schema":
                    return governance.review_schema(record_id, **args)
                for key in ("subject_id", "object_id", "valid_from", "valid_to"):
                    args[key] = _text(data.get(key), key, 300 if key.endswith("_id") else 100, optional=True)
                if data.get("permitted_use", "source_statement") != "source_statement":
                    raise Invalid("This release supports reviewed source statements only")
                args["permitted_use"] = "source_statement"
                return governance.review_candidate(record_id, **args)
            if path == "/api/publish":
                _fields(data, ("reviewer", "expected_snapshot"), ("reviewer", "expected_snapshot"))
                return governance.publish(
                    reviewer=_text(data["reviewer"], "reviewer label", 160),
                    expected_snapshot=_text(data["expected_snapshot"], "expected snapshot", 256),
                )
            if path == "/api/revise-candidate":
                _fields(data, ("id", "expected_revision", "reviewer", "reason"),
                        ("id", "expected_revision", "reviewer", "reason"))
                return governance.revise_candidate(
                    _text(data["id"], "candidate ID", 256),
                    _integer(data["expected_revision"], "expected revision", 0, 1000000),
                    _text(data["reviewer"], "reviewer label", 160),
                    _text(data["reason"], "revision reason", 4000),
                )
            if path == "/api/investigate":
                _fields(data, ("contract", "seed", "as_of", "limit"), ("contract", "seed"))
                return governance.investigate(
                    contract=_text(data["contract"], "contract", 256),
                    seed=_text(data["seed"], "seed entity ID", 1000),
                    as_of=_text(data.get("as_of"), "as_of", 100, optional=True),
                    limit=_integer(data.get("limit", 500), "limit", 1, 5000),
                )
            if path == "/api/replay":
                _fields(data, ("run_id",), ("run_id",))
                return governance.replay(_text(data["run_id"], "run ID", 256))
        raise KeyError("Unknown API endpoint")


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False

    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(15)
        return sock, address


def create_workbench_server(state, kb=None, port=8765, model=None, ollama_port=11434,
                            governance_factory=None, learner=None, model_factory=None, indexer=None):
    """Create a stoppable loopback server without starting background work."""
    app = Workbench(state, kb, model, ollama_port, governance_factory, learner, model_factory, indexer)
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        server_version = "GKIF-Studio"
        sys_version = ""

        def log_message(self, *_):
            pass

        def reply(self, status, data, mime="application/json; charset=utf-8"):
            if not isinstance(data, bytes):
                data = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'self'; style-src 'self'; "
                "connect-src 'self'; img-src 'self' data:; font-src 'self'; "
                "form-action 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
            )
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def allowed(self, write=False):
            host = "127.0.0.1:" + str(self.server.server_port)
            origin = "http://" + host
            if self.headers.get_all("Host") != [host]:
                return False
            origins = self.headers.get_all("Origin", [])
            if write and origins != [origin]:
                return False
            if not write and origins not in ([], [origin]):
                return False
            if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none"):
                return False
            return True

        def authenticated(self):
            values = self.headers.get_all("X-GKIF-Token", [])
            return len(values) == 1 and secrets.compare_digest(values[0], token)

        def location(self):
            if len(self.path) > MAX_PATH:
                raise Invalid("Request path is too long")
            parsed = urlsplit(self.path)
            if parsed.scheme or parsed.netloc or parsed.fragment:
                raise Invalid("Only local relative request paths are accepted")
            pairs = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=20)
            if any(len(values) != 1 for values in pairs.values()):
                raise Invalid("Duplicate query parameters are not accepted")
            return parsed.path, {key: values[0] for key, values in pairs.items()}

        def do_GET(self):
            if not self.allowed():
                self.reply(403, {"error": "Host or origin rejected"})
                return
            try:
                path, query = self.location()
                assets = {
                    "/": ("studio03.html", "text/html; charset=utf-8"),
                    "/studio03.js": ("studio03.js", "text/javascript; charset=utf-8"),
                    "/studio03.css": ("studio03.css", "text/css; charset=utf-8"),
                }
                if path in assets:
                    filename, mime = assets[path]
                    self.reply(200, (STATIC / filename).read_bytes(), mime)
                    return
                if not self.authenticated():
                    self.reply(403, {"error": "Open the launch URL from the terminal to supply its private token"})
                    return
                self.reply(200, app.get(path, query))
            except KeyError:
                self.reply(404, {"error": "Unknown API endpoint or record"})
            except (Invalid, ValueError, OSError, TypeError) as exc:
                self.reply(400, {"error": str(exc)[:2000]})
            except Exception as exc:
                self.reply(500, {"error": "Workbench operation failed: " + str(exc)[:1000]})

        def do_POST(self):
            if not self.allowed(write=True) or not self.authenticated():
                self.reply(403, {"error": "The launch token and matching Origin are required"})
                return
            try:
                path, query = self.location()
                if query:
                    raise Invalid("POST arguments belong in the JSON body")
                if self.headers.get("Transfer-Encoding"):
                    raise Invalid("Transfer-encoded request bodies are not accepted")
                lengths = self.headers.get_all("Content-Length", [])
                if len(lengths) != 1:
                    raise Invalid("One Content-Length header is required")
                length = _integer(lengths[0], "request size", 0, MAX_BODY)
                if self.headers.get_content_type() != "application/json":
                    self.reply(415, {"error": "Use Content-Type: application/json"})
                    return
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise Invalid("The request body is incomplete")
                data = json.loads(raw.decode("utf-8"), object_pairs_hook=_json_object,
                                  parse_constant=_invalid_constant) if raw else {}
                if not isinstance(data, dict):
                    raise Invalid("The request must be a JSON object")
                self.reply(200, app.post(path, data))
            except KeyError:
                self.reply(404, {"error": "Unknown API endpoint or record"})
            except (Invalid, ValueError, OSError, TypeError, RecursionError) as exc:
                self.reply(400, {"error": str(exc)[:2000]})
            except Exception as exc:
                self.reply(500, {"error": "Workbench operation failed: " + str(exc)[:1000]})

        def do_OPTIONS(self):
            self.reply(405, {"error": "Cross-origin access is not available"})

    server = _Server(("127.0.0.1", _integer(port, "Studio port", 0, 65535)), Handler)
    server.app = app
    server.launch_token = token
    server.launch_url = "http://127.0.0.1:" + str(server.server_port) + "/#token=" + token
    return server


def serve_workbench(state, kb=None, port=8765, open_browser=True, model=None, ollama_port=11434):
    server = create_workbench_server(state, kb, port, model, ollama_port)
    print("GKIF Studio 0.3: " + server.launch_url, flush=True)
    print("Local procedural review, not reviewer authentication. Keep the token private.", flush=True)
    print("Press Ctrl+C to stop. No source files or external services are changed.", flush=True)
    if kb is not None:
        try:
            server.app.reindex()
        except (Invalid, OSError) as exc:
            print("Initial index could not start: " + str(exc), flush=True)
    if open_browser:
        webbrowser.open(server.launch_url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
