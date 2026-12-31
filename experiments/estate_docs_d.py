"""Layout and documents of the fourth estate. See ``estate_data_d.py``.

Written as the software group of a ferry line might work: services ashore run on Kubernetes and are
described with Kustomize bases and overlays, services at the terminals run as systemd units installed by
Ansible, limits for clients sit in the proxies in front (Traefik and nginx), a TOML registry in the
handbook records squads and calls, the API contracts have a repository of their own, and each repository
has one on-call page for all its services. ``templates`` has the same contract as the one in
``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_d import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
from experiments.estate_gen import Fact, m, to_yaml

Facts = dict[str, Fact]
REPO_OF = {name: repo for repo, names in REPOS.items() for name in names}
AT_THE_QUAY = REPOS["quay-systems"]
ASHORE = [name for name in SERVICES if name not in AT_THE_QUAY]
STAGES = {"prod": "production", "stage": "staging"}
ROLES = ("create", "read", "cancel")


# ---------------------------------------------------------------- helpers

def v(name: str, suffix: str, form: str = "plain", argument: str | None = None) -> str:
    return m(f"{name}.{suffix}", form, argument)


def has(facts: Facts, name: str, suffix: str) -> bool:
    fact = facts.get(f"{name}.{suffix}")
    return fact is not None and fact.value is not None


def is_api(name: str) -> bool:
    return "create" in SERVICES[name]


def stages(name: str) -> list[str]:
    return [stage for stage, where in STAGES.items() if where == "production" or SERVICES[name]["timeout"][1] is not None]


def called(name: str, facts: Facts) -> list[str]:
    return list(facts[f"{name}.dependencies"].value) if has(facts, name, "dependencies") else []


def snake(name: str) -> str:
    return name.replace("-", "_")


def fields(message: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", message)


def article(noun: str) -> str:
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def operations(name: str, facts: Facts) -> list[tuple[str, str, str]]:
    """Role, HTTP method and path (without marker) of every request a service answers."""
    return [(role, *str(facts[f"{name}.endpoint.{role}"].value).split(" "))
            for role in ROLES if has(facts, name, f"endpoint.{role}")]


def link(name: str, target: str) -> str:
    """The address under which one service finds another."""
    host = v(name, "dependencies", "member", target)
    if target in AT_THE_QUAY:
        zone = f".quay.{ORG}.example"
    else:
        zone = f".shore.{ORG}.example" if name in AT_THE_QUAY else f".{REPO_OF[target]}"
    return f"http://{host}{zone}:{v(target, 'port')}"


def settings(name: str, stage: str, facts: Facts) -> list[tuple[str, str]]:
    rows = [(v(name, "config_key"), v(name, f"timeout.{STAGES[stage]}"))]
    if has(facts, name, "retries"):
        rows.append(("HTTP_RETRIES", v(name, "retries")))
    rows += [(f"{snake(target).upper()}_BASE", link(name, target)) for target in called(name, facts)]
    return rows + [("LOG_LEVEL", "warn" if stage == "prod" else "debug")]


def documents(*parts: dict) -> str:
    """Several YAML documents in one file."""
    return "---\n".join("\n".join(to_yaml(part)) + "\n" for part in parts)


# ---------------------------------------------------------------- ashore: Kustomize

def base_kustomization(name: str) -> str:
    resources = ["app.yaml", "edge.yaml"] if is_api(name) else ["app.yaml"]
    return documents({"apiVersion": "kustomize.config.k8s.io/v1beta1", "kind": "Kustomization", "resources": resources})


def base_app(name: str) -> str:
    port = v(name, "port")
    container = {"name": "app", "image": f"{REGISTRY}/{name}",
                 "ports": [{"name": "http", "containerPort": port}],
                 "envFrom": [{"configMapRef": {"name": f"{name}-settings"}}],
                 "readinessProbe": {"httpGet": {"path": "/healthz", "port": "http"}},
                 "resources": {"requests": {"cpu": "100m"}, "limits": {"memory": v(name, "memory_limit", "mebi")}}}
    labels = {"app.kubernetes.io/name": name}
    return documents(
        {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": name},
         "spec": {"selector": {"matchLabels": labels},
                  "template": {"metadata": {"labels": labels}, "spec": {"containers": [container]}}}},
        {"apiVersion": "v1", "kind": "Service", "metadata": {"name": name},
         "spec": {"selector": labels, "ports": [{"name": "http", "port": port, "targetPort": "http"}]}})


def base_edge(name: str) -> str:
    host = "www" if name == "booking-site" else name
    return documents(
        {"apiVersion": "traefik.io/v1alpha1", "kind": "Middleware", "metadata": {"name": f"{name}-rate"},
         "spec": {"rateLimit": {"period": "1m", "average": v(name, "rate_limit")}}},
        {"apiVersion": "traefik.io/v1alpha1", "kind": "Middleware", "metadata": {"name": f"{name}-body"},
         "spec": {"buffering": {"maxRequestBodyBytes": v(name, "payload_limit", "bytes")}}},
        {"apiVersion": "traefik.io/v1alpha1", "kind": "IngressRoute", "metadata": {"name": name},
         "spec": {"routes": [{"kind": "Rule", "match": f"Host(`{host}.{ORG}.example`)",
                              "middlewares": [{"name": f"{name}-rate"}, {"name": f"{name}-body"}],
                              "services": [{"name": name, "port": "http"}]}]}})


def overlay(name: str, stage: str, facts: Facts) -> str:
    count = v(name, "replicas.production") if stage == "prod" else "1"
    return documents({
        "apiVersion": "kustomize.config.k8s.io/v1beta1", "kind": "Kustomization",
        "namespace": REPO_OF[name], "resources": ["../../base"],
        "images": [{"name": f"{REGISTRY}/{name}", "newTag": f'"{v(name, "version")}"'}],
        "replicas": [{"name": name, "count": count}],
        "configMapGenerator": [{"name": f"{name}-settings",
                                "literals": [f"{key}={value}" for key, value in settings(name, stage, facts)]}]})


# ---------------------------------------------------------------- at the quay: Ansible, systemd, nginx

def quay_vars(name: str, stage: str, facts: Facts) -> str:
    lines = [f"{snake(name)}:", f'  version: "{v(name, "version")}"', f"  port: {v(name, 'port')}",
             f"  instances: {v(name, 'replicas.production') if stage == 'prod' else 1}",
             f"  memory_max: {v(name, 'memory_limit', 'compose_size')}", "  environment:"]
    return "\n".join(lines + [f"    {key}: {value}" for key, value in settings(name, stage, facts)]) + "\n"


def quay_proxy(name: str) -> str:
    zone = snake(name)
    return f"""# {name}, in front of the program on the same machine
limit_req_zone $binary_remote_addr zone={zone}:10m rate={v(name, "rate_limit")}r/m;

server {{
    listen 443 ssl;
    server_name {name}.quay.{ORG}.example;

    client_max_body_size {v(name, "payload_limit", "small_mebi")};

    location / {{
        limit_req zone={zone} burst=20 nodelay;
        proxy_pass http://127.0.0.1:{v(name, "port")};
    }}
}}
"""


PLAYBOOK = """- name: Programs in the terminal cabins
  hosts: cabins
  become: true
  roles:
    - role: quay_program
      vars:
        program: checkin-api
        settings: "{{ checkin_api }}"
    - role: quay_program
      vars:
        program: lane-allocator
        settings: "{{ lane_allocator }}"
    - role: quay_program
      vars:
        program: weighbridge-reader
        settings: "{{ weighbridge_reader }}"
      when: weighbridge_reader is defined
"""
ROLE_TASKS = """- name: Fetch the program
  ansible.builtin.get_url:
    url: "https://files.tolvanes.example/{{ program }}/{{ settings.version }}/{{ program }}"
    dest: "/opt/quay/{{ program }}"
    mode: "0755"
- name: Write the systemd unit
  ansible.builtin.template:
    src: program.service.j2
    dest: "/etc/systemd/system/{{ program }}.service"
- name: Put nginx in front
  ansible.builtin.copy:
    src: "{{ playbook_dir }}/../nginx/{{ program }}.conf"
    dest: "/etc/nginx/conf.d/{{ program }}.conf"
  when: program != 'weighbridge-reader'
- name: Start one instance in each of the first cabins
  ansible.builtin.systemd:
    name: "{{ program }}"
    state: restarted
    enabled: true
    daemon_reload: true
  when: groups['cabins'].index(inventory_hostname) < settings.instances
"""
UNIT_TEMPLATE = """[Unit]
Description={{ program }}
After=network-online.target

[Service]
ExecStart=/opt/quay/{{ program }} --port {{ settings.port }}
MemoryMax={{ settings.memory_max }}
Restart=always
{% for key, value in settings.environment.items() %}
Environment={{ key }}={{ value }}
{% endfor %}

[Install]
WantedBy=multi-user.target
"""


def inventory(stage: str) -> str:
    hosts = {"prod": ["cabin-north-1", "cabin-north-2", "cabin-south-1"], "stage": ["cabin-test"]}[stage]
    return "[cabins]\n" + "".join(f"{host}.quay.{ORG}.example\n" for host in hosts) + f"\n[{stage}:children]\ncabins\n"


# ---------------------------------------------------------------- API contracts

SUMMARIES = {"create": ("add", "Add {}", "201"), "read": ("show", "Show one {}", "200"), "cancel": ("drop", "Give up {}", "204")}


def paths_of(name: str, facts: Facts, operation) -> dict:
    """Paths with their operations. Requests on one path share an entry, and each is recorded as stated."""
    grouped: dict[str, list[tuple[str, str]]] = {}
    for role, method, path in operations(name, facts):
        grouped.setdefault(path, []).append((role, method))
    result = {}
    for path, entries in grouped.items():
        noted = "".join(v(name, f"endpoint.{role}", "noted", "path") for role, _ in entries[1:])
        result[v(name, f"endpoint.{entries[0][0]}", "path") + noted] = {
            method.lower(): operation(role, path) for role, method in entries}
    return result


def contract(name: str, facts: Facts) -> str:
    """OpenAPI 3.1 for a service ashore."""
    noun = SERVICES[name]["noun"]
    schema = "".join(part.capitalize() for part in noun.split())

    def operation(role: str, path: str) -> dict:
        verb, summary, status = SUMMARIES[role]
        entry: dict[str, object] = {"operationId": f"{verb}{schema}", "tags": [name],
                                    "summary": summary.format(article(noun) if role != "read" else noun)}
        if fields(path):
            entry["parameters"] = [{"name": field, "in": "path", "required": "true", "schema": {"type": "string"}}
                                   for field in fields(path)]
        body = {"application/json": {"schema": {"$ref": f'"#/components/schemas/{schema}"'}}}
        if role == "create":
            entry["requestBody"] = {"required": "true", "content": body}
        entry["responses"] = {
            status: {"description": "Done"} | ({} if role == "cancel" else {"content": body}),
            "503": {"description": f"Out of time, with {v(name, 'error_code')} in the field code"}}
        return entry

    return documents({
        "openapi": "3.1.0",
        "info": {"title": name, "version": f'"{v(name, "version")}"', "summary": SERVICES[name]["about"]},
        "servers": [{"url": f"http://{name}.{REPO_OF[name]}:{v(name, 'port')}"}],
        "paths": paths_of(name, facts, operation),
        "components": {"schemas": {schema: {"type": "object", "properties": {
            "id": {"type": "string"}, "remark": {"type": "string"}, "changedAt": {"type": "string", "format": "date-time"}}}}}})


def swagger(name: str, facts: Facts) -> str:
    """Swagger 2.0, as the older programs at the quay print it themselves."""
    noun = SERVICES[name]["noun"]

    def operation(role: str, path: str) -> dict:
        verb, summary, status = SUMMARIES[role]
        return {"operationId": f"{verb}_{snake(noun.replace(' ', '_'))}",
                "summary": summary.format(article(noun) if role != "read" else noun), "produces": ["application/json"],
                "parameters": [{"name": field, "in": "path", "required": True, "type": "string"} for field in fields(path)],
                "responses": {status: {"description": "ok"}, "503": {"description": v(name, "error_code")}}}

    return json.dumps({"swagger": "2.0", "info": {"title": name, "version": v(name, "version")},
                       "host": f"{name}.quay.{ORG}.example:{v(name, 'port')}", "schemes": ["http"],
                       "paths": paths_of(name, facts, operation)}, indent=4, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- build files and code

def gradle_kts(name: str) -> str:
    return f'''plugins {{
    kotlin("jvm") version "2.1.0"
    id("io.ktor.plugin") version "3.0.2"
}}

group = "example.{ORG}"
version = "{v(name, "version")}"

application {{
    mainClass.set("example.{ORG}.{snake(name)}.MainKt")
}}

dependencies {{
    implementation("io.ktor:ktor-server-netty")
    implementation("io.ktor:ktor-client-cio")
}}
'''


def kotlin_main(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    in_millis = data.get("timeout_unit") == "ms"

    def failure(function: str, code: str, message: str) -> str:
        arguments = ", ".join(f"{field}: String" for field in fields(message))
        shown = re.sub(r"\{(\w+)\}", r"$\1", message)
        return f'fun {function}({arguments}) =\n    ServiceException("{code}: {shown}")\n'

    handlers = "".join(f'            {method.lower()}("{v(name, f"endpoint.{role}", "path")}") {{ call.respond(HttpStatusCode.OK) }}\n'
                       for role, method, _ in operations(name, facts))
    retries = '\nval httpRetries = System.getenv("HTTP_RETRIES").toInt()' if has(facts, name, "retries") else ""
    return f'''package example.{ORG}.{snake(name)}

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.{"milliseconds" if in_millis else "seconds"}

// {data["about"]}

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("{v(name, "config_key")}").toInt().{"milliseconds" if in_millis else "seconds"}{retries}

class ServiceException(message: String) : RuntimeException(message)

{failure("outOfTime", v(name, "error_code"), data["timeout_error"])}
{failure("turnedDown", data["second_error"][0], data["second_error"][1])}
fun main() {{
    embeddedServer(Netty, port = {v(name, "port")}) {{
        routing {{
{handlers}            get("/healthz") {{ call.respondText("ok") }}
        }}
    }}.start(wait = true)
}}
'''


def cargo_toml(name: str) -> str:
    return f'''[package]
name = "{name}"
version = "{v(name, "version")}"
edition = "2021"
publish = false

[dependencies]
axum = "0.8"
tokio = {{ version = "1", features = ["full"] }}
'''


def rust_main(name: str, facts: Facts) -> str:
    data = SERVICES[name]

    def failure(function: str, code: str, message: str) -> str:
        arguments = ", ".join(f"{field}: &str" for field in fields(message))
        return f'pub fn {function}({arguments}) -> String {{\n    format!("{code}: {message}")\n}}\n'

    wrappers = sorted({method.lower() for _, method, _ in operations(name, facts)} | {"get"})
    chain = "".join(f'\n        .route("{v(name, f"endpoint.{role}", "path")}", {method.lower()}(done))'
                    for role, method, _ in operations(name, facts))
    return f'''//! {data["about"]}

use axum::{{routing::{{{", ".join(wrappers)}}}, Router}};
use std::{{env, time::Duration}};

/// Number of a setting. The program stops if it is missing.
fn setting(key: &str) -> u64 {{
    env::var(key).expect(key).parse().expect(key)
}}

{failure("out_of_time", v(name, "error_code"), data["timeout_error"])}
{failure("turned_down", data["second_error"][0], data["second_error"][1])}
async fn done() -> &'static str {{
    "ok"
}}

#[tokio::main]
async fn main() {{
    let limit = Duration::from_secs(setting("{v(name, "config_key")}"));
    let retries = setting("HTTP_RETRIES");
    println!("starting, limit {{limit:?}}, retries {{retries}}");

    let app = Router::new(){chain}
        .route("/healthz", get(done));
    let listener = tokio::net::TcpListener::bind("0.0.0.0:{v(name, "port")}").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}}
'''


def composer_json(name: str) -> str:
    return json.dumps({"name": f"{ORG}/{name}", "type": "project", "version": v(name, "version"),
                       "require": {"php": "^8.3", "slim/slim": "^4.14", "twig/twig": "^3.14"},
                       "scripts": {"serve": f"php -S localhost:{v(name, 'port')} src/app.php"}},
                      indent=4, ensure_ascii=False) + "\n"


def php_app(name: str, facts: Facts) -> str:
    data = SERVICES[name]

    def failure(function: str, code: str, message: str) -> str:
        arguments = ", ".join(f"string ${field}" for field in fields(message))
        shown = re.sub(r"\{(\w+)\}", r"{$\1}", message)
        return f'function {function}({arguments}): RuntimeException\n{{\n    return new RuntimeException("{code}: {shown}");\n}}\n'

    mapped = "".join(f"$app->{method.lower()}('{v(name, f'endpoint.{role}', 'path')}', $handler);\n"
                     for role, method, _ in operations(name, facts))
    return f'''<?php

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

// {data["about"]}

$timeLimit = (int) getenv('{v(name, "config_key")}');
$retries = (int) getenv('HTTP_RETRIES');

{failure("outOfTime", v(name, "error_code"), data["timeout_error"])}
{failure("turnedDown", data["second_error"][0], data["second_error"][1])}
$app = Slim\\Factory\\AppFactory::create();
$handler = fn ($request, $response) => $response->withStatus(200);

{mapped}
$app->run();
'''


# ---------------------------------------------------------------- sentences

def needs_line(name: str, facts: Facts) -> str:
    if not called(name, facts):
        return f"{name} works alone and calls none of our services."
    return f"{name} calls {v(name, 'dependencies', 'list')}."


def closed_to(name: str) -> str:
    if not SERVICES[name]["forbidden_caller"]:
        return ""
    return f"{v(name, 'forbidden_caller')} may not call {name}."


def failed_calls(name: str, facts: Facts) -> str:
    """What happens after a failed outgoing call, with the reason that fits the present number."""
    if not has(facts, name, "retries"):
        return ""
    count = facts[f"{name}.retries"].value
    if count == 0:
        return f"After a failed call there are {v(name, 'retries', 'retry_noun')}. {SERVICES[name]['no_retry']}"
    if count == 1:
        return f"After a failed call there is {v(name, 'retries', 'retry_noun')}, straight away."
    return f"After a failed call there are up to {v(name, 'retries', 'retry_noun')}, with a growing pause between them."


def limit_line(name: str, form: str) -> str:
    """The time limits in one sentence, as an on-call page or README gives them."""
    text = f"{name} may take {v(name, 'timeout.production', form)} in production"
    if "stage" in stages(name):
        return f"{text} and {v(name, 'timeout.staging', form)} in staging before the work is dropped."
    return f"{text}, where alone it is installed, before the work is dropped."


def squad(name: str) -> str:
    return v(name, "owner", "title")


# ---------------------------------------------------------------- READMEs

def request_lines(name: str, facts: Facts) -> list[str]:
    noun = SERVICES[name]["noun"]
    words = {"create": f"adds {article(noun)}", "read": f"shows {article(noun)}", "cancel": f"gives up {article(noun)}"}
    return [f"`{v(name, f'endpoint.{role}')}` {words[role]}" for role, _, _ in operations(name, facts)]


def sailing_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    if is_api(name):
        how = "\n".join(f"- {line}" for line in request_lines(name, facts)) + f"""

{name} listens on port {v(name, "port")}. A client that sends more than {v(name, "rate_limit", "thousands")} requests per minute is turned away with status 429, and a body of more than {v(name, "payload_limit", "short")} with status 413."""
    else:
        how = f"You do not. It has no interface. On port {v(name, 'port')} there is only a health check."
    return f"""# {name}

{data["about"]}

## How do I call it?

{how}

## Whom does it call?

{needs_line(name, facts)} {closed_to(name)}

{failed_calls(name, facts)}

## What surprises newcomers?

{data["note"]}

## Who can help me?

The {squad(name)} squad looks after {name}. The version in use is {v(name, "version")}.
"""


def booking_overview(facts: Facts) -> str:
    names = REPOS["booking"]

    def row(label: str, cell) -> str:
        return f"| {label} | " + " | ".join(cell(name) for name in names) + " |"

    table = [
        "| | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|",
        row("Squad", lambda n: v(n, "owner")),
        row("Port", lambda n: v(n, "port")),
        row("Version", lambda n: v(n, "version")),
        row("Requests per minute", lambda n: v(n, "rate_limit")),
        row("Largest body", lambda n: v(n, "payload_limit", "short")),
        row("Memory", lambda n: v(n, "memory_limit", "short")),
    ]
    return f"""# Booking

Two Kotlin programs that sell a place on a ship. They are kept together because a reservation without a price is worth nothing.

{chr(10).join(table)}

Build both with `./gradlew build`. The numbers for the clusters are in `deploy/` below each program, and the contracts are in the repository `api-contracts`.
"""


def booking_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    lines = "\n".join(f"{number}. {line}" for number, line in enumerate(request_lines(name, facts), 1))
    return f"""# {name}

{data["about"]} {data["note"]}

## Requests

{lines}

## Neighbours

{needs_line(name, facts)} {closed_to(name)}

{failed_calls(name, facts)}

## Time

The setting `{v(name, "config_key")}` holds the time limit. {limit_line(name, "short")}
"""


def site_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    lines = "\n".join(f"* {line}" for line in request_lines(name, facts))
    return f"""# {name}

{data["about"]} It is written in PHP with Slim, and most of it is templates.

`composer serve` starts it on port {v(name, "port")}. The release you are reading about is version {v(name, "version")}.

## What the pages need

{needs_line(name, facts)} {failed_calls(name, facts)}

If an answer does not come in time, the page is shown without it. `{v(name, "config_key")}` says how long that is. {limit_line(name, "long")}

## The basket

These are the requests that the browser makes to it:

{lines}

Traefik stands in front. It allows a visitor {v(name, "rate_limit", "req_min")} and a body of {v(name, "payload_limit", "short")}.

## People

{squad(name)} owns {name}. Texts are written by the office ashore.

{data["note"]}
"""


def quay_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    card = [f"- Squad: {v(name, 'owner')}", f"- Version: {v(name, 'version')}", f"- Port: {v(name, 'port')}"]
    if is_api(name):
        card += [f"- Rate limit: {v(name, 'rate_limit')} requests per minute", f"- Maximum body: {v(name, 'payload_limit', 'short')}"]
    card.append(f"- Setting for the time limit: `{v(name, 'config_key')}`")
    requests = ("## Requests\n\n" + "\n".join(f"- {line}" for line in request_lines(name, facts)) +
                "\n\nThe program prints its own description, a copy of which is in `swagger.json`.\n\n") if is_api(name) else ""
    return f"""# {name}

{data["about"]}

{chr(10).join(card)}

{requests}## Connections

{needs_line(name, facts)} {closed_to(name)}

{failed_calls(name, facts)}

## From the cabin

{data["note"]}
"""


def shore_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    lines = "\n".join(f"    {v(name, f'endpoint.{role}')}" for role, _, _ in operations(name, facts))
    return f"""# {name}

{data["about"]}

Maintained by {squad(name)}. Current version: {v(name, "version")}.

## Using it

{lines}

Address it on port {v(name, "port")}. Clients share nothing: each has a quota of {v(name, "rate_limit", "req_min")}. Bodies may have {v(name, "payload_limit", "short")} and not more.

## What it uses

{needs_line(name, facts)} {closed_to(name)}

{failed_calls(name, facts)}

## House rules

{data["note"]}
"""


def folder_readme(repo: str, title: str, text: str) -> str:
    names = "\n".join(f"* [{name}]({name}/README.md)" for name in REPOS.get(repo, []))
    return f"# {title}\n\n{text}\n" + (f"\n{names}\n" if names else "")


# ---------------------------------------------------------------- one on-call page per repository

def oncall(repo: str, facts: Facts) -> str:
    parts = []
    for name in REPOS[repo]:
        data = SERVICES[name]
        unit = "instances" if name in AT_THE_QUAY else "replicas"
        where = (f"quay-systems/ansible/group_vars/prod/{name}.yml" if name in AT_THE_QUAY
                 else f"{service_folder(name)}/deploy/overlays/prod/kustomization.yaml")
        first = (f"Look at the services behind {name} before you look at {name}."
                 if called(name, facts) else "Look at the database. There is nobody else to blame.")
        parts.append(f"""## {name}

Healthy in production means {v(name, "replicas.production")} {unit} of {name}, each below {v(name, "memory_limit", "short")} of memory.

{limit_line(name, "long")} The log then says `{v(name, "error_code")}`. The limit is `{v(name, "config_key")}` in `{where}`.

{first} {data["remedy"]}

`{data["second_error"][0]}` is an answer and not a breakdown: the request itself was no good. Leave the program running.
""")
    return f"""# On call for {repo}

Read the part of the program that is named in the alarm. Ring the squad if you are stuck; the squads are in the handbook.

""" + "\n".join(parts)


# ---------------------------------------------------------------- handbook

FOOT = "\n---\n\n*Last edited: ⟪date⟫*\n"


def handbook_index(facts: Facts) -> str:
    return f"""# Handbook

For everyone who builds or runs software at {COMPANY}. Three shelves:

**People**: [Squads](people/squads.md)

**Architecture**: [How the services fit together](architecture/how-the-services-fit.md), [Limits at the edge](architecture/limits-at-the-edge.md), and the reasons for some odd-looking choices in `design-notes/`

**Operations**: [Alarm index](operations/alarm-index.md), [Environments](operations/environments.md), [Capacity](operations/capacity.md), [Releasing](operations/releasing.md), [Severe outages](operations/severe-outages.md)

Reviews of what went wrong are in `reviews/`. Programs read `registry/`, so mind the commas there.
""" + FOOT


def squads_page(facts: Facts) -> str:
    rows = []
    for team, remit in TEAMS.items():
        rows.append(f"## {team.capitalize()}\n\nRemit: {remit}.\n")
        rows += [f"- {name} belongs to {v(name, 'owner', 'title')}" for name in SERVICES if facts[f"{name}.owner"].value == team]
        rows.append("")
    return "# Squads\n\nA squad is five to eight people and one table in the canteen.\n\n" + "\n".join(rows) + FOOT


def fit_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'port')} | {v(name, 'version')} | "
                     f"{v(name, 'dependencies', 'list') if called(name, facts) else 'nothing'} |" for name in SERVICES)
    rules = "\n".join(f"* {closed_to(name)}" for name in SERVICES if SERVICES[name]["forbidden_caller"])
    return f"""# How the services fit together

A crossing begins as an entry in the timetable, becomes a reservation, and ends with a car in a lane. The services follow that order, and calls go against it: whoever comes later asks whoever came before.

| Service | Port | Version | Calls |
|---|---|---|---|
{rows}

The same as a drawing: `services.mmd`.

## Doors that stay shut

{rules}

Each of these has been tried once. If you think your case is different, bring it to the Tuesday round.
""" + FOOT


def drawing(facts: Facts) -> str:
    return "flowchart LR\n" + "".join(f"    {name} --> {v(name, 'dependencies', 'member', target)}\n"
                                      for name in SERVICES for target in called(name, facts))


def edge_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'rate_limit')} | {v(name, 'payload_limit')} |" for name in SERVICES if is_api(name))
    return f"""# Limits at the edge

Our programs do not count requests. The proxy in front does it for them: Traefik ashore, nginx in the terminals. It counts per client address.

| Service | Requests per minute | Largest body (MiB) |
|---|---|---|
{rows}

Behind a mobile network, many passengers share one address. Keep that in mind before you lower a number.
""" + FOOT


def alarm_page(facts: Facts) -> str:
    rows = "\n".join(f"| `{v(name, 'error_code')}` | {name} | {v(name, 'owner', 'title')} | {REPO_OF[name]}/docs/on-call.md |"
                     for name in sorted(SERVICES, key=lambda n: SERVICES[n]["error_code"]))
    return f"""# Alarm index

These codes mean that a program has run out of time. All of them wake somebody.

| Code | Service | Squad | Read this |
|---|---|---|---|
{rows}
""" + FOOT


def environments_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'timeout.production', 'short')} | "
                     f"{v(name, 'timeout.staging', 'short') if 'stage' in stages(name) else 'not installed'} |" for name in SERVICES)
    return f"""# Environments

There are two. Production is what passengers use. Staging is one small cluster and a cabin without a gate, behind the canteen.

## Time limits

| Service | Production | Staging |
|---|---|---|
{rows}

Staging is slow, so it gets more time. A test that passes there says nothing about speed.

## Getting in

Nobody has standing access to production. You ask for it in the chat, and the grant lapses after {v("platform", "access_grant", "long")}.

## Data

Staging has invented passengers and real ships. The positions of ships are deleted after {v("platform", "position_retention", "long")} in both.
""" + FOOT


def capacity_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'replicas.production')} | {v(name, 'memory_limit', 'short')} |" for name in SERVICES)
    return f"""# Capacity

What we run in production on an ordinary day. In staging there is one of each.

| Service | Replicas in production | Memory for each |
|---|---|---|
{rows}

In July the website gets more, by hand, and somebody has to remember to take it back in September.
""" + FOOT


def releasing_page(facts: Facts) -> str:
    return f"""# Releasing

1. Raise the version in the build file, the contract and the documents, in one merge request.
2. Try it in staging. The two programs that only exist in production go straight to the next step.
3. Release to the southern terminal or to a tenth of the visitors. This canary period lasts {v("platform", "canary_period", "long")}, which is long enough to see one full round of ships.
4. Release to everybody.

Not on Fridays from June to August. Friday is when the islanders come home.
""" + FOOT


def outage_page(facts: Facts) -> str:
    return f"""# Severe outages

An outage is severe when a ship cannot load or nobody can buy a crossing.

- One person leads and does not type. Another one types and does not lead.
- Update the status page every {v("platform", "status_update", "long")}, even when there is no news. The terminals read it aloud.
- Tell the harbour office by telephone. They have no chat.
- Write the review within the same week, while everyone still remembers.
""" + FOOT


def note_head(number: int, title: str, question: str) -> str:
    return f"# {number}. {title}\n\n*Question:* {question}\n\n"


def note_prices(facts: Facts) -> str:
    return note_head(3, "One place asks for prices", "may the gate look up a price itself?") + f"""*Answer:* no. {closed_to("fare-api")}

The gate once charged a lorry the price of the day, although it had been reserved at last week's price. The driver was right to complain. The price is fixed when the reservation is made, and the gate reads it there.

Speed was put forward as a reason for the direct way. It is not one: fare-api may take {v("fare-api", "timeout.production", "long")} in production, and it seldom needs half of that.
""" + FOOT


def note_weights(facts: Facts) -> str:
    return note_head(7, "Weights stay on the quay", "where does the weight of a lorry go?") + f"""*Answer:* to the lanes and no further. {closed_to("reservation-api")}

A weight is true for the moment at which it was taken. Written into a reservation it looks like a promise, and the next crossing is planned with it.

For the same reason the weights come in one parcel per ship: lane-allocator takes a body of up to {v("lane-allocator", "payload_limit", "short")}, which is a full deck with room to spare.
""" + FOOT


def note_rosters(facts: Facts) -> str:
    return note_head(12, "Rosters are private", "may the gate know who is on duty?") + f"""*Answer:* no. {closed_to("crew-roster")}

A gate is a computer in a cabin that anybody can walk into. Rosters contain names, telephone numbers and sick leave.

The gate shows the name of the ship instead. crew-roster accepts a body of up to {v("crew-roster", "payload_limit", "short")}, because the office uploads a season at once, and that file must never pass through the terminal.
""" + FOOT


def review(facts: Facts) -> str:
    return f"""# Review: the foggy Thursday

2 July, from breakfast to early afternoon. Written by those who were there.

**What passengers saw.** Departures disappeared from the website and came back, sometimes twice in an hour. Ships sailed all the time.

**What we saw.** `{v("berth-planner", "error_code")}`, over and over. Fog had closed two harbours, and each new forecast led to a new plan for the whole day.

**Why it spread.** berth-planner may take {v("berth-planner", "timeout.production", "long")} in production, while timetable-api may take {v("timetable-api", "timeout.production", "long")} in production. The one in front gave up long before the one behind had finished. In production there are {v("berth-planner", "replicas.production")} replicas of berth-planner, and both were busy with plans that nobody was waiting for any more.

**What made it worse.** The status page should have been updated every {v("platform", "status_update", "long")}. It was updated once.

**What we changed.**

- The forecast is now read every hour, not every time it changes.
- The person who leads an outage names somebody for the status page first of all.
""" + FOOT


# ---------------------------------------------------------------- registry

def registry_services(facts: Facts) -> str:
    parts = ["# One entry per service. The chat robot and the alarm system read this file.\n"]
    for name in SERVICES:
        calls = ", ".join(f'"{v(name, "dependencies", "member", target)}"' for target in called(name, facts))
        parts.append(f'[[service]]\nname = "{name}"\nsquad = "{v(name, "owner")}"\nrepository = "{REPO_OF[name]}"\n'
                     f'kind = "{"api" if is_api(name) else "worker"}"\ncalls = [{calls}]\n')
    return "\n".join(parts)


def registry_squads() -> str:
    return "\n".join(f'[squad.{team}]\nremit = "{remit}"\nchat = "#{team}"\nmail = "{team}@{ORG}.example"\n'
                     for team, remit in TEAMS.items())


# ---------------------------------------------------------------- putting it together

def service_folder(name: str) -> str:
    repo = REPO_OF[name]
    return repo if repo == name else f"{repo}/{name}"


def templates(facts: Facts) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files: dict[str, str] = {
        "sailing-platform/README.md": folder_readme(
            "sailing-platform", "Sailing platform", "Where the ships are, where they ought to be, and where they moor. Three "
            "Kotlin programs in one Gradle build. `docs/on-call.md` is for the night."),
        "booking/README.md": booking_overview(facts),
        "quay-systems/README.md": folder_readme(
            "quay-systems", "Quay systems", "Programs for the cabins at the terminals. They are written in Rust, because the "
            "computers there are old and nobody wants to climb up to restart them. Ansible installs them as systemd units:\n\n"
            "```sh\nansible-playbook -i ansible/inventory/stage.ini ansible/site.yml\n```\n\nThe values for each program are in "
            "`ansible/group_vars/`, one folder per environment. A cabin holds at most one instance of a program."),
        "shoreside/README.md": folder_readme(
            "shoreside", "Shoreside", "Programs for the office ashore, which looks after crews and stranded passengers."),
        "api-contracts/README.md": "# API contracts\n\nThe contracts of the services ashore, in OpenAPI. Change the contract "
                                   "first and the program second.\n\nThe programs at the quay are older than this repository. "
                                   "Their descriptions lie beside their code.\n",
    }
    readmes = {"sailing-platform": sailing_readme, "booking": booking_readme, "booking-site": site_readme,
               "quay-systems": quay_readme, "shoreside": shore_readme}

    for repo in REPOS:
        files[f"{repo}/docs/on-call.md"] = oncall(repo, facts)
    for name in SERVICES:
        files[f"{service_folder(name)}/README.md"] = readmes[REPO_OF[name]](name, facts)

    for name in ASHORE:
        folder = service_folder(name)
        if name == "booking-site":
            files[f"{folder}/composer.json"] = composer_json(name)
            files[f"{folder}/src/app.php"] = php_app(name, facts)
        else:
            files[f"{folder}/build.gradle.kts"] = gradle_kts(name)
            files[f"{folder}/src/main/kotlin/Main.kt"] = kotlin_main(name, facts)
        files[f"{folder}/deploy/base/kustomization.yaml"] = base_kustomization(name)
        files[f"{folder}/deploy/base/app.yaml"] = base_app(name)
        if is_api(name):
            files[f"{folder}/deploy/base/edge.yaml"] = base_edge(name)
            files[f"api-contracts/openapi/{name}.yaml"] = contract(name, facts)
        for stage in stages(name):
            files[f"{folder}/deploy/overlays/{stage}/kustomization.yaml"] = overlay(name, stage, facts)

    ansible = "quay-systems/ansible"
    files[f"{ansible}/site.yml"] = PLAYBOOK
    files[f"{ansible}/roles/quay_program/tasks/main.yml"] = ROLE_TASKS
    files[f"{ansible}/roles/quay_program/templates/program.service.j2"] = UNIT_TEMPLATE
    for stage in STAGES:
        files[f"{ansible}/inventory/{stage}.ini"] = inventory(stage)
    for name in AT_THE_QUAY:
        folder = service_folder(name)
        files[f"{folder}/Cargo.toml"] = cargo_toml(name)
        files[f"{folder}/src/main.rs"] = rust_main(name, facts)
        if is_api(name):
            files[f"{folder}/swagger.json"] = swagger(name, facts)
            files[f"quay-systems/nginx/{name}.conf"] = quay_proxy(name)
        for stage in stages(name):
            files[f"{ansible}/group_vars/{stage}/{name}.yml"] = quay_vars(name, stage, facts)

    for path, page in {
        "README.md": handbook_index, "people/squads.md": squads_page,
        "architecture/how-the-services-fit.md": fit_page, "architecture/services.mmd": drawing,
        "architecture/limits-at-the-edge.md": edge_page,
        "operations/alarm-index.md": alarm_page, "operations/environments.md": environments_page,
        "operations/capacity.md": capacity_page, "operations/releasing.md": releasing_page,
        "operations/severe-outages.md": outage_page, "registry/services.toml": registry_services,
        "design-notes/03-one-place-asks-for-prices.md": note_prices,
        "design-notes/07-weights-stay-on-the-quay.md": note_weights,
        "design-notes/12-rosters-are-private.md": note_rosters,
        "reviews/2026-07-02-the-foggy-thursday.md": review,
    }.items():
        files[f"handbook/{path}"] = page(facts)
    files["handbook/registry/squads.toml"] = registry_squads()
    # Sentences that do not apply to a service leave spaces at the end of a line or an empty paragraph.
    return {path: re.sub(r"\n{3,}", "\n\n", re.sub(r"[ ]+\n", "\n", text)) if path.endswith(".md") else text
            for path, text in files.items()}
