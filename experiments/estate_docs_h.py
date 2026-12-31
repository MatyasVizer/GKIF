"""Layout and documents of the eighth estate. See ``estate_data_h.py``.

Written as the engineers of a regional broadcaster might work: what is close to the studios runs under systemd
on machines in the rack room, as Podman Quadlet units with a drop-in for each environment; everything else runs
in one Kubernetes cluster that Terraform fills from a single list per environment; each program reads its settings
the way its framework likes (Go from the environment, Django settings modules, JSON5 for Node, YAML for Ktor);
HAProxy stands at the edge and counts requests; PagerDuty, also in Terraform, knows which team has which program;
and the shared documents are a Docusaurus site with one on-call page for each team.
``templates`` has the same contract as the one in ``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_h import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
from experiments.estate_gen import Fact, m, to_yaml

Facts = dict[str, Fact]
REPO_OF = {name: repo for repo, names in REPOS.items() for name in names}
ENVIRONMENTS = ("production", "staging")
ROLES = ("create", "read", "cancel")
STATUS = {"create": 201, "read": 200, "cancel": 204}
RACK = REPOS["airchain"]
CLUSTER = [name for name in SERVICES if name not in RACK]


# ---------------------------------------------------------------- helpers

def v(name: str, suffix: str, form: str = "plain", argument: str | None = None) -> str:
    return m(f"{name}.{suffix}", form, argument)


def has(facts: Facts, name: str, suffix: str) -> bool:
    fact = facts.get(f"{name}.{suffix}")
    return fact is not None and fact.value is not None


def is_api(name: str) -> bool:
    return "create" in SERVICES[name]


def environments(name: str) -> tuple[str, ...]:
    return ENVIRONMENTS if SERVICES[name]["timeout"][1] is not None else ("production",)


def called(name: str, facts: Facts) -> list[str]:
    return list(facts[f"{name}.dependencies"].value) if has(facts, name, "dependencies") else []


def fields(text: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", text)


def an(noun: str) -> str:
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def team(name: str) -> str:
    return v(name, "owner", "title")


def operations(name: str, facts: Facts) -> list[tuple[str, str, str]]:
    """Role, HTTP method and path of every request a program answers."""
    return [(role, *str(facts[f"{name}.endpoint.{role}"].value).split(" "))
            for role in ROLES if has(facts, name, f"endpoint.{role}")]


def by_path(name: str, facts: Facts, form: str = "path") -> list[tuple[str, str, list[tuple[str, str]]]]:
    """Marker of a path, the path itself, and the roles and methods on it. Requests on one path share its line."""
    grouped: dict[str, list[tuple[str, str]]] = {}
    for role, method, path in operations(name, facts):
        grouped.setdefault(path, []).append((role, method))
    return [(v(name, f"endpoint.{entries[0][0]}", form)
             + "".join(v(name, f"endpoint.{role}", "noted", form) for role, _ in entries[1:]), path, entries)
            for path, entries in grouped.items()]


def host(name: str) -> str:
    return f"http://{name}.{ORG}.lan:{v(name, 'port')}"


def address(name: str, target: str) -> str:
    return f"http://{v(name, 'dependencies', 'member', target)}.{ORG}.lan:{v(target, 'port')}"


def faults(name: str) -> list[tuple[str, str, str]]:
    """Name in the code, error code and message, for both errors of a program."""
    data = SERVICES[name]
    return [("waited_too_long", v(name, "error_code"), data["timeout_error"]), ("refused", *data["second_error"])]


def camel(text: str) -> str:
    first, *rest = text.split("_")
    return first + "".join(part.capitalize() for part in rest)


def as_yaml(value: object) -> str:
    return "\n".join(to_yaml(value)) + "\n"


def as_json(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- airchain: Go under systemd

def quadlet(name: str, facts: Facts) -> str:
    lines = ["[Unit]", f"Description={SERVICES[name]['nickname'].capitalize()}", "After=network-online.target", "",
             "[Container]", f"Image={REGISTRY}/airchain/{name}:{v(name, 'version')}", f"ContainerName={name}",
             f"PublishPort={v(name, 'port')}:{v(name, 'port')}"]
    if has(facts, name, "retries"):
        lines.append(f"Environment=MAX_RETRIES={v(name, 'retries')}")
    lines += [f"Environment={target.upper()}_ADDRESS={address(name, target)}" for target in called(name, facts)]
    lines += ["", "[Service]", "Restart=always", f"MemoryMax={v(name, 'memory_limit', 'compose_size')}", "",
              "[Install]", "WantedBy=multi-user.target"]
    return "\n".join(lines) + "\n"


def drop_in(name: str, environment: str) -> str:
    return f"""[Container]
Environment={v(name, "config_key")}={v(name, f"timeout.{environment}", "go")}
Environment=LOG_LEVEL={"info" if environment == "production" else "debug"}
"""


def machines(facts: Facts) -> str:
    live = "\n".join(f"{name} = {v(name, 'replicas.production')}" for name in RACK)
    trial = "\n".join(f"{name} = 1" for name in RACK)
    return f"""# On how many machines of the rack room each unit is installed. Read by `make install`.

[production]
{live}

[staging]
{trial}
"""


def go_main(name: str, facts: Facts) -> str:
    settings = f'\tmaxWait, err := time.ParseDuration(os.Getenv("{v(name, "config_key")}"))\n\tif err != nil {{\n\t\tlog.Fatal(err)\n\t}}\n'
    retries = ""
    if has(facts, name, "retries"):
        retries = '\tretries, err := strconv.Atoi(os.Getenv("MAX_RETRIES"))\n\tif err != nil {\n\t\tlog.Fatal(err)\n\t}\n'
    if not is_api(name):
        return f"""// Command {name}. {SERVICES[name]["about"]}
package main

import (
	"context"
	"log"
	"net/http"
	"os"
	"strconv"
	"time"
)

func main() {{
{settings}{retries}	go alive()
	for {{
		for attempt := 0; attempt <= retries; attempt++ {{
			ctx, cancel := context.WithTimeout(context.Background(), maxWait)
			err := fetch(ctx)
			cancel()
			if err == nil {{
				break
			}}
			log.Print(err)
		}}
		time.Sleep(time.Minute)
	}}
}}

// alive answers systemd's question whether the program is still there.
func alive() {{
	log.Fatal(http.ListenAndServe(":{v(name, "port")}", http.NotFoundHandler()))
}}

func fetch(ctx context.Context) error {{
	return ctx.Err()
}}
"""
    routes = "\n".join(f'\tmux.HandleFunc("{v(name, f"endpoint.{role}")}", answer(http.Status{word}))'
                       for role, word in (("create", "Created"), ("read", "OK"), ("cancel", "NoContent"))
                       if has(facts, name, f"endpoint.{role}"))
    imports = ["log", "net/http", "os", *(["strconv"] if retries else []), "time"]
    return f"""// Command {name}. {SERVICES[name]["about"]}
package main

import (
{chr(10).join(f'{chr(9)}"{package}"' for package in imports)}
)

func main() {{
{settings}{retries}{chr(9) + 'log.Printf("%d retries allowed", retries)' + chr(10) if retries else ""}
	mux := http.NewServeMux()
{routes}
	server := &http.Server{{Addr: ":{v(name, "port")}", Handler: http.TimeoutHandler(mux, maxWait, "")}}
	log.Fatal(server.ListenAndServe())
}}

func answer(status int) http.HandlerFunc {{
	return func(w http.ResponseWriter, _ *http.Request) {{
		w.WriteHeader(status)
	}}
}}
"""


def go_faults(name: str) -> str:
    text = f'// Package {name} holds what {name} has to say when something goes wrong.\npackage {name}\n\nimport "fmt"\n'
    for function, code, message in faults(name):
        title = camel(function)
        title = title[0].upper() + title[1:]
        names = ", ".join(fields(message))
        text += (f"\n// {title} is written to the log and sent to the caller.\nfunc {title}({names} string) error {{\n"
                 f'\treturn fmt.Errorf("{code}: {re.sub(r"{\w+}", "%s", message)}", {names})\n}}\n')
    return text


def postman(facts: Facts) -> str:
    """One collection with a folder for each program that answers requests."""
    does = {"create": "New", "read": "Fetch", "cancel": "Withdraw"}
    folders = []
    for name in RACK:
        if not is_api(name):
            continue
        folders.append({"name": name, "description": SERVICES[name]["about"], "item": [
            {"name": f"{does[role]} {SERVICES[name]['noun']}", "request": {
                "method": method, "header": [{"key": "Accept", "value": "application/json"}],
                "url": f"{host(name)}{v(name, f'endpoint.{role}', 'colon_path')}"}}
            for role, method, _ in operations(name, facts)]})
    return as_json({"info": {"name": "airchain", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
                    "item": folders})


GO_MOD = f"""module git.{ORG}.example/airchain

go 1.23
"""

MAKEFILE = """STAGE ?= staging

.PHONY: build test install

build:
	go build ./...

test:
	go test ./...

# Copies the units and the drop-in of STAGE to the machines listed in deploy/machines.toml.
install:
	./deploy/install.sh $(STAGE)
"""

INSTALL = """#!/bin/sh
# Called by make. Copies each unit to as many machines as machines.toml says, one after the other.
set -eu
stage="$1"
awk -v stage="[$stage]" '$0 == stage {on = 1; next} /^\\[/ {on = 0} on && NF == 3 {print $1, $3}' deploy/machines.toml |
while read -r unit count; do
  for number in $(seq 1 "$count"); do
    target="root@$unit-$number.$stage.rack"
    scp "deploy/units/$unit.container" "$target:/etc/containers/systemd/"
    ssh -n "$target" mkdir -p "/etc/containers/systemd/$unit.container.d"
    scp "deploy/units/$unit.container.d/$stage.conf" "$target:/etc/containers/systemd/$unit.container.d/50-stage.conf"
    ssh -n "$target" "systemctl daemon-reload && systemctl restart $unit"
  done
done
"""


# ---------------------------------------------------------------- editorial: Django

def django_base(name: str, facts: Facts) -> str:
    lines = [f'"""Settings of {name} that are the same everywhere."""', "",
             f'INSTALLED_APPS = ["{name}"{", " + chr(34) + "rest_framework" + chr(34) if is_api(name) else ""}]',
             'USE_TZ = True']
    if is_api(name):
        lines.append(f'ROOT_URLCONF = "{name}.urls"')
    if has(facts, name, "retries"):
        lines.append(f"MAX_RETRIES = {v(name, 'retries')}")
    if called(name, facts):
        lines += ["", "PROGRAMS = {", *(f'    "{target}": "{address(name, target)}",' for target in called(name, facts)), "}"]
    return "\n".join(lines) + "\n"


def django_stage(name: str, environment: str) -> str:
    return f"""from datetime import timedelta

from .base import *

DEBUG = {environment == "staging"}
{v(name, "config_key")} = timedelta(seconds={v(name, f"timeout.{environment}")})
"""


def gunicorn(name: str) -> str:
    return f'bind = "0.0.0.0:{v(name, "port")}"\nworkers = 3\naccesslog = "-"\n'


def django_urls(name: str, facts: Facts) -> str:
    routes = "\n".join(f'    path("{marker}", views.{"_or_".join(role for role, _ in entries)}),'
                       for marker, _, entries in by_path(name, facts, "django_path"))
    return f"""from django.urls import path

from . import views

urlpatterns = [
{routes}
]
"""


def django_views(name: str, facts: Facts) -> str:
    text = f'"""{SERVICES[name]["about"]}"""\n\nfrom rest_framework.decorators import api_view\nfrom rest_framework.response import Response\n'
    for _, path, entries in by_path(name, facts):
        methods = ", ".join(f'"{method}"' for _, method in entries)
        arguments = ", ".join(["request", *fields(path)])
        text += (f"\n\n@api_view([{methods}])\ndef {'_or_'.join(role for role, _ in entries)}({arguments}):\n"
                 f"    return Response(status={STATUS[entries[0][0]]})\n")
    return text


def transcribe(name: str) -> str:
    return f'''"""{SERVICES[name]["about"]}"""

import http.server
import threading
import time

from django.conf import settings
from django.core.management.base import BaseCommand

HEALTH_PORT = {v(name, "port")}


class Command(BaseCommand):
    def handle(self, **options) -> None:
        health = http.server.HTTPServer(("", HEALTH_PORT), http.server.SimpleHTTPRequestHandler)
        threading.Thread(target=health.serve_forever, daemon=True).start()
        while True:
            deadline = time.monotonic() + settings.{v(name, "config_key")}.total_seconds()
            self.take_next(deadline)
            time.sleep(5)

    def take_next(self, deadline: float) -> None:
        """Works on the episode at the head of the queue until it is done or the deadline has come."""
'''


def django_faults(name: str) -> str:
    text = f'"""What can go wrong in {name}, with the code that ends up in the log."""\n\n\nclass Fault(Exception):\n    pass\n'
    for function, code, message in faults(name):
        text += f'\n\ndef {function}({", ".join(fields(message))}):\n    return Fault(f"{code}: {message}")\n'
    return text


def django_project(name: str) -> str:
    packages = ["django>=5.1", *(["djangorestframework>=3.15", "drf-spectacular>=0.28", "gunicorn>=23"] if is_api(name) else [])]
    listed = "\n".join(f'    "{package}",' for package in packages)
    return f"""[project]
name = "{name}"
version = "{v(name, "version")}"
requires-python = ">=3.12"
dependencies = [
{listed}
]

[tool.setuptools.packages.find]
where = ["src"]
"""


# ---------------------------------------------------------------- API descriptions in OpenAPI

def openapi(name: str, facts: Facts, for_json: bool) -> dict:
    noun = SERVICES[name]["noun"]
    tag = noun.replace(" ", "-")
    paths: dict[str, object] = {}
    for marker, path, entries in by_path(name, facts):
        item: dict[str, object] = {}
        for role, method in entries:
            operation: dict[str, object] = {"operationId": f"{tag.replace('-', '_')}_{role}", "tags": [tag]}
            if fields(path):
                operation["parameters"] = [{"name": field, "in": "path", "required": True if for_json else "true",
                                            "schema": {"type": "string"}} for field in fields(path)]
            operation["responses"] = {
                str(STATUS[role]): {"description": noun.capitalize()},
                "503": {"description": f"The max wait is over ({v(name, 'error_code')})"}}
            item[method.lower()] = operation
        paths[marker] = item
    return {"openapi": "3.0.3", "info": {"title": f"{name} API", "version": v(name, "version"),
                                         "description": SERVICES[name]["about"]},
            "servers": [{"url": host(name)}], "paths": paths}


# ---------------------------------------------------------------- commercial: TypeScript on Node

def json5_default(name: str, facts: Facts) -> str:
    lines = ["{", f"  port: {v(name, 'port')},"]
    if has(facts, name, "retries"):
        lines.append(f"  maxRetries: {v(name, 'retries')},")
    lines += ["  programs: {", *(f"    {target}: '{address(name, target)}'," for target in called(name, facts)), "  },", "}"]
    return "\n".join(lines) + "\n"


def json5_stage(name: str, environment: str) -> str:
    return f"""{{
  // milliseconds
  {v(name, "config_key")}: {v(name, f"timeout.{environment}", "millis")},
  logLevel: '{"info" if environment == "production" else "debug"}',
}}
"""


def node_package(name: str) -> str:
    packages = {"config": "^3.3.12", "json5": "^2.2.3"}
    if is_api(name):
        packages = {"@nestjs/common": "^10.4.0", "@nestjs/core": "^10.4.0", "@nestjs/platform-express": "^10.4.0", **packages}
    return as_json({"name": f"@{ORG}/{name}", "version": v(name, "version"), "private": True,
                    "scripts": {"build": "tsc", "start": "node dist/main.js"}, "dependencies": packages})


def nest_main(name: str, facts: Facts) -> str:
    title = name.capitalize()
    verbs = {"POST": "Post", "GET": "Get", "DELETE": "Delete"}
    used = ", ".join(sorted({verbs[method] for _, method, _ in operations(name, facts)}))
    text = f"""import {{ Controller, {used}, HttpCode, Module, Param }} from '@nestjs/common';
import {{ NestFactory }} from '@nestjs/core';
import config from 'config';

const maxWait = config.get<number>('{v(name, "config_key")}');

/** {SERVICES[name]["about"]} */
@Controller()
class {title}Controller {{"""
    for role, method, path in operations(name, facts):
        arguments = ", ".join(f"@Param('{field}') {camel(field)}: string" for field in fields(path))
        text += (f"\n  @{verbs[method]}('{v(name, f'endpoint.{role}', 'colon_path')}')\n  @HttpCode({STATUS[role]})\n"
                 f"  {role}({arguments}): object {{\n    return {{}};\n  }}\n")
    return text + f"""}}

@Module({{ controllers: [{title}Controller] }})
class {title}Module {{}}

async function start(): Promise<void> {{
  const app = await NestFactory.create({title}Module);
  const server = await app.listen(config.get<number>('port'));
  server.setTimeout(maxWait);
}}

void start();
"""


def node_job(name: str) -> str:
    return f"""import {{ createServer }} from 'node:http';
import config from 'config';

const maxWait = config.get<number>('{v(name, "config_key")}');

/** {SERVICES[name]["about"]} */
async function run(signal: AbortSignal): Promise<void> {{
  signal.throwIfAborted();
}}

createServer((_, reply) => reply.end('alive')).listen(config.get<number>('port'));

setInterval(() => {{
  if (new Date().getDate() === 1) {{
    void run(AbortSignal.timeout(maxWait));
  }}
}}, 86_400_000);
"""


def node_faults(name: str) -> str:
    text = f"/** Everything {name} may complain about. The code comes first, so that the log can be searched for it. */\n"
    for function, code, message in faults(name):
        arguments = ", ".join(f"{field}: string" for field in fields(message))
        text += (f"\nexport function {camel(function)}({arguments}): Error {{\n"
                 f"  return new Error(`{code}: {re.sub(r'{(\w+)}', r'${\1}', message)}`);\n}}\n")
    return text


# ---------------------------------------------------------------- listeners: Kotlin with Ktor

def ktor_settings(name: str, facts: Facts) -> str:
    own: dict[str, object] = {}
    if not has(facts, name, "rate_limit"):
        own["maxBodyBytes"] = v(name, "payload_limit", "bytes")
    if has(facts, name, "retries"):
        own["maxRetries"] = v(name, "retries")
    if called(name, facts):
        own["programs"] = {target: address(name, target) for target in called(name, facts)}
    return as_yaml({"ktor": {"application": {"modules": [f"example.{ORG}.{name}.ApplicationKt.module"]},
                             "deployment": {"port": v(name, "port")}}, name: own})


def ktor_stage(name: str, environment: str) -> str:
    return as_yaml({"ktor": {"development": "true" if environment == "staging" else "false"},
                    name: {v(name, "config_key"): v(name, f"timeout.{environment}", "go")}})


def ktor_application(name: str, facts: Facts) -> str:
    verbs = sorted({method.lower() for _, method, _ in operations(name, facts)})
    status = {"create": "Created", "read": "OK", "cancel": "NoContent"}
    routes = "\n".join(f'        {method.lower()}("{v(name, f"endpoint.{role}", "path")}") {{ call.respond(HttpStatusCode.{status[role]}) }}'
                       for role, method, _ in operations(name, facts))
    return f"""package example.{ORG}.{name}

import io.ktor.http.HttpStatusCode
import io.ktor.server.application.Application
import io.ktor.server.application.createApplicationPlugin
import io.ktor.server.application.install
import io.ktor.server.netty.EngineMain
import io.ktor.server.response.respond
{chr(10).join(f"import io.ktor.server.routing.{verb}" for verb in verbs)}
import io.ktor.server.routing.routing
import kotlin.time.Duration
import kotlinx.coroutines.withTimeout

fun main(args: Array<String>) = EngineMain.main(args)

/** {SERVICES[name]["about"]} */
fun Application.module() {{
    val maxWait = Duration.parse(environment.config.property("{name}.{v(name, "config_key")}").getString())
    install(createApplicationPlugin("MaxWait") {{ onCall {{ withTimeout(maxWait) {{ }} }} }})
    routing {{
{routes}
    }}
}}
"""


def ktor_faults(name: str) -> str:
    text = f"package example.{ORG}.{name}\n\nclass Fault(message: String) : Exception(message)\n"
    for function, code, message in faults(name):
        arguments = ", ".join(f"{field}: String" for field in fields(message))
        text += f'\nfun {camel(function)}({arguments}) = Fault("{code}: {re.sub(r"{(\w+)}", r"$\1", message)}")\n'
    return text


def ktor_gradle(name: str) -> str:
    return f"""plugins {{
    kotlin("jvm") version "2.0.21"
    id("io.ktor.plugin") version "3.0.1"
}}

group = "example.{ORG}"
version = "{v(name, "version")}"

application {{
    mainClass.set("example.{ORG}.{name}.ApplicationKt")
}}

dependencies {{
    implementation("io.ktor:ktor-server-netty")
    implementation("io.ktor:ktor-server-config-yaml")
    implementation("io.ktor:ktor-client-cio")
}}
"""


# ---------------------------------------------------------------- signal-infra: the cluster, the edge, the rota

def cluster_list(environment: str) -> str:
    """The programs in the cluster, as Terraform variables. One list for each environment."""
    entries = []
    for name in CLUSTER:
        if environment not in environments(name):
            continue
        copies = v(name, "replicas.production") if environment == "production" else "1"
        entries.append(f"""  {name} = {{
    image      = "{REGISTRY}/{REPO_OF[name]}/{name}"
    release    = "{v(name, "version")}"
    port       = {v(name, "port")}
    memory_mib = {v(name, "memory_limit")}
    copies     = {copies}
  }}""")
    return f'stage = "{environment}"\n\nprograms = {{\n' + "\n".join(entries) + "\n}\n"


CLUSTER_VARIABLES = """variable "stage" {
  type = string
}

variable "programs" {
  description = "Everything that runs in the cluster, by name."
  type = map(object({
    image      = string
    release    = string
    port       = number
    memory_mib = number
    copies     = number
  }))
}
"""

CLUSTER_MAIN = """resource "kubernetes_deployment_v1" "program" {
  for_each = var.programs

  metadata {
    name      = each.key
    namespace = var.stage
  }

  spec {
    replicas = each.value.copies

    selector {
      match_labels = { program = each.key }
    }

    template {
      metadata {
        labels = { program = each.key }
      }

      spec {
        container {
          name  = each.key
          image = "${each.value.image}:${each.value.release}"

          port {
            container_port = each.value.port
          }

          env {
            name  = "STAGE"
            value = var.stage
          }

          resources {
            limits = { memory = "${each.value.memory_mib}Mi" }
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "program" {
  for_each = var.programs

  metadata {
    name      = each.key
    namespace = var.stage
  }

  spec {
    selector = { program = each.key }

    port {
      port        = each.value.port
      target_port = each.value.port
    }
  }
}
"""


def cluster_calls(facts: Facts) -> str:
    """Network rules: which program in the cluster lets in which other one."""
    pairs = "\n".join(f'    {{ from = "{name}", to = "{v(name, "dependencies", "member", target)}" }},'
                      for name in CLUSTER for target in called(name, facts) if target in CLUSTER)
    return f"""# A call that is not in this list is dropped by the cluster. The machines in the rack room come in by
# another way and are not listed here.
locals {{
  calls = [
{pairs}
  ]
}}

resource "kubernetes_network_policy_v1" "calls" {{
  for_each = {{ for call in local.calls : "${{call.from}}-to-${{call.to}}" => call }}

  metadata {{
    name      = each.key
    namespace = var.stage
  }}

  spec {{
    policy_types = ["Ingress"]

    pod_selector {{
      match_labels = {{ program = each.value.to }}
    }}

    ingress {{
      from {{
        pod_selector {{
          match_labels = {{ program = each.value.from }}
        }}
      }}
    }}
  }}
}}
"""


def pagerduty(facts: Facts) -> str:
    rows = "\n".join(f'    {name:<10} = "{v(name, "owner")}"' for name in SERVICES)
    return f"""locals {{
  # program = team that gets the call
  rota = {{
{rows}
  }}
}}

data "pagerduty_escalation_policy" "team" {{
  for_each = toset(values(local.rota))
  name     = each.key
}}

resource "pagerduty_service" "program" {{
  for_each          = local.rota
  name              = each.key
  escalation_policy = data.pagerduty_escalation_policy.team[each.value].id
}}
"""


def haproxy(facts: Facts) -> str:
    open_names = [name for name in SERVICES if has(facts, name, "rate_limit")]
    doors = "\n".join(f"    use_backend {name} if {{ req.hdr(host) -i {name}.api.{ORG}.example }}" for name in open_names)
    backends = "\n".join(f"""
backend {name}
    stick-table type string len 48 size 200k expire 2m store http_req_rate(1m)
    http-request track-sc0 req.hdr(X-Radio-Key)
    http-request deny deny_status 429 if {{ sc_http_req_rate(0) gt {v(name, "rate_limit")} }}
    http-request deny deny_status 413 if {{ req.hdr_val(content-length) gt {v(name, "payload_limit", "bytes")} }}
    server lan {name}.{ORG}.lan:{v(name, "port")} check""" for name in open_names)
    return f"""global
    log stdout format raw local0
    maxconn 40000

defaults
    log global
    mode http
    option httplog
    timeout connect 4s
    timeout client 1m
    timeout server 15m

frontend edge
    bind :443 ssl crt /etc/haproxy/certs/
    http-request deny deny_status 401 unless {{ req.hdr(X-Radio-Key) -m found }}
{doors}
{backends}
"""


# ---------------------------------------------------------------- sentences

def waits(name: str) -> str:
    if len(environments(name)) == 1:
        return f"The max wait of {name} is {v(name, 'timeout.production', 'long')} in production. We do not run it anywhere else."
    return (f"The max wait of {name} is {v(name, 'timeout.production', 'long')} in production and "
            f"{v(name, 'timeout.staging', 'long')} in staging.")


def calling(name: str, facts: Facts) -> str:
    if not called(name, facts):
        return f"No other program has to be up for {name} to work."
    names = v(name, "dependencies", "list")
    return {"airchain": f"At run time {name} calls {names}.", "editorial": f"{name} depends on {names}.",
            "commercial": f"For its data {name} calls {names}.", "listeners": f"The programs that {name} calls are {names}."}[REPO_OF[name]]


def barred(name: str) -> str:
    if not SERVICES[name]["forbidden_caller"]:
        return ""
    return f"{v(name, 'forbidden_caller').strip()} must not call {name}."


def after_failure(name: str, facts: Facts) -> str:
    if not has(facts, name, "retries"):
        return ""
    count = v(name, "retries", "retry_noun")
    text = {"airchain": f"After a failed call {name} is allowed {count}.", "editorial": f"When a call fails, {name} makes {count}.",
            "commercial": f"If {name} gets no reply to a call, there are {count}.",
            "listeners": f"A call by {name} that fails is followed by {count} at most."}[REPO_OF[name]]
    return f"{text} {SERVICES[name]['no_retry']}" if facts[f"{name}.retries"].value == 0 else text


def paragraph(*parts: str) -> str:
    return " ".join(part for part in parts if part)


# ---------------------------------------------------------------- READMEs beside the code

def airchain_readme(facts: Facts) -> str:
    return f"""# airchain

Go programs that live in the rack room, a few metres from the studios. They are not in the cluster, because a broken cable to the data centre must not take us off the air.

- [chinook](docs/chinook.md) puts things on air
- [bora](docs/bora.md) makes the streams
- [khamsin](docs/khamsin.md) reads the news agencies

## Layout

`cmd/` has one folder for each program. `deploy/units/` has its Quadlet unit, and beside it a folder with one drop-in for production and one for staging. `deploy/machines.toml` says on how many machines a unit is installed. The requests are in `postman/airchain.postman_collection.json`, ready to be imported.

## Installing

`make install STAGE=production` goes through the machines one after the other and waits for each. Tell the studio first, always.
"""


def airchain_page(name: str, facts: Facts) -> str:
    """One page for each program in the rack room, in the order of a manual page."""
    data = SERVICES[name]
    use = {"create": f"new {data.get('noun')}", "read": f"look at one {data.get('noun')}", "cancel": f"take a {data.get('noun')} back"}
    if is_api(name):
        requests = "\n".join(f"    {v(name, f'endpoint.{role}')}    {use[role]}" for role, _, _ in operations(name, facts))
        listed = (f"{name} listens on port {v(name, 'port')}.\n\n{requests}\n\n"
                  f"The body of a request to {name} may be up to {v(name, 'payload_limit', 'short')}.")
    else:
        listed = f"None. {name} has no interface. It listens on port {v(name, 'port')} only so that systemd can see that it is alive."
    retries = f"\n`MAX_RETRIES`: how often a call is repeated. {after_failure(name, facts)}\n" if has(facts, name, "retries") else ""
    return f"""# {name}(8)

## Name

{name}, the {data["nickname"]}, release {v(name, "version")}

## Description

{data["about"]}

{data["quirk"]}

## Requests

{listed}

## Environment

`{v(name, "config_key")}`: the longest that one piece of work may take. {waits(name)}
{retries}
## Machines

A unit of {name} may use {v(name, "memory_limit", "short")} of memory. In production {name} runs on {v(name, "replicas.production")} machines.

## See also

{paragraph(calling(name, facts), barred(name))}

## Author

{name} belongs to {team(name)}.
"""


def editorial_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    use = {"create": "add", "read": "fetch", "cancel": "withdraw"}
    rows = [f"| Team | {team(name)} |", f"| Release | {v(name, 'version')} |", f"| Port | {v(name, 'port')} |",
            f"| Memory limit | {v(name, 'memory_limit', 'short')} |"]
    if is_api(name):
        rows.append(f"| Largest request body | {v(name, 'payload_limit', 'short')} |")
        requests = "\n".join(f"- `{v(name, f'endpoint.{role}')}` to {use[role]} {an(data['noun'])}" for role, _, _ in operations(name, facts))
        talk = f"## Requests\n\n{requests}\n\n`manage.py spectacular` writes `schema.yaml` anew. Please commit the result.\n"
    else:
        talk = ("## Requests\n\nThere are none. The program is a management command, `manage.py transcribe`, that works through a queue. "
                "Its port answers the cluster's health check.\n")
    return f"""# {name}

{data["about"]}

| | |
|---|---|
{chr(10).join(rows)}

{talk}
## Settings

The settings module is chosen by `STAGE`: `{name}.settings.production` or `{name}.settings.staging`. They differ in `{v(name, "config_key")}`. {waits(name)}

## Other programs

{paragraph(calling(name, facts), after_failure(name, facts), barred(name))}

## Good to know

{data["quirk"]}
"""


def commercial_readme(facts: Facts) -> str:
    lev, pam = SERVICES["levanter"], SERVICES["pampero"]
    return f"""# commercial

Money comes in through one of these programs and goes out through the other. Both are TypeScript on Node. `config/default.json5` is read first, then the file named after the stage.

## levanter brings it in

{lev["about"]} {lev["quirk"]}

levanter is owned by {team("levanter")}. The current release of levanter is {v("levanter", "version")}, and it listens on port {v("levanter", "port")}.

A booking is made with `{v("levanter", "endpoint.create")}`, looked up with `{v("levanter", "endpoint.read")}` and withdrawn with `{v("levanter", "endpoint.cancel")}`. A request body for levanter may be {v("levanter", "payload_limit", "short")} at the most, enough for the finished advertisement in good quality.

{waits("levanter")} It is `{v("levanter", "config_key")}` in the configuration.

{paragraph(calling("levanter", facts), after_failure("levanter", facts))}

## pampero sends it out

{pam["about"]} {pam["quirk"]}

pampero is owned by {team("pampero")}. The current release of pampero is {v("pampero", "version")}. Nobody sends requests to pampero, it wakes up by itself on the first of the month, and port {v("pampero", "port")} is for the health check.

{waits("pampero")} It is `{v("pampero", "config_key")}` in the configuration.

{calling("pampero", facts)} The societies want the report as a file in a format from 1994, and the code that writes it should be left in peace.

## Trying it

`npm start` in the folder of a program, with `NODE_ENV=staging`. Never use the names of real customers in staging. They have seen it once.
"""


def listeners_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    use = {"create": f"Store {an(data['noun'])}", "read": f"Read {an(data['noun'])}", "cancel": f"Drop {an(data['noun'])}"}
    requests = "\n".join(f"{index}. {use[role]}: `{v(name, f'endpoint.{role}')}`" for index, (role, _, _) in enumerate(operations(name, facts), 1))
    return f"""# {name}: {data["nickname"]}

> {data["about"]}

## Calling it

{requests}

Send this to `{host(name)[7:]}` when you are inside our network. {name} takes request bodies of up to {v(name, "payload_limit", "short")}.

## Running it

- Team: {team(name)}
- Release: {v(name, "version")}
- Max wait in production: {v(name, "timeout.production", "short")}
- Max wait in staging: {v(name, "timeout.staging", "short")}

The max wait is `{v(name, "config_key")}` in `application-production.yaml` and `application-staging.yaml`. Everything the two have in common is in `application.yaml`.

{paragraph(calling(name, facts), after_failure(name, facts), barred(name))}

## Changing it

{data["quirk"]}

`./gradlew run` starts the program with the settings for staging. The description of the requests in `openapi/documentation.yaml` is written by hand, so change it together with the code.
"""


def infra_readme(facts: Facts) -> str:
    return f"""# signal-infra

What stands around the programs.

`cluster/`
: The Kubernetes cluster in the data centre. Each stage has a list of programs, `production.tfvars` and `staging.tfvars`, with release, port, memory and number of copies. `main.tf` turns the list into deployments. `calls.tf` says who may talk to whom in there.

`edge/`
: HAProxy. The app, the studios and our partners come in through it, each with a key of its own in `X-Radio-Key`. It counts requests per key and turns away bodies that are too large.

`rota/`
: PagerDuty. `services.tf` says which team is called for which program.

## Applying a change

Run `terraform plan -var-file=production.tfvars` in `cluster/`, let somebody else read the plan, then apply it. HAProxy is reloaded by the pipeline and keeps its connections.

The programs in the rack room are not here. They are installed from `airchain`.
"""


# ---------------------------------------------------------------- studio-manual: the site

def page(title: str, position: int, text: str) -> str:
    return f"---\ntitle: {title}\nsidebar_position: {position}\n---\n\n{text}"


def team_page(handle: str, facts: Facts) -> str:
    """The on-call page of a team, with a section for each program that it has at present."""
    parts = []
    for name in SERVICES:
        if facts[f"{name}.owner"].value != handle:
            continue
        code, message = SERVICES[name]["second_error"]
        parts.append(f"""## {name}

{team(name)} looks after {name}, the {SERVICES[name]["nickname"]}. There should be {v(name, "replicas.production")} copies of {name} in production.

**`{v(name, "error_code")}`** means that the max wait of {name} is over. {SERVICES[name]["remedy"]}

**`{code}`** is a refusal: {re.sub(r"{\w+}", "…", message)}. Pass it on to whoever sent the request. It is not a fault of ours.
""")
    title = handle.capitalize()
    return page(f"{title} on call", 2 + list(TEAMS).index(handle), f"""{TEAMS[handle]}. In PagerDuty and in the code this team is `{handle}`.

{chr(10).join(parts)}
## When you are stuck

Call the duty engineer of the transmitter company. They have seen everything twice and never sleep.
""")


def first_page(facts: Facts) -> str:
    return page("The first ten minutes", 1, f"""You are on call for your team, from Monday noon to Monday noon.

:::danger On air comes first

If a studio is silent, forget everything else. After {v("platform", "silence_alarm", "long")} of silence the alarm goes off and the emergency reel starts by itself. It has an hour of music on it.

:::

1. A studio that calls must be answered within {v("platform", "studio_answer", "long")}. Presenters cannot leave the microphone, so do not expect them to call twice.
2. Read the code in the log line. The page of the team that has the program says what the code means.
3. Look at the programs it calls. If one of those has a code of its own in the log, begin there.
4. Say in the studio channel what you are doing, in words that a presenter understands.

Whatever you change by hand in the night, undo it or write it down before the breakfast show.
""")


def programs_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {SERVICES[name]['nickname']} | {v(name, 'version')} | {v(name, 'port')} | `{REPO_OF[name]}` |" for name in sorted(SERVICES))
    return page("All programs", 1, f"""They are named after winds, because they are on the air. That was the joke, in 2019.

| Program | What people say | Release | Port | Repository |
|---|---|---|---|---|
{rows}

Inside our network each program is at its name, followed by `.{ORG}.lan` and the port.
""")


def waiting_page(facts: Facts) -> str:
    live = "\n".join(f"| {name} | {v(name, 'timeout.production', 'sec')} | `{v(name, 'config_key')}` |" for name in SERVICES)
    trial = "\n".join(f"| {name} | {v(name, 'timeout.staging', 'sec')} |" for name in SERVICES if len(environments(name)) == 2)
    return page("How long programs wait", 2, f"""Every program has one max wait. When it is over, the program gives up the piece of work and writes its code to the log. The number is a setting in the program's own repository.

## Production

| Program | Max wait | Setting |
|---|---|---|
{live}

## Staging

Staging stands on old hardware and is more patient.

| Program | Max wait |
|---|---|
{trial}

pampero is missing from the second table, since we have no second set of collecting societies to send test reports to.
""")


def sizes_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'memory_limit', 'gibi')} | {v(name, 'replicas.production')} |" for name in SERVICES)
    return page("How big programs are", 3, f"""For planning only. The cluster takes its numbers from `signal-infra`, the rack room takes them from `airchain`.

| Program | Memory of one copy | Copies in production |
|---|---|---|
{rows}

In staging there is one copy of each.

A program that uses more memory than it may is ended and started again. If this happens twice in one day, tell the team that has it.
""")


def edge_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'rate_limit', 'thousands')} | {v(name, 'payload_limit', 'megabytes')} |" for name in SERVICES if has(facts, name, "rate_limit"))
    return page("What the edge lets through", 4, f"""Whoever comes from outside passes HAProxy and shows a key. The app has one, so has every studio and every partner. The numbers hold for one key.

| Program | Requests per minute | Largest body |
|---|---|---|
{rows}

Too many requests get a 429, too large ones a 413. In both cases the program itself hears nothing of it, so do not look for it in its log.

zephyr cannot be reached from outside at all, for the accounts are nobody else's business. It checks the size of a body itself.
""")


def picture_page(facts: Facts) -> str:
    order = ["sirocco", "chinook", "khamsin", "ostro", "harmattan", "solano", "levanter", "pampero"]
    lead = {
        "sirocco": "It starts with a plan. Somebody decides that there will be an hour of brass bands on Sunday.",
        "chinook": "Sunday comes, and the hour has to go out.",
        "khamsin": "Every hour there is news in between.",
        "ostro": "Those who were asleep want to hear it later.",
        "harmattan": "And some would rather read it.",
        "solano": "Most people listen on a telephone nowadays.",
        "levanter": "Somebody has to pay for it, for instance the garage on the ring road.",
        "pampero": "In the end the composers get their share.",
    }
    parts = "\n\n".join(f"{lead[name]} For this {name} calls {v(name, 'dependencies', 'list')}." for name in order)
    quiet = [name for name in SERVICES if not called(name, facts)]
    return page("From microphone to ear", 1, f"""{parts}

{", ".join(quiet[:-1]).capitalize()} and {quiet[-1]} are at the end of every chain. If one of them is down, much else is.
""")


def barred_page(facts: Facts) -> str:
    reasons = {
        "chinook": "News is urgent, but a computer does not interrupt a presenter. An editor walks over to the studio.",
        "bora": "Transcripts are made from finished episodes. Listening to the live stream for them kept a mount open day and night.",
        "tramontana": "The licence for our music does not cover the app. What is not connected cannot leak.",
        "zephyr": "Advertisers would love to know who listens. We promised our listeners that they never will.",
    }
    parts = "\n".join(f"- {barred(name)} {reason}" for name, reason in reasons.items())
    return page("Calls we do not make", 2, f"""These four calls would be easy to build, and that is why they are listed here.

{parts}

To change one of them, bring it to the monthly meeting.
""")


def release_page(facts: Facts) -> str:
    return page("Releasing", 1, f"""1. Raise the number in the build file of the program and tag the commit.
2. Put the same number in `staging.tfvars`, or in the unit file for the rack room. Leave it there over one breakfast show.
3. Do the same for production. Not between six and nine in the morning, and not on election nights.
4. Listen to the station for a while. It is the best monitoring we have.
5. Bring this manual up to date.

:::caution

The change freeze for an outside broadcast begins {v("platform", "change_freeze", "long")} before the van leaves. It ends when the van is back.

:::
""")


def recordings_page(facts: Facts) -> str:
    return page("Recordings of what we broadcast", 2, f"""The regulator may ask what we said on air, and so may anybody who feels insulted. A machine in the rack room therefore records all five stations day and night.

Broadcast recordings are kept for {v("platform", "recording_retention", "long")}. When a complaint comes in, copy the hour in question to the legal folder, where it stays until the matter is closed.

Nobody cuts anything out of a recording, not even a sneeze.
""")


def minutes(title: str, position: int, present: str, talk: str, decided: str, after: str) -> str:
    return page(title, position, f"""*Present: {present}*

**We talked about**

{talk}

**We decided**

{decided}

**What follows from it**

{after}
""")


def minutes_music(facts: Facts) -> str:
    return minutes("Meeting of 11 September 2025, music in the app", 1, "Foxtrot, Tango, Kilo, and the station manager for the first half",
                   "The app was to show covers and play the last song again. The quickest way was a direct line to the music library. The "
                   "station manager had brought the licence, all sixty pages.",
                   f"{barred('tramontana')} If the app wants to show a song, it takes the title from the schedule.",
                   "No covers in the app. Kilo will draw five nice ones, one for each station.")


def minutes_accounts(facts: Facts) -> str:
    return minutes("Meeting of 22 January 2026, who may see our listeners", 2, "Kilo, Sierra, and the data protection officer",
                   "A car dealer offered good money for advertisements that only people in one town would hear.",
                   f"{barred('zephyr')} No exceptions for good customers.",
                   "Sierra sells by station and by hour, as before. The car dealer took the breakfast show.")


def silence_page(facts: Facts) -> str:
    return page("Four minutes of silence, 8 August 2026", 1, f"""**Where:** second station, in the middle of the garden hour.
**Who noticed:** a listener, by telephone, before we did.

The disk in the studio machine was dying and answered slowly. In production chinook has a max wait of {v("chinook", "timeout.production", "long")}, and no item was ready in that time. So the log was full of `{v("chinook", "error_code")}`, and nothing was played.

The emergency reel should have started. It did not, because the detector heard the hum of a lamp and took it for a very quiet programme.

The presenter was in the kitchen. When they came back they read seed packets aloud until the spare machine had taken over, and several listeners wrote to say how much they had enjoyed it.

**Since then**

- The detector ignores hum.
- Disks are changed after three years, whether they complain or not.
- There are {v("chinook", "replicas.production")} machines with chinook in production, so that one is always spare.
- There is a box of seed packets in every studio.
""")


def intro(facts: Facts) -> str:
    return page("Studio manual", 1, f"""{COMPANY} has five stations, two studios with a view and one without. This is the manual for those who look after the software behind them.

- Something is broken: go to [the first ten minutes](on-call/first-ten-minutes.md).
- You need a number: look among the lists of [programs](lists/programs.md), [waiting times](lists/waiting.md), [sizes](lists/sizes.md) and [what the edge lets through](lists/edge.md).
- You are new here: read [from microphone to ear](picture/from-microphone-to-ear.md), then ask to sit in on a live show.
- You want to change something: read [releasing](habits/releasing.md).
- You think a rule is silly: somebody else did too, and it is in the [minutes](minutes/2025-09-11.md).

Corrections are welcome from everybody. There is a pencil at the foot of each page.
""")


DOCUSAURUS = f"""// @ts-check

/** @type {{import('@docusaurus/types').Config}} */
export default {{
  title: 'Studio manual',
  url: 'https://manual.{ORG}.example',
  baseUrl: '/',
  onBrokenLinks: 'throw',
  presets: [['classic', {{ docs: {{ routeBasePath: '/' }}, blog: false }}]],
}};
"""


# ---------------------------------------------------------------- putting it together

def templates(facts: Facts) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files = {
        "airchain/README.md": airchain_readme(facts),
        "airchain/go.mod": GO_MOD,
        "airchain/Makefile": MAKEFILE,
        "airchain/deploy/install.sh": INSTALL,
        "airchain/deploy/machines.toml": machines(facts),
        "airchain/postman/airchain.postman_collection.json": postman(facts),
        "commercial/README.md": commercial_readme(facts),
        "signal-infra/README.md": infra_readme(facts),
        "signal-infra/cluster/production.tfvars": cluster_list("production"),
        "signal-infra/cluster/staging.tfvars": cluster_list("staging"),
        "signal-infra/cluster/variables.tf": CLUSTER_VARIABLES,
        "signal-infra/cluster/main.tf": CLUSTER_MAIN,
        "signal-infra/cluster/calls.tf": cluster_calls(facts),
        "signal-infra/edge/haproxy.cfg": haproxy(facts),
        "signal-infra/rota/services.tf": pagerduty(facts),
    }
    for name in RACK:
        files[f"airchain/cmd/{name}/main.go"] = go_main(name, facts)
        files[f"airchain/internal/{name}/faults.go"] = go_faults(name)
        files[f"airchain/docs/{name}.md"] = airchain_page(name, facts)
        files[f"airchain/deploy/units/{name}.container"] = quadlet(name, facts)
        for environment in ENVIRONMENTS:
            files[f"airchain/deploy/units/{name}.container.d/{environment}.conf"] = drop_in(name, environment)
    for name in REPOS["editorial"]:
        base, package = f"editorial/{name}", f"editorial/{name}/src/{name}"
        files[f"{base}/README.md"] = editorial_readme(name, facts)
        files[f"{base}/pyproject.toml"] = django_project(name)
        files[f"{package}/settings/base.py"] = django_base(name, facts)
        for environment in ENVIRONMENTS:
            files[f"{package}/settings/{environment}.py"] = django_stage(name, environment)
        files[f"{package}/faults.py"] = django_faults(name)
        if is_api(name):
            files[f"{base}/gunicorn.conf.py"] = gunicorn(name)
            files[f"{base}/schema.yaml"] = as_yaml(openapi(name, facts, for_json=False))
            files[f"{package}/urls.py"] = django_urls(name, facts)
            files[f"{package}/views.py"] = django_views(name, facts)
        else:
            files[f"{package}/management/commands/transcribe.py"] = transcribe(name)
    for name in REPOS["commercial"]:
        base = f"commercial/{name}"
        files[f"{base}/package.json"] = node_package(name)
        files[f"{base}/config/default.json5"] = json5_default(name, facts)
        for environment in environments(name):
            files[f"{base}/config/{environment}.json5"] = json5_stage(name, environment)
        files[f"{base}/src/main.ts"] = nest_main(name, facts) if is_api(name) else node_job(name)
        files[f"{base}/src/faults.ts"] = node_faults(name)
        if is_api(name):
            files[f"{base}/swagger.json"] = as_json(openapi(name, facts, for_json=True))
    for name in REPOS["listeners"]:
        base = f"listeners/{name}"
        files[f"{base}/README.md"] = listeners_readme(name, facts)
        files[f"{base}/build.gradle.kts"] = ktor_gradle(name)
        files[f"{base}/src/main/kotlin/Application.kt"] = ktor_application(name, facts)
        files[f"{base}/src/main/kotlin/Faults.kt"] = ktor_faults(name)
        files[f"{base}/src/main/resources/application.yaml"] = ktor_settings(name, facts)
        for environment in ENVIRONMENTS:
            files[f"{base}/src/main/resources/application-{environment}.yaml"] = ktor_stage(name, environment)
        files[f"{base}/src/main/resources/openapi/documentation.yaml"] = as_yaml(openapi(name, facts, for_json=False))
    site = {
        "docusaurus.config.js": DOCUSAURUS,
        "docs/intro.md": intro(facts),
        "docs/on-call/first-ten-minutes.md": first_page(facts),
        **{f"docs/on-call/{handle}.md": team_page(handle, facts) for handle in TEAMS},
        "docs/lists/programs.md": programs_page(facts),
        "docs/lists/waiting.md": waiting_page(facts),
        "docs/lists/sizes.md": sizes_page(facts),
        "docs/lists/edge.md": edge_page(facts),
        "docs/picture/from-microphone-to-ear.md": picture_page(facts),
        "docs/picture/calls-we-do-not-make.md": barred_page(facts),
        "docs/habits/releasing.md": release_page(facts),
        "docs/habits/recordings.md": recordings_page(facts),
        "docs/minutes/2025-09-11.md": minutes_music(facts),
        "docs/minutes/2026-01-22.md": minutes_accounts(facts),
        "docs/off-air/2026-08-08-four-minutes-of-silence.md": silence_page(facts),
    }
    return files | {f"studio-manual/{path}": text for path, text in site.items()}
