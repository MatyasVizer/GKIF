"""Layout and documents of the second estate. See ``estate_data_b.py``.

Written as a company with other habits would write: every repository has its own layout, settings
live in ConfigMaps with Go-style durations, READMEs carry no front matter, and most documents are
prose. ``templates`` has the same contract as the one in ``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_b import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
from experiments.estate_gen import Fact, m, to_yaml

Facts = dict[str, Fact]
REPO_OF = {name: repo for repo, names in REPOS.items() for name in names}
SHORT = {"production": "prod", "staging": "staging"}


# ---------------------------------------------------------------- helpers

def f(name: str, suffix: str, form: str = "plain") -> str:
    return m(f"{name}.{suffix}", form)


def exists(facts: Facts, name: str, suffix: str) -> bool:
    fact = facts.get(f"{name}.{suffix}")
    return fact is not None and fact.value is not None


def calls(name: str, facts: Facts) -> list[str]:
    return list(facts[f"{name}.dependencies"].value) if exists(facts, name, "dependencies") else []


def in_staging(name: str) -> bool:
    return SERVICES[name]["timeout"][1] is not None


def variable(service: str) -> str:
    return f"{service.upper()}_ADDR"


def address(name: str, target: str, cluster: bool = True) -> str:
    host = m(f"{name}.dependencies", "member", target)
    tail = f".{REPO_OF[target]}.svc.cluster.local" if cluster else f".{REPO_OF[target]}.internal"
    return f"http://{host}{tail}:{f(target, 'port')}"


def placeholders(message: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", message)


def camel(name: str) -> str:
    first, *rest = name.split("_")
    return first + "".join(part.capitalize() for part in rest)


# ---------------------------------------------------------------- settings and manifests

def settings(name: str, environment: str, facts: Facts) -> list[tuple[str, str]]:
    """Environment of a service. Values that a YAML reader would take for numbers are quoted by the caller."""
    rows = [(f(name, "config_key"), f(name, f"timeout.{environment}", "go"))]
    if exists(facts, name, "retries"):
        rows.append(("RETRY_LIMIT", f(name, "retries")))
    if exists(facts, name, "payload_limit"):
        rows.append(("MAX_BODY_SIZE", f(name, "payload_limit", "mebi")))
    if exists(facts, name, "rate_limit"):
        rows.append(("RATE_LIMIT_PER_MINUTE", f(name, "rate_limit")))
    rows.append(("LOG_LEVEL", "warn" if environment == "production" else "debug"))
    return rows


def config_map(name: str, environment: str, facts: Facts) -> str:
    lines = ["apiVersion: v1", "kind: ConfigMap", "metadata:", f"  name: {name}-settings",
             f"  namespace: {REPO_OF[name]}-{SHORT[environment]}", "data:"]
    for key, value in settings(name, environment, facts):
        shown = f'"{value}"' if key in ("RETRY_LIMIT", "RATE_LIMIT_PER_MINUTE") else value
        lines.append(f"  {key}: {shown}")
    lines += [f"  {variable(target)}: {address(name, target)}" for target in calls(name, facts)]
    return "\n".join(lines) + "\n"


def deployment(name: str, environment: str) -> str:
    replicas = f(name, "replicas.production") if environment == "production" else "1"
    return f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  namespace: {REPO_OF[name]}-{SHORT[environment]}
  annotations:
    {ORG}.example/crew: {f(name, "owner")}
spec:
  replicas: {replicas}
  revisionHistoryLimit: 5
  selector:
    matchLabels:
      app.kubernetes.io/name: {name}
  template:
    metadata:
      labels:
        app.kubernetes.io/name: {name}
        app.kubernetes.io/version: {f(name, "version")}
    spec:
      containers:
        - name: main
          image: {REGISTRY}/{REPO_OF[name]}/{name}:{f(name, "version")}
          envFrom:
            - configMapRef:
                name: {name}-settings
          ports:
            - name: http
              containerPort: {f(name, "port")}
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              memory: {f(name, "memory_limit", "mebi")}
"""


def cluster_service(name: str, environment: str) -> str:
    return f"""apiVersion: v1
kind: Service
metadata:
  name: {name}
  namespace: {REPO_OF[name]}-{SHORT[environment]}
spec:
  selector:
    app.kubernetes.io/name: {name}
  ports:
    - name: http
      port: {f(name, "port")}
      targetPort: http
"""


def compose(name: str, environment: str, facts: Facts) -> str:
    """Compose file with the list form of ``environment``."""
    replicas = f(name, "replicas.production") if environment == "production" else "1"
    lines = [f"name: {name}", "", "services:", "  web:",
             f"    image: {REGISTRY}/{name}/{name}:{f(name, 'version')}", "    environment:",
             f"      - APP_ENV={environment}"]
    lines += [f"      - {key}={value}" for key, value in settings(name, environment, facts)]
    lines += [f"      - {variable(target)}={address(name, target, cluster=False)}" for target in calls(name, facts)]
    lines += ["    ports:", f'      - "{f(name, "port")}:{f(name, "port")}"', "    deploy:", f"      replicas: {replicas}",
              f"    mem_limit: {f(name, 'memory_limit', 'small_mebi')}", "    restart: unless-stopped", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- API descriptions and packages

ROLE_TEXT = {"create": ("Create", "201", "Created."), "read": ("Fetch one", "200", "Found."),
             "cancel": ("Withdraw", "204", "Gone.")}


def api_document(name: str, facts: Facts) -> dict:
    """The API description. Calls with the same path share one key, as in every OpenAPI file."""
    by_path: dict[str, dict] = {}
    roles_of: dict[str, list[str]] = {}
    for role, (summary, status, description) in ROLE_TEXT.items():
        if not exists(facts, name, f"endpoint.{role}"):
            continue
        method, path = str(facts[f"{name}.endpoint.{role}"].value).split(" ")
        roles_of.setdefault(path, []).append(role)
        by_path.setdefault(path, {})[method.lower()] = {"summary": summary, "tags": [name], "responses": {
            status: {"description": description},
            "503": {"description": f"Time limit exceeded ({f(name, 'error_code')})."}}}
    paths = {}
    for path, operations in by_path.items():
        first, *others = roles_of[path]
        noted = "".join(m(f"{name}.endpoint.{role}", "noted", "path") for role in others)
        paths[f(name, f"endpoint.{first}", "path") + noted] = operations
    return {"openapi": "3.1.0", "info": {
        "title": SERVICES[name]["nickname"].capitalize(), "version": f(name, "version"),
        "contact": {"name": f(name, "owner")}}, "paths": paths}


def api_yaml(name: str, facts: Facts) -> str:
    return "\n".join(to_yaml(api_document(name, facts))) + "\n"


def api_json(name: str, facts: Facts) -> str:
    return json.dumps(api_document(name, facts), indent=4, ensure_ascii=False) + "\n"


def pyproject(name: str) -> str:
    return f"""[project]
name = "{ORG}-{name}"
version = "{f(name, "version")}"
requires-python = ">=3.12"
dependencies = []

[tool.{ORG}]
crew = "{f(name, "owner")}"
"""


def package_json(name: str) -> str:
    return json.dumps({"name": f"@{ORG}/{name}", "version": f(name, "version"), "private": True, "type": "module",
                       "scripts": {"start": "node src/server.js", "test": "node --test"}},
                      indent=2, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- code

def routes(name: str, facts: Facts) -> list[tuple[str, str]]:
    """Method and path marker of every call a service offers."""
    return [(str(facts[f"{name}.endpoint.{role}"].value).split(" ")[0], f(name, f"endpoint.{role}", "path"))
            for role in ROLE_TEXT if exists(facts, name, f"endpoint.{role}")]


def go_main(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    code2, message2 = data["second_error"]
    handlers = "".join(f'\tmux.HandleFunc("{method} {path}", handle)\n' for method, path in routes(name, facts))

    def function(title: str, code: str, message: str) -> str:
        arguments = [camel(p) for p in placeholders(message)]
        return (f"func {title}({', '.join(arguments)} string) error {{\n"
                f'\treturn fmt.Errorf("{code} {re.sub(r"{\w+}", "%s", message)}", {", ".join(arguments)})\n}}\n')

    return f"""// Command {name} is described in the README beside it.
package main

import (
\t"fmt"
\t"net/http"
\t"os"
\t"time"
)

// deadline reads the time limit from the settings. There is no default on purpose.
func deadline() (time.Duration, error) {{
\treturn time.ParseDuration(os.Getenv("{f(name, "config_key")}"))
}}

{function("errDeadline", f(name, "error_code"), data["timeout_error"])}
{function("errRefused", code2, message2)}
func handle(w http.ResponseWriter, r *http.Request) {{
\tw.WriteHeader(http.StatusNoContent)
}}

func main() {{
\tmux := http.NewServeMux()
{handlers}\tif err := http.ListenAndServe(":{f(name, "port")}", mux); err != nil {{
\t\tfmt.Fprintln(os.Stderr, err)
\t\tos.Exit(1)
\t}}
}}
"""


def python_errors(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    code2, message2 = data["second_error"]
    offered = "".join(f'    ("{method}", "{path}"),\n' for method, path in routes(name, facts))
    table = f"ROUTES = [\n{offered}]\n\n" if offered else ""
    return f'''"""Settings and errors of {name}."""

import logging
import os

log = logging.getLogger("{name}")

TIME_LIMIT = os.environ["{f(name, "config_key")}"]
{table}

def time_limit_exceeded({", ".join(placeholders(data["timeout_error"]))}):
    log.error("{f(name, "error_code")} {re.sub(r"{\w+}", "%s", data["timeout_error"])}", {", ".join(placeholders(data["timeout_error"]))})


def refused({", ".join(placeholders(message2))}):
    log.error("{code2} {re.sub(r"{\w+}", "%s", message2)}", {", ".join(placeholders(message2))})
'''


def javascript_server(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    code2, message2 = data["second_error"]
    offered = "".join(f'  ["{method}", "{path}"],\n' for method, path in routes(name, facts))

    def text(message: str) -> str:
        return re.sub(r"\{(\w+)\}", lambda hit: "${" + camel(hit[1]) + "}", message)

    return f"""import {{ createServer }} from "node:http";

const timeLimit = process.env.{f(name, "config_key")};

export const routes = [
{offered}];

export const timeLimitExceeded = ({{ {", ".join(map(camel, placeholders(data["timeout_error"])))} }}) =>
  new Error(`{f(name, "error_code")} {text(data["timeout_error"])}`);

export const refused = ({{ {", ".join(map(camel, placeholders(message2)))} }}) =>
  new Error(`{code2} {text(message2)}`);

createServer((request, response) => {{
  response.setHeader("x-time-limit", timeLimit);
  response.end();
}}).listen({f(name, "port")});
"""


# ---------------------------------------------------------------- sentences

def crew(name: str) -> str:
    return f"the {f(name, 'owner', 'crew')} crew"


def again(name: str, facts: Facts) -> str:
    """What the service does about a failed call, with the reason that fits the present value."""
    count = facts[f"{name}.retries"].value
    if count == 0:
        return f"{name} {f(name, 'retries', 'again_clause')}. {SERVICES[name]['no_retry']}"
    return f"When a call fails, {name} {f(name, 'retries', 'again_clause')}, before it reports an error."


def reaches_out(name: str, facts: Facts) -> str:
    if not calls(name, facts):
        return f"{name} does not call any of our other services."
    return f"{name} calls {f(name, 'dependencies', 'list')}."


def off_limits(name: str) -> str:
    """The rule on who may not call the service, seen from the caller's side."""
    if not SERVICES[name]["forbidden_caller"]:
        return ""
    return f"{f(name, 'forbidden_caller')} must never call {name}."


# ---------------------------------------------------------------- telemetry: apps/<name>

def telemetry_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    text = f"""# {name}

{data["purpose"]}

Crew: {f(name, "owner", "crew")} · Port: {f(name, "port")} · Release: {f(name, "version")}

"""
    if "create" in data:
        text += f"""## Calls

```http
{f(name, "endpoint.create")}
Content-Type: application/json
```

```http
{f(name, "endpoint.read")}
```

A body of more than {f(name, "payload_limit", "short")} is turned away. One sender gets {f(name, "rate_limit", "per_second")}, counted over a minute.

"""
    text += f"""## Around it

{reaches_out(name, facts)} {off_limits(name)}

{data["habit"]}
"""
    return text


def telemetry_operations(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    if in_staging(name):
        limit = (f"A request may take {f(name, 'timeout.production', 'go')} in production. In staging it may take "
                 f"{f(name, 'timeout.staging', 'go')}.")
    else:
        limit = (f"One step may take {f(name, 'timeout.production', 'go')} in production. We do not run {name} in staging; "
                 "there are no readings there worth checking.")
    second = f"\n{again(name, facts)}\n" if exists(facts, name, "retries") else ""
    return f"""# Operating {name}

## Settings that matter

{limit} The setting is `{f(name, "config_key")}` in the ConfigMap.
{second}
Production has {f(name, "replicas.production")} copies with a memory limit of {f(name, "memory_limit", "mebi")} each.

## {f(name, "error_code")}

Printed when the time is up. The message says what was being done at that moment. Find out what was slow before you change the setting.

## {data["second_error"][0]}

The data was wrong, not the program. Leave the pods alone.

## If something is wrong

{data["trouble"]}
"""


# ---------------------------------------------------------------- billing: one folder per service

def billing_overview(facts: Facts) -> str:
    names = REPOS["billing"]

    def row(title: str, suffix: str, form: str = "plain") -> str:
        cells = [f(n, suffix, form) if exists(facts, n, suffix) else "none" for n in names]
        return f"| {title} | " + " | ".join(cells) + " |"

    table = "\n".join([
        "| | " + " | ".join(names) + " |", "|---|" + "---|" * len(names),
        row("Port", "port"), row("Release", "version"), row("Crew", "owner"), row("Memory limit", "memory_limit", "mebi"),
        row("Body limit", "payload_limit", "short")])
    return f"""# billing

Three programs turn water into money.

{table}

Deployment files are in `deploy/`, one folder per environment. Notes for the person on duty are in `docs/ops/`.
"""


def billing_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    text = f"""# {name}

### What is it?

{data["purpose"]}

### Whom do I ask?

Ask {crew(name)}. Their channel is open to everybody.

"""
    if "create" in data:
        text += f"""### How do I call it?

`{f(name, "endpoint.create")}` creates, `{f(name, "endpoint.read")}` fetches."""
        if exists(facts, name, "endpoint.cancel"):
            text += f" As long as an invoice is a draft, `{f(name, 'endpoint.cancel')}` throws it away."
        text += f" It answers on port {f(name, 'port')}."
        if exists(facts, name, "rate_limit"):
            text += f" Please stay below {f(name, 'rate_limit', 'thousands')} requests a minute."
        text += "\n\n"
    text += f"""### What does it call?

{reaches_out(name, facts)} {again(name, facts)}

"""
    if data["forbidden_caller"]:
        text += f"### Who may not call it?\n\n{off_limits(name)}\n\n"
    return text + f"### What surprises people?\n\n{data['habit']}\n"


def billing_operations(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    rows = f"| production | {f(name, 'timeout.production', 'sec')} | {f(name, 'replicas.production')} |"
    if in_staging(name):
        rows += f"\n| staging | {f(name, 'timeout.staging', 'sec')} | 1 |"
    note = "" if in_staging(name) else "\nThere is no staging copy, because the bank has no test files.\n"
    return f"""# {name} on duty

| Environment | Time limit | Copies |
|---|---|---|
{rows}
{note}
The time limit is `{f(name, "config_key")}`. {f(name, "error_code")} in the log means that it was exceeded.

A copy that needs more than {f(name, "memory_limit", "mebi")} is stopped by the cluster.

**What usually helps**

{data["trouble"]}

**{data["second_error"][0]}** is about the data. Pass it on to the office.
"""


# ---------------------------------------------------------------- field-work: services/<name>

def field_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    head, body = ["Port", "Release", "Crew"], [f(name, "port"), f(name, "version"), f(name, "owner")]
    if exists(facts, name, "rate_limit"):
        head, body = head + ["Requests per minute"], body + [f(name, "rate_limit")]
    if exists(facts, name, "payload_limit"):
        head, body = head + ["Largest body"], body + [f(name, "payload_limit", "short")]
    text = f"""{name}
{"=" * len(name)}

{data["purpose"]}

| {" | ".join(head)} |
|{"---|" * len(head)}
| {" | ".join(body)} |

"""
    if "create" in data:
        text += f"""New ones come in through

    {f(name, "endpoint.create")}

and can be looked up with

    {f(name, "endpoint.read")}

"""
        if exists(facts, name, "endpoint.cancel"):
            text += f"To call one off, use\n\n    {f(name, 'endpoint.cancel')}\n\n"
    return text + f"""{reaches_out(name, facts)} {off_limits(name)}

{data["habit"]}
"""


def field_trouble(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    return f"""When {name} breaks
{"=" * (len(name) + 12)}

1. Read the code at the start of the line. {f(name, "error_code")} stands for "took too long", {data["second_error"][0]} for "was asked for something impossible".
2. In production {name} gives up after {f(name, "timeout.production", "spoken")}, in staging after {f(name, "timeout.staging", "spoken")}. The number comes from `{f(name, "config_key")}`.
3. {again(name, facts)}
4. There should be {f(name, "replicas.production")} copies in production. Count them. A copy that has reached its memory limit of {f(name, "memory_limit", "mebi")} is restarted, which looks like a crash.

{data["trouble"]}

If you are stuck, wake up {crew(name)}.
"""


# ---------------------------------------------------------------- repositories with one service

def single_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    cancel = ""
    if exists(facts, name, "endpoint.cancel"):
        cancel = f"* `{f(name, 'endpoint.cancel')}` to end one\n"
    return f"""# {name}

> {data["purpose"]}

Release {f(name, "version")}, looked after by {crew(name)}.

## For callers

Send requests to port {f(name, "port")}:

* `{f(name, "endpoint.create")}` to start one
* `{f(name, "endpoint.read")}` to look at one
{cancel}
Bodies may be up to {f(name, "payload_limit", "short")} in size, and the rate limit is {f(name, "rate_limit")} requests per minute.

## For the curious

{data["habit"]}

{reaches_out(name, facts)}

## Running it

See [docs/operations.md](docs/operations.md).
"""


def single_operations(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    return f"""# Operations

## Time limits

`{f(name, "config_key")}` decides how long {name} works on one request: {f(name, "timeout.production", "sec")} in production and {f(name, "timeout.staging", "sec")} in staging. Beyond that it logs {f(name, "error_code")} and stops.

## Failed calls

{again(name, facts)}

## Size

{f(name, "replicas.production")} copies run in production. The memory limit is {f(name, "memory_limit", "mebi")} per copy, and it has been reached twice, both times because of a leak and not because of traffic.

## Known trouble

{data["trouble"]}

{data["second_error"][0]} is a correct refusal.
"""


# ---------------------------------------------------------------- platform: shared documents

def shared_head(title: str) -> str:
    shown = f'"{title}"' if ":" in title else title
    return f"---\ntitle: {shown}\naudience: everyone\nlast_reviewed: ⟪date⟫\n---\n\n# {title}\n\n"


def on_duty(facts: Facts) -> str:
    codes = "\n".join(f"- {f(name, 'error_code')}: {name}" for name in SERVICES)
    return shared_head("On duty") + f"""One person is on duty for the whole platform. A shift lasts {m("platform.handover_length", "long")} and ends with a telephone call, not with a message.

## When the pager rings

Answer a page within {m("platform.first_response", "long")}. Answering means saying "I am looking at it". It does not mean having a solution.

## Which program is it?

Each program has its own code for "took too long":

{codes}

The program that prints the code is the one that lost patience. The one that was slow is often its neighbour.

## Things we can get back

Backups are kept for {m("platform.backup_retention", "long")}. Ask for one early, because fetching it takes most of a morning.
"""


def who_does_what(facts: Facts) -> str:
    parts = []
    for team, work in TEAMS.items():
        owned = [name for name in SERVICES if facts[f"{name}.owner"].value == team]
        noted = "".join(m(f"{name}.owner", "noted") for name in owned)
        names = ", ".join(owned) if owned else "nothing at the moment"
        parts.append(f"**{team}** ({work}) looks after {names}.{noted}")
    return shared_head("Who does what") + f"""{COMPANY} has five crews. A crew owns its programs from the first line of code to the last page at night.

{chr(10).join(part + chr(10) for part in parts)}
If a program seems to belong to nobody, it belongs to whoever changed it last until the next meeting.
"""


def who_calls_whom(facts: Facts) -> str:
    lines = "\n".join(f"- {name} → {f(name, 'dependencies', 'list')}" for name in SERVICES if calls(name, facts))
    quiet = ", ".join(name for name in SERVICES if not calls(name, facts))
    rules = "\n".join(f"- {off_limits(name)}" for name in SERVICES if SERVICES[name]["forbidden_caller"])
    return shared_head("Who calls whom") + f"""An arrow means "calls at run time".

{lines}

These call nobody: {quiet}.

## Forbidden

{rules}

The reasons are in `decisions/`. If you need one of these calls, write a new decision; do not just add the address to the settings.
"""


def patience(facts: Facts) -> str:
    rows = []
    for name in SERVICES:
        staging = f(name, "timeout.staging", "go") if in_staging(name) else "not run there"
        rows.append(f"| {name} | {f(name, 'timeout.production', 'go')} | {staging} |")
    table = "\n".join(rows)
    zero = [name for name in SERVICES if exists(facts, name, "retries") and facts[f"{name}.retries"].value == 0]
    zero_text = "\n".join(f"- {name} {f(name, 'retries', 'again_clause')}." for name in zero)
    more = "\n".join(f"- {name} {f(name, 'retries', 'again_clause')}." for name in SERVICES
                     if exists(facts, name, "retries") and name not in zero)
    return shared_head("Patience") + f"""How long each program waits, and what it does after that.

| Program | Time limit in production | Time limit in staging |
|---|---|---|
{table}

Most limits are longer in staging, where everything shares two machines. lathby is the exception: the valves in staging are simulated and answer at once.

## Trying again

These try again:

{more}

These do not:

{zero_text}
"""


def releases(facts: Facts) -> str:
    return shared_head("Releases") + f"""Anyone may release on any working day before three in the afternoon.

There is one exception. Before an invoice run we freeze releases for {m("platform.freeze_length", "long")}. The freeze covers all programs, because we have been surprised by which ones an invoice run depends on.

A release changes the version in three places: the package or image, the API description and the README. The reviewer checks all three.
"""


def decision_valves(facts: Facts) -> str:
    return shared_head("Decision 3: valve orders are sent once") + f"""*Agreed at the March meeting.*

We looked at what happens when an answer from the street gets lost. If the program repeats the order, a valve that had already moved can move again.

Therefore lathby {f("lathby", "retries", "again_clause")}. After {f("lathby", "timeout.production", "spoken")} without an answer in production it reports the order as open, and a person decides.

For the same reason {off_limits("lathby")} Members can ask for a valve to be closed, but a person sends the order.

*What we give up:* a lost answer now always costs a telephone call.
"""


def decision_archive(facts: Facts) -> str:
    return shared_head("Decision 9: the portal stays out of the archive") + f"""*Agreed at the June meeting.*

The first version of the portal asked the archive directly for every chart. One popular evening brought the archive to a halt, and with it the checks that find burst pipes.

{off_limits("ostwick")} The portal shows what the invoices already contain.

ostwick keeps its short time limit of {f("ostwick", "timeout.production", "go")} in production, so that a greedy question hurts only the one who asks. In staging the limit is {f("ostwick", "timeout.staging", "go")}.

*What we give up:* charts are a day old.
"""


def decision_letters(facts: Facts) -> str:
    return shared_head("Decision 12: large bodies only where they are needed") + f"""*Agreed at the September meeting.*

Every program that accepts files needs memory for them, so the limit on the request body is set for each program and not for the platform.

fenwright accepts up to {f("fenwright", "payload_limit", "short")}, since letters may contain scanned pages. tambrel accepts up to {f("tambrel", "payload_limit", "short")}, which is what a collector gathers in a week without a connection. Everybody else has to say why they need more than a few.

*What we give up:* one simple number for all.
"""


def look_back(facts: Facts) -> str:
    return shared_head("Looking back: the night of the late alarms") + f"""*11 February. Written by those who were there, without blame.*

A pipe burst at the harbour a little after midnight. The control room was told at twenty past one.

**What happened.** The alarm was raised in time. mossop tried to have the letters to members made first, and the letter service was busy. mossop waits {f("mossop", "timeout.production", "spoken")} for each call in production and {f("mossop", "retries", "again_clause")}, and it did so for every household in the street before it picked up the telephone.

**What we saw.** The log was full of {f("fenwright", "error_code")} from the letter service, which was working on a large mailing. A letter may take {f("fenwright", "timeout.production", "spoken")} there, and only {f("fenwright", "replicas.production")} copies were running. Nobody looked at mossop, because its own code, {f("mossop", "error_code")}, appeared only once.

**What we changed.** The telephone comes first now. Letters are made afterwards.

**What we did not change.** The time limits. They were not the problem.
"""


# ---------------------------------------------------------------- putting it together

def codeowners(names: list[str], pattern: str) -> str:
    return "".join(f"{pattern.format(name=name)} @{ORG}/{f(name, 'owner')}\n" for name in names)


def templates(facts: Facts) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files: dict[str, str] = {}

    files["telemetry/.github/CODEOWNERS"] = codeowners(REPOS["telemetry"], "/apps/{name}/")
    for name in REPOS["telemetry"]:
        base = f"telemetry/apps/{name}"
        files[f"{base}/README.md"] = telemetry_readme(name, facts)
        files[f"{base}/OPERATIONS.md"] = telemetry_operations(name, facts)
        files[f"{base}/main.go"] = go_main(name, facts)
        if "create" in SERVICES[name]:
            files[f"{base}/api/openapi.yaml"] = api_yaml(name, facts)
        for environment in ("production", "staging"):
            if environment == "production" or in_staging(name):
                files[f"{base}/k8s/{environment}/configmap.yaml"] = config_map(name, environment, facts)
                files[f"{base}/k8s/{environment}/deployment.yaml"] = deployment(name, environment)
                files[f"{base}/k8s/{environment}/service.yaml"] = cluster_service(name, environment)

    files["billing/.github/CODEOWNERS"] = "# Everything here is about money. Two reviewers, always.\n" + codeowners(REPOS["billing"], "/{name}/")
    files["billing/README.md"] = billing_overview(facts)
    for name in REPOS["billing"]:
        files[f"billing/{name}/README.md"] = billing_readme(name, facts)
        files[f"billing/docs/ops/{name}.md"] = billing_operations(name, facts)
        files[f"billing/{name}/pyproject.toml"] = pyproject(name)
        files[f"billing/{name}/src/errors.py"] = python_errors(name, facts)
        if "create" in SERVICES[name]:
            files[f"billing/{name}/openapi.json"] = api_json(name, facts)
        for environment in ("production", "staging"):
            if environment == "production" or in_staging(name):
                folder = f"billing/deploy/{SHORT[environment]}"
                files[f"{folder}/{name}-settings.yaml"] = config_map(name, environment, facts)
                files[f"{folder}/{name}.yaml"] = deployment(name, environment)
                files[f"{folder}/{name}-service.yaml"] = cluster_service(name, environment)

    files["field-work/CODEOWNERS"] = codeowners(REPOS["field-work"], "services/{name}/*")
    for name in REPOS["field-work"]:
        base = f"field-work/services/{name}"
        files[f"{base}/README.md"] = field_readme(name, facts)
        files[f"{base}/doc/when-it-breaks.md"] = field_trouble(name, facts)
        files[f"{base}/cmd/{name}/main.go"] = go_main(name, facts)
        if "create" in SERVICES[name]:
            files[f"{base}/doc/api.yaml"] = api_yaml(name, facts)
        for environment in ("production", "staging"):
            # One file per environment with several YAML documents, as `kubectl apply -f` takes them.
            files[f"{base}/manifests/{environment}.yaml"] = "---\n".join([
                config_map(name, environment, facts), deployment(name, environment), cluster_service(name, environment)])

    for name in ("dunmere", "fenwright"):
        files[f"{name}/.github/CODEOWNERS"] = codeowners([name], "*")
        files[f"{name}/README.md"] = single_readme(name, facts)
        files[f"{name}/docs/operations.md"] = single_operations(name, facts)
        files[f"{name}/package.json"] = package_json(name)
        files[f"{name}/src/server.js"] = javascript_server(name, facts)
    files["dunmere/openapi.yml"] = api_yaml("dunmere", facts)
    files["dunmere/compose.yaml"] = compose("dunmere", "production", facts)
    files["dunmere/compose.staging.yaml"] = compose("dunmere", "staging", facts)
    files["fenwright/openapi.json"] = api_json("fenwright", facts)
    for environment in ("production", "staging"):
        files[f"fenwright/chart/{environment}/settings.yaml"] = config_map("fenwright", environment, facts)
        files[f"fenwright/chart/{environment}/workload.yaml"] = deployment("fenwright", environment)
        files[f"fenwright/chart/{environment}/service.yaml"] = cluster_service("fenwright", environment)

    for path, page in {
        "handbook/on-duty.md": on_duty, "handbook/who-does-what.md": who_does_what,
        "handbook/who-calls-whom.md": who_calls_whom, "handbook/patience.md": patience,
        "handbook/releases.md": releases, "decisions/03-valve-orders-are-sent-once.md": decision_valves,
        "decisions/09-the-portal-stays-out-of-the-archive.md": decision_archive,
        "decisions/12-large-bodies-only-where-needed.md": decision_letters,
        "looking-back/02-11-late-alarms.md": look_back,
    }.items():
        files[f"platform/{path}"] = page(facts)
    # Optional sentences leave spaces at the end of a line when they are absent.
    return {path: re.sub(r"[ ]+\n", "\n", text) if path.endswith(".md") else text for path, text in files.items()}
