"""Generate the fictional microservices estate and its fact ledger.

    py -3.12 experiments/estate_gen.py                      base state
    py -3.12 experiments/estate_gen.py --apply-change-set   the same estate after the change set
    py -3.12 experiments/estate_gen.py --data experiments.estate_data_b    another estate

A data module holds the names, values and change set of one estate. It may name a module with its own
documents (``DOCUMENTS``) and its folder (``ESTATE_FOLDER``); without them the documents below and
``experiments/estate`` are used.

How it works: every document is a function of the fact values. Where a document states a fact, it
contains a marker naming the fact and the form of words. Rendering replaces the marker and records
file and line, so the ledger's references are a product of writing the text, not of searching it.
The output has no random part: the same command always writes the same bytes.
"""

from __future__ import annotations

import argparse
import importlib
import json
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import estate_data  # noqa: E402
from experiments.estate_data import (  # noqa: E402
    COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS,
)

HERE = Path(__file__).resolve().parent
ESTATE_DIR = HERE / "estate"
WRITTEN_ON = "2026-09-14"
REVISED_ON = "2026-11-30"
MARKER = re.compile(r"⟦(#?)([a-z0-9_.\-]+)\|([a-z_]+)(?::([a-z\-]+))?⟧")
NUMBER_WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}


@dataclass(frozen=True)
class Fact:
    """One thing that is true of the estate."""

    id: str
    service: str
    key: str
    type: str
    value: object
    unit: str | None = None
    environment: str | None = None
    version: str | None = None


# ---------------------------------------------------------------- facts

def data_of(estate: Path) -> ModuleType:
    """The data module of an estate folder. A folder without ``estate.json`` is the first estate."""
    record = estate / "estate.json"
    if not record.exists():
        return estate_data
    return importlib.import_module(json.loads(record.read_text(encoding="utf-8"))["data_module"])


def base_facts(source: ModuleType = estate_data) -> dict[str, Fact]:
    """All facts in their original state, by id. What the data leaves out is not a fact of that service."""
    facts: list[Fact] = []
    for name, data in source.SERVICES.items():
        def add(suffix: str, key: str, kind: str, value: object, unit: str | None = None,
                environment: str | None = None, version: str | None = None) -> None:
            if value is None:
                return
            facts.append(Fact(f"{name}.{suffix}", name, key, kind, value, unit, environment, version))

        unit = data.get("timeout_unit", "s")
        add("timeout.production", "request timeout", "duration", data["timeout"][0], unit, "production")
        add("timeout.staging", "request timeout", "duration", data["timeout"][1], unit, "staging")
        add("retries", "retry count", "count", data.get("retries"), "retries")
        add("port", "port", "port", data["port"])
        add("replicas.production", "replicas", "count", data["replicas"], "replicas", "production")
        add("memory_limit", "memory limit", "size", data["memory"], "MiB")
        add("payload_limit", "maximum request size", "size", data.get("payload"), "MiB")
        add("rate_limit", "rate limit", "rate", data.get("rate"), "requests per minute")
        add("version", "service version", "version", data["version"])
        for role, key in (("create", "write endpoint"), ("read", "read endpoint"), ("cancel", "cancel endpoint")):
            if role in data:
                add(f"endpoint.{role}", key, "endpoint", data[role], version=re.search(r"/(v\d+)/", data[role])[1])
        add("owner", "owning team", "owner", data["owner"])
        add("error_code", "timeout error code", "identifier", data["error_code"])
        add("config_key", "timeout configuration key", "identifier", data["config_key"])
        if data["depends"]:
            add("dependencies", "dependencies", "service_list", list(data["depends"]))
        if data["forbidden_caller"]:
            add("forbidden_caller", "forbidden caller", "service", data["forbidden_caller"])
    for suffix, (key, value, unit) in source.PLATFORM_FACTS.items():
        facts.append(Fact(f"platform.{suffix}", "platform", key, "duration", value, unit))
    return {fact.id: fact for fact in facts}


def changed_facts(source: ModuleType = estate_data) -> dict[str, Fact]:
    """All facts after the change set. A fact whose value is None no longer exists, such as a removed endpoint."""
    facts = base_facts(source)
    for fact_id, value, _kind in source.CHANGE_SET:
        old = facts[fact_id]
        if old.value == value:
            raise ValueError(f"change set does not change {fact_id}")
        facts[fact_id] = Fact(old.id, old.service, old.key, old.type, value, old.unit,
                              old.environment, old.version)
    return facts


# ---------------------------------------------------------------- forms of words

LONG_UNITS = {"s": "seconds", "ms": "milliseconds", "min": "minutes", "h": "hours", "d": "days"}


def _list_words(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def state(fact: Fact, form: str, argument: str | None = None) -> str:
    """The words that state ``fact`` in the given form."""
    value = fact.value
    if form == "member":
        return str(argument)
    if form == "list":
        return _list_words(list(value))
    if form == "millis":
        return str(value * {"ms": 1, "s": 1000}[fact.unit])
    if form == "long":
        return f"{value} {LONG_UNITS[fact.unit]}"
    if form == "short":
        return f"{value} {fact.unit}"
    if form == "mebi":
        return f"{value}Mi"
    if form == "compose_size":
        return f"{value}M"
    if form == "bytes":
        return str(value * 1024 * 1024)
    if form == "go":
        return f"{value}{fact.unit}"
    if form == "sec":
        return f"{value} sec" if fact.unit == "s" else f"{value} {fact.unit}"
    if form == "spoken":
        return {30: "half a minute", 60: "one minute"}.get(value, f"{value} seconds")
    if form == "gib":
        return f"{value // 1024} GiB" if value % 1024 == 0 else f"{value} MiB"
    if form == "small_mebi":
        return f"{value}m"
    if form == "per_second":
        return f"{value // 60} requests per second"
    if form == "crew":
        return str(value).split("-", 1)[1].capitalize()
    if form == "again_clause":
        return "does not try again" if value == 0 else f"tries again, up to {NUMBER_WORDS[value]} times"
    if form == "retry_clause":
        return "does not retry" if value == 0 else f"retries up to {NUMBER_WORDS[value]} times"
    if form == "retry_cell":
        return "0 (does not retry)" if value == 0 else str(value)
    if form == "thousands":
        return f"{value:,}"
    if form == "path":
        return str(value).split(" ", 1)[1]
    if form == "team_words":
        return "Team " + str(value).split("-", 1)[1].capitalize()
    if form == "title":
        return str(value).replace("-", " ").title()
    if form == "clock":
        whole = fact.unit == "s" and value >= 60 and value % 60 == 0
        return f"{value // 60} minutes" if whole else f"{value} {LONG_UNITS[fact.unit]}"
    if form == "retry_noun":
        return "no retries" if value == 0 else "1 retry" if value == 1 else f"{value} retries"
    if form == "req_min":
        return f"{value} req/min"
    if form == "engineering":
        return str(value).split("-", 1)[0].capitalize() + " Engineering"
    if form == "colon_path":
        return re.sub(r"\{(\w+)\}", r":\1", str(value).split(" ", 1)[1])
    if form == "gi":
        return f"{value / 1024:g}Gi"
    if form == "gibi":
        return f"{value / 1024:g} GiB"
    if form == "megabytes":
        return f"{value}MB"
    if form == "small_megabytes":
        return f"{value}mb"
    if form == "django_path":
        return re.sub(r"\{(\w+)\}", r"<\1>", str(value).split(" ", 1)[1].lstrip("/"))
    if form == "plain":
        return str(value)
    raise ValueError(f"unknown form {form!r} for {fact.id}")


def render(template: str, facts: dict[str, Fact], path: str) -> tuple[str, dict[str, list[dict]]]:
    """Replace markers with words. Returns the text and, per fact id, where it was stated."""
    stated: dict[str, list[dict]] = {}
    lines = []
    for number, line in enumerate(template.split("\n"), start=1):
        def put(match: re.Match[str], number: int = number) -> str:
            _, fact_id, form, argument = match.groups()
            # "noted" records a statement whose words another marker on the same line has written.
            words = state(facts[fact_id], argument or "plain" if form == "noted" else form, argument)
            entry = {"file": path, "line": number, "text": words, "form": form}
            if entry not in stated.setdefault(fact_id, []):
                stated[fact_id].append(entry)
            return "" if form == "noted" else words

        # In JSON a marker with '#' stands for a bare number, so its quotes go too.
        line = re.sub(r'"(⟦#[^⟧]+⟧)"', r"\1", line)
        lines.append(MARKER.sub(put, line))
    return "\n".join(lines), stated


def m(fact_id: str, form: str = "plain", argument: str | None = None, number: bool = False) -> str:
    """A marker for use inside a template."""
    suffix = f":{argument}" if argument else ""
    return f"⟦{'#' if number else ''}{fact_id}|{form}{suffix}⟧"


# ---------------------------------------------------------------- machine-readable sources

def url_variable(service: str) -> str:
    return service.upper().replace("-", "_") + "_URL"


def environment_values(name: str, environment: str) -> list[tuple[str, str]]:
    """Environment variables of a service: its own settings, then one address per dependency."""
    data = SERVICES[name]
    return [
        (data["config_key"], m(f"{name}.timeout.{environment}", "millis")),
        (f"{data['prefix']}_MAX_RETRIES", m(f"{name}.retries")),
        (f"{data['prefix']}_LOG_LEVEL", "info" if environment == "production" else "debug"),
    ]


def dependencies(name: str, facts: dict[str, Fact]) -> list[str]:
    fact = facts.get(f"{name}.dependencies")
    return list(fact.value) if fact else []


def dependency_url(name: str, target: str) -> str:
    return f"http://{m(f'{name}.dependencies', 'member', target)}:{m(f'{target}.port')}"


def config_key_marker(name: str, key: str) -> str:
    return m(f"{name}.config_key") if key == SERVICES[name]["config_key"] else key


def compose_file(name: str, environment: str, facts: dict[str, Fact]) -> str:
    port = m(f"{name}.port")
    lines = ["services:", f"  {name}:", f"    image: {REGISTRY}/{name}:{m(f'{name}.version')}",
             "    ports:", f'      - "{port}:{port}"', "    environment:"]
    for key, value in environment_values(name, environment):
        lines.append(f'      {config_key_marker(name, key)}: "{value}"')
    for target in dependencies(name, facts):
        lines.append(f"      {url_variable(target)}: {dependency_url(name, target)}")
    replicas = m(f"{name}.replicas.production") if environment == "production" else "1"
    lines += ["    deploy:", f"      replicas: {replicas}", "      resources:", "        limits:",
              f"          memory: {m(f'{name}.memory_limit', 'compose_size')}", ""]
    return "\n".join(lines)


def deployment_file(name: str, environment: str, facts: dict[str, Fact]) -> str:
    replicas = m(f"{name}.replicas.production") if environment == "production" else "1"
    lines = ["apiVersion: apps/v1", "kind: Deployment", "metadata:", f"  name: {name}",
             f"  namespace: {environment}", "  labels:", f"    app: {name}",
             f"    team: {m(f'{name}.owner')}", "spec:", f"  replicas: {replicas}", "  selector:",
             "    matchLabels:", f"      app: {name}", "  template:", "    metadata:", "      labels:",
             f"        app: {name}", "    spec:", "      containers:", f"        - name: {name}",
             f"          image: {REGISTRY}/{name}:{m(f'{name}.version')}", "          ports:",
             f"            - containerPort: {m(f'{name}.port')}", "          env:"]
    pairs = [(config_key_marker(name, key), f'"{value}"') for key, value in environment_values(name, environment)]
    pairs += [(url_variable(target), dependency_url(name, target)) for target in dependencies(name, facts)]
    for key, value in pairs:
        lines += [f"            - name: {key}", f"              value: {value}"]
    lines += ["          resources:", "            limits:",
              f"              memory: {m(f'{name}.memory_limit', 'mebi')}", ""]
    return "\n".join(lines)


def kubernetes_service_file(name: str, environment: str) -> str:
    port = m(f"{name}.port")
    return "\n".join(["apiVersion: v1", "kind: Service", "metadata:", f"  name: {name}",
                      f"  namespace: {environment}", "spec:", "  selector:", f"    app: {name}", "  ports:",
                      "    - name: http", f"      port: {port}", f"      targetPort: {port}", ""])


def openapi_document(name: str, number: bool) -> dict:
    """The API description as nested data. ``number`` marks numeric values for the JSON writer."""
    data = SERVICES[name]
    title = name.replace("-", " ").title()

    def operation(role: str, summary: str) -> tuple[str, dict]:
        method = data[role].split(" ")[0].lower()
        return m(f"{name}.endpoint.{role}", "path"), {method: {
            "operationId": f"{role}{title.split(' ')[0]}Record",
            "summary": summary,
            "responses": {
                "200": {"description": "The request was handled."},
                "429": {"description": "The caller is over its rate limit."},
                "504": {"description": f"No reply in time, error {m(f'{name}.error_code')}."},
            },
        }}

    return {
        "openapi": "3.0.3",
        "info": {"title": title, "version": m(f"{name}.version"),
                 "x-owner": m(f"{name}.owner")},
        "servers": [{"url": f"http://{name}:{m(f'{name}.port')}"}],
        "x-rate-limit-per-minute": m(f"{name}.rate_limit", number=number),
        "x-max-request-bytes": m(f"{name}.payload_limit", "bytes", number=number),
        "paths": dict([operation("create", "Create or replace a record"),
                       operation("read", "Read one record")]),
    }


def to_yaml(value: object, indent: int = 0) -> list[str]:
    """Write nested dicts and lists in the plain YAML subset used throughout the estate."""
    pad = "  " * indent
    lines: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            shown = f'"{key}"' if str(key).isdigit() else key
            if isinstance(item, (dict, list)):
                lines.append(f"{pad}{shown}:")
                lines += to_yaml(item, indent + 1)
            else:
                lines.append(f"{pad}{shown}: {item}")
    elif isinstance(value, list):
        for item in value:
            if not isinstance(item, (dict, list)):
                lines.append(f"{pad}- {item}")
                continue
            inner = to_yaml(item, indent + 1)
            lines.append(f"{pad}- {inner[0].strip()}")
            lines += inner[1:]
    return lines


def openapi_yaml(name: str) -> str:
    return "\n".join(to_yaml(openapi_document(name, number=False))) + "\n"


def openapi_json(name: str) -> str:
    return json.dumps(openapi_document(name, number=True), indent=2, ensure_ascii=False) + "\n"


def codeowners_file(repo: str) -> str:
    lines = [f"# Owners of {repo}. The last matching line wins."]
    for name in REPOS[repo]:
        lines.append(f"/services/{name}/ @{ORG}/{m(f'{name}.owner')}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- code

def placeholders(message: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", message)


def python_handler(name: str) -> str:
    data = SERVICES[name]
    code2, message2 = data["second_error"]
    args1, args2 = placeholders(data["timeout_error"]), placeholders(message2)
    return f'''"""Request handling for {name}."""

import os

WRITE_ROUTE = "{m(f"{name}.endpoint.create", "path")}"
READ_ROUTE = "{m(f"{name}.endpoint.read", "path")}"


class RequestFailed(Exception):
    """Raised with a message that starts with an error code."""


def deadline_ms() -> int:
    """How long one request may take. Set per environment in the deployment files."""
    return int(os.environ["{m(f"{name}.config_key")}"])


def fail_on_deadline({", ".join(args1)}):
    if elapsed_ms >= deadline_ms():
        raise RequestFailed(f"{m(f"{name}.error_code")}: {data["timeout_error"]}")


def refuse({", ".join(args2)}):
    raise RequestFailed(f"{code2}: {message2}")
'''


def python_retry(name: str) -> str:
    prefix = SERVICES[name]["prefix"]
    return f'''"""Calls from {name} to other services."""

import os


def call_with_repeats(send, request):
    """Send a request, repeating it as often as the deployment allows."""
    repeats = int(os.environ["{prefix}_MAX_RETRIES"])
    for attempt in range(repeats + 1):
        reply = send(request)
        if reply is not None:
            return reply
    raise TimeoutError(f"{prefix} call gave up after {{repeats}} repeats")
'''


def typescript_handler(name: str) -> str:
    data = SERVICES[name]
    code2, message2 = data["second_error"]

    def parameters(message: str) -> str:
        return ", ".join(f"{arg}: {'number' if arg == 'elapsedMs' else 'string'}" for arg in placeholders(message))

    def interpolated(message: str) -> str:
        return re.sub(r"\{(\w+)\}", r"${\1}", message)

    return f'''// Request handling for {name}.

export const WRITE_ROUTE = "{m(f"{name}.endpoint.create", "path")}";
export const READ_ROUTE = "{m(f"{name}.endpoint.read", "path")}";

export class RequestFailed extends Error {{}}

/** How long one request may take. Set per environment in the deployment files. */
export function deadlineMs(): number {{
  return Number(process.env.{m(f"{name}.config_key")});
}}

export function failOnDeadline({parameters(data["timeout_error"])}): void {{
  if (elapsedMs >= deadlineMs()) {{
    throw new RequestFailed(`{m(f"{name}.error_code")}: {interpolated(data["timeout_error"])}`);
  }}
}}

export function refuse({parameters(message2)}): never {{
  throw new RequestFailed(`{code2}: {interpolated(message2)}`);
}}
'''


# ---------------------------------------------------------------- human-written originals

def front_matter(title: str) -> str:
    return f"---\ntitle: {title}\norigin: original\nupdated: ⟪date⟫\n---\n\n"


def retry_sentence(name: str, facts: dict[str, Fact], subject: str) -> str:
    """One sentence on repeats, with the reason that fits the current value."""
    clause = m(f"{name}.retries", "retry_clause")
    if facts[f"{name}.retries"].value == 0:
        return f"{subject} {clause} a failed call. {SERVICES[name]['no_retry']}"
    return f"{subject} {clause} when a call fails, waiting a little longer each time."


def dependency_sentence(name: str, facts: dict[str, Fact]) -> str:
    if not dependencies(name, facts):
        return "It calls no other service of ours."
    return f"At run time it calls {m(f'{name}.dependencies', 'list')}."


def caller_sentence(name: str) -> str:
    caller = SERVICES[name]["forbidden_caller"]
    if not caller:
        return ""
    return f"{name} must not be called from {m(f'{name}.forbidden_caller')}."


def service_readme(name: str, facts: dict[str, Fact]) -> str:
    data = SERVICES[name]
    style = list(SERVICES).index(name) % 3
    f = lambda suffix, form="plain": m(f"{name}.{suffix}", form)  # noqa: E731
    head = front_matter(name) + f"# {name}\n\n{data['purpose']}\n\n"
    caller = caller_sentence(name)
    if style == 0:
        return head + f"""## Who looks after it

{f("owner", "team_words")} owns this service. Raise questions in the team's channel, not with individual people.

## Talking to it

The service listens on port {f("port")}. The current release is {f("version")}.

- Write: `{f("endpoint.create")}`
- Read: `{f("endpoint.read")}`

Callers may send up to {f("rate_limit", "thousands")} requests per minute. A request body may be at most {f("payload_limit", "short")}.

## What it needs

{dependency_sentence(name, facts)} {caller}

{retry_sentence(name, facts, "The service")}

## Good to know

{data["quirk"]}
"""
    if style == 1:
        return head + f"""{data["quirk"]}

## At a glance

| Item | Value |
|---|---|
| Owner | {f("owner")} |
| Version | {f("version")} |
| Port | {f("port")} |
| Write endpoint | `{f("endpoint.create")}` |
| Read endpoint | `{f("endpoint.read")}` |
| Rate limit | {f("rate_limit")} requests per minute |
| Largest request body | {f("payload_limit", "short")} |
| Retries | {f("retries", "retry_cell")} |

## Neighbours

{dependency_sentence(name, facts)} {caller}
"""
    return head + f"""## Interface

Version {f("version")} offers two calls. `{f("endpoint.create")}` takes a new record and `{f("endpoint.read")}` returns an existing one. Both are served on port {f("port")}.

Bodies larger than {f("payload_limit", "short")} are refused, and a caller that sends more than {f("rate_limit")} requests per minute is told to slow down.

## Behaviour towards others

{dependency_sentence(name, facts)} {retry_sentence(name, facts, "It")}

{caller}

## Background

{data["quirk"]}

Maintained by {f("owner", "team_words")}.
"""


def service_runbook(name: str, facts: dict[str, Fact]) -> str:
    data = SERVICES[name]
    style = list(SERVICES).index(name) % 3
    f = lambda suffix, form="plain": m(f"{name}.{suffix}", form)  # noqa: E731
    second_code, _ = data["second_error"]
    head = front_matter(f"{name} runbook") + f"# Runbook: {name}\n\n"
    if style == 0:
        return head + f"""## Normal operation

In production the service runs with {f("replicas.production")} replicas, each limited to {f("memory_limit", "short")} of memory. Staging has a single replica.

| Setting | Production | Staging |
|---|---|---|
| Request timeout | {f("timeout.production", "short")} | {f("timeout.staging", "short")} |

The timeout is set with `{f("config_key")}` in the deployment files. The staging value is higher on purpose, because the test data store is slow.

## {f("error_code")} in the log

A request ran out of time. Check, in this order:

1. whether the services it calls are healthy;
2. whether the timeout in the deployment file is still the one in the table above;
3. whether a deployment took place in the last hour.

## Other trouble

{data["trouble"]}

{second_code} is a refusal, not a fault. The request was understood and turned down.
"""
    if style == 1:
        return head + f"""## When you are paged

{data["trouble"]}

## Timeouts

A request to {name} is given {f("timeout.production", "long")} in production. In staging it is given {f("timeout.staging", "long")}, because the machines there are shared. The key is `{f("config_key")}`. When the time is up the log shows {f("error_code")}.

{retry_sentence(name, facts, "The service")}

## Capacity

Production runs {f("replicas.production")} replicas. The memory limit per replica is {f("memory_limit", "short")}. If replicas are restarted for memory, collect a heap report before raising the limit.

## Codes

- {f("error_code")}: out of time, see above.
- {second_code}: the request was refused. Nothing needs to be restarted.
"""
    return head + f"""## Facts for the night shift

- Request timeout, production: {f("timeout.production", "short")}
- Request timeout, staging: {f("timeout.staging", "short")}
- Replicas in production: {f("replicas.production")}
- Memory limit per replica: {f("memory_limit", "short")}
- Port: {f("port")}

## Symptoms

**{f("error_code")}** means that a request took longer than `{f("config_key")}` allows. Look at the slowest neighbour first. Raising the timeout hides the cause and moves the queue to the caller.

**{second_code}** means that the request was refused for a reason given in the message.

{data["trouble"]}

## Handing over

Tell {f("owner", "team_words")} the next working day, even if the problem went away by itself.
"""


def adr_deadlines(facts: dict[str, Fact]) -> str:
    q, d = "quenby-identity", "lindrop-dispatch"
    return front_matter("ADR 7, separate timeouts per environment") + f"""# ADR 7: separate timeouts per environment

Status: accepted

## Context

Production and staging used the same request timeouts. Staging shares its machines, so tests failed there for reasons that had nothing to do with the change under test.

## Decision

Every service has two request timeouts, one for production and one for staging. The staging value is the longer one. For example, {q} is given {m(f"{q}.timeout.production", "long")} in production and {m(f"{q}.timeout.staging", "long")} in staging. {d} depends on carriers, so it is given {m(f"{d}.timeout.production", "long")} in production and {m(f"{d}.timeout.staging", "long")} in staging.

A document that quotes a timeout must say which environment it means.

## Consequences

A test that passes in staging does not show that production is fast enough. Load tests therefore run with production values.
"""


def adr_ledger(facts: dict[str, Fact]) -> str:
    return front_matter("ADR 11, who may write to the ledger") + f"""# ADR 11: who may write to the ledger

Status: accepted

## Context

Returned goods sometimes lead to a payment. The first design of the returns service booked that payment itself. Two bookings for one parcel were the result, because the refund service had booked it as well.

## Decision

marrow-ledger must not be called from {m("marrow-ledger.forbidden_caller")}. The returns service opens a claim with casselyn-refunds, and only the refund service asks the ledger to book money for a claim.

marrow-ledger {m("marrow-ledger.retries", "retry_clause")} on its own account. The caller decides whether to repeat a booking.

## Consequences

The returns service cannot say whether money was paid. It can only name the claim.
"""


def adr_edge(facts: dict[str, Fact]) -> str:
    return front_matter("ADR 14, what the gateway may call") + f"""# ADR 14: what the gateway may call

Status: accepted

## Context

The gateway grew direct calls to internal helpers. Each one made the public entrance depend on something merchants never see.

## Decision

The gateway talks only to services with a merchant-facing interface.

- varnholt-pricing must not be called from {m("varnholt-pricing.forbidden_caller")}. Prices reach merchants through the order service.
- ospry-notify must not be called from {m("ospry-notify.forbidden_caller")}. Messages are sent by the service that knows why they are sent.

The gateway {m("thrushgate.retries", "retry_clause")}. {SERVICES["thrushgate"]["no_retry"]}

## Consequences

Adding a public function means adding it to a merchant-facing service first.
"""


def incident_review(facts: dict[str, Fact]) -> str:
    return front_matter("Incident review, the May pickup backlog") + f"""# Incident review: the May pickup backlog

Date of the incident: 6 May 2026

## Summary

For most of an afternoon no pickup slots were confirmed. Orders were accepted, labels were not printed. No parcel was lost.

## What happened

One carrier stopped answering. lindrop-dispatch waited the full {m("lindrop-dispatch.timeout.production", "long")} for each request in production, and it {m("lindrop-dispatch.retries", "retry_clause")}, so every parcel held a connection for a long time. With only {m("lindrop-dispatch.replicas.production")} replicas in production there was soon no connection left for the healthy carriers.

The log was full of {m("lindrop-dispatch.error_code")}. The person on call read it as a fault in the service and restarted it, which emptied the queue view but not the queue.

## What we learned

- The error names the carrier. Read it before restarting anything.
- Switching the carrier off on the routing page ended the incident within minutes.
- A restart is not a remedy for a slow neighbour.

## Actions

- The runbook now begins with the routing page.
- The page was not acknowledged within the agreed {m("platform.acknowledge_time", "long")}. The on-call guide has been rewritten.
"""


def on_call_guide(facts: dict[str, Fact]) -> str:
    rows = "\n".join(f"| {name} | {m(f'{name}.owner')} | {m(f'{name}.error_code')} | {m(f'{name}.port')} |"
                     for name in SERVICES)
    return front_matter("On-call guide") + f"""# On-call guide

## The first minutes

Acknowledge a page within {m("platform.acknowledge_time", "long")}. If nobody has acknowledged it after {m("platform.escalation_time", "long")}, it goes to the owning team's lead.

Read the error code before you act. Its first letters name the service that wrote the line, which is not always the service that is at fault.

## Who owns what

| Service | Owner | Timeout code | Port |
|---|---|---|---|
{rows}

## Evidence

Logs are kept for {m("platform.log_retention", "long")}. Copy what you need into the incident record on the same day.

## After a deployment

A new release is watched for {m("platform.soak_time", "long")} before the next one may start. This applies to every service, including small ones.
"""


def service_directory(facts: dict[str, Fact]) -> str:
    rows = []
    for name, data in SERVICES.items():
        calls = m(f"{name}.dependencies", "list") if dependencies(name, facts) else "none"
        rows.append(f"| {name} | {data['nickname']} | {m(f'{name}.version')} | {calls} |")
    table = "\n".join(rows)
    rules = "\n".join(f"- {caller_sentence(name)}" for name in SERVICES if SERVICES[name]["forbidden_caller"])
    teams = "\n".join(f"- {team}: {work}" for team, work in TEAMS.items())
    return front_matter("Service directory") + f"""# Service directory

{COMPANY} runs ten services in four repositories. This page says what each one is called in conversation and what it calls.

| Service | Also called | Version | Calls |
|---|---|---|---|
{table}

## Calls that are not allowed

{rules}

## Teams

{teams}
"""


def limits_page(facts: dict[str, Fact]) -> str:
    first = "\n".join(
        f"| {name} | {m(f'{name}.rate_limit')} | {m(f'{name}.payload_limit', 'short')} | "
        f"{m(f'{name}.memory_limit', 'short')} | {m(f'{name}.retries', 'retry_cell')} |" for name in SERVICES)
    second = "\n".join(
        f"| {name} | {m(f'{name}.timeout.production', 'short')} | {m(f'{name}.timeout.staging', 'short')} |"
        for name in SERVICES)
    return front_matter("Limits and timeouts") + f"""# Limits and timeouts

The deployment files and API descriptions are what the machines use. This page repeats the values for planning.

## Limits

| Service | Rate limit (requests per minute) | Largest request body | Memory limit | Retries |
|---|---|---|---|---|
{first}

## Request timeouts

| Service | Production | Staging |
|---|---|---|
{second}
"""


# ---------------------------------------------------------------- putting it together

def templates(facts: dict[str, Fact]) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files: dict[str, str] = {}
    for repo, names in REPOS.items():
        files[f"{repo}/CODEOWNERS"] = codeowners_file(repo)
        for name in names:
            data, base = SERVICES[name], f"{repo}/services/{name}"
            files[f"{base}/README.md"] = service_readme(name, facts)
            files[f"{base}/docs/runbook.md"] = service_runbook(name, facts)
            if list(SERVICES).index(name) % 2 == 0:
                files[f"{base}/openapi.yaml"] = openapi_yaml(name)
            else:
                files[f"{base}/openapi.json"] = openapi_json(name)
            for environment in ("production", "staging"):
                if data["manifest"] == "compose":
                    path = f"{base}/deploy/docker-compose.{environment}.yml"
                    files[path] = compose_file(name, environment, facts)
                else:
                    folder = f"{base}/deploy/{environment}"
                    files[f"{folder}/deployment.yaml"] = deployment_file(name, environment, facts)
                    files[f"{folder}/service.yaml"] = kubernetes_service_file(name, environment)
            if data["language"] == "py":
                files[f"{base}/src/handler.py"] = python_handler(name)
                files[f"{base}/src/calls.py"] = python_retry(name)
            else:
                files[f"{base}/src/handler.ts"] = typescript_handler(name)
    pages: dict[str, Callable[[dict[str, Fact]], str]] = {
        "adr/0007-timeouts-per-environment.md": adr_deadlines,
        "adr/0011-who-may-write-to-the-ledger.md": adr_ledger,
        "adr/0014-what-the-gateway-may-call.md": adr_edge,
        "incidents/2026-05-06-pickup-backlog.md": incident_review,
        "on-call-guide.md": on_call_guide,
        "service-directory.md": service_directory,
        "limits-and-timeouts.md": limits_page,
    }
    for path, page in pages.items():
        files[f"platform-docs/{path}"] = page(facts)
    return files


def build(changed: bool, source: ModuleType = estate_data) -> tuple[dict[str, str], dict[str, list[dict]]]:
    """All files (path below the estate folder) and all statements, for one state of the estate."""
    write = importlib.import_module(source.DOCUMENTS).templates if hasattr(source, "DOCUMENTS") else templates
    written_on, revised_on = getattr(source, "DATES", (WRITTEN_ON, REVISED_ON))
    before = base_facts(source)
    old_templates = write(before)
    facts = changed_facts(source) if changed else before
    files: dict[str, str] = {}
    statements: dict[str, list[dict]] = {fact_id: [] for fact_id in facts}
    for path, template in sorted(write(facts).items()):
        full = f"repos/{path}"
        text, stated = render(template, facts, full)
        old_text, _ = render(old_templates[path], before, full)
        files[full] = text.replace("⟪date⟫", written_on if text == old_text else revised_on)
        for fact_id, entries in stated.items():
            statements[fact_id] += entries
    return files, statements


def ledger(changed: bool, source: ModuleType = estate_data) -> dict:
    """The fact ledger as data. After the change set, each changed fact keeps its previous value."""
    _, statements = build(changed, source)
    before = base_facts(source)
    entries = []
    for fact in (changed_facts(source) if changed else before).values():
        old = before[fact.id]
        entries.append({
            "id": fact.id, "service": fact.service, "key": fact.key, "type": fact.type,
            "value": fact.value, "unit": fact.unit,
            "scope": {"environment": fact.environment, "version": fact.version},
            "previous_value": old.value if old.value != fact.value else None,
            "stated_in": statements[fact.id],
        })
    return {"state": "changed" if changed else "base", "facts": entries}


def change_records(source: ModuleType = estate_data) -> list[dict]:
    """What the change set altered and which files state it before or afterwards."""
    before, after = base_facts(source), changed_facts(source)
    _, statements = build(True, source)
    _, old_statements = build(False, source)
    return [{
        "fact_id": fact_id, "kind": kind, "service": after[fact_id].service, "key": after[fact_id].key,
        "old_value": before[fact_id].value, "new_value": value, "unit": after[fact_id].unit,
        "files": sorted({entry["file"] for entry in statements[fact_id] + old_statements[fact_id]}),
    } for fact_id, value, kind in source.CHANGE_SET]


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def write_estate(target: Path, changed: bool, source: ModuleType = estate_data) -> None:
    """Write ``repos/``, ``ledger.json`` and, after the change set, ``changes.json``.

    An estate other than the first also gets ``estate.json``, which names its data module.
    """
    files, _ = build(changed, source)
    repos = target / "repos"
    if repos.exists():
        shutil.rmtree(repos)
    for path, text in files.items():
        destination = target / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(text.encode("utf-8"))
    write_json(target / "ledger.json", ledger(changed, source))
    if source is not estate_data:
        write_json(target / "estate.json", {"data_module": source.__name__, "company": source.COMPANY})
    if changed:
        write_json(target / "changes.json", change_records(source))
    else:
        (target / "changes.json").unlink(missing_ok=True)


def file_types(files: dict[str, str]) -> dict[str, int]:
    """Number of files by extension, where a name without one, such as CODEOWNERS, is a type of its own."""
    counts: dict[str, int] = {}
    for path in files:
        name = path.rsplit("/", 1)[1]
        kind = "CODEOWNERS" if name == "CODEOWNERS" else name.rsplit(".", 1)[-1]
        counts[kind] = counts.get(kind, 0) + 1
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply-change-set", action="store_true")
    parser.add_argument("--force", action="store_true",
                        help="write the base state again although the change set was already applied")
    parser.add_argument("--data", default="experiments.estate_data", help="module with the estate's names and values")
    parser.add_argument("--out", type=Path, help="default: the folder that belongs to the data module")
    args = parser.parse_args()
    source = importlib.import_module(args.data)
    args.out = args.out or HERE / getattr(source, "ESTATE_FOLDER", "estate")
    if args.out.exists() and any(args.out.iterdir()) and data_of(args.out) is not source:
        parser.error(f"{args.out} belongs to another estate")
    if not args.apply_change_set and (args.out / "changes.json").exists() and not args.force:
        print("The change set has already been applied here. Use --force to go back to the base state.")
        return 1
    write_estate(args.out, args.apply_change_set, source)
    files, _ = build(args.apply_change_set, source)
    print(json.dumps({"state": "changed" if args.apply_change_set else "base", "services": len(source.SERVICES),
                      "repositories": len({path.split("/")[1] for path in files}), "files": len(files),
                      "files_by_type": file_types(files), "facts": len(base_facts(source)),
                      "changes_in_set": len(source.CHANGE_SET)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
