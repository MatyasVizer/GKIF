"""Layout and documents of the third estate. See ``estate_data_c.py``.

Written as a laboratory's software department might work: services are described by Backstage catalogue
files, most of them are deployed from a central repository with Helm values, the back office runs on
Amazon ECS and is described in Terraform, the clinical APIs are protobuf files with HTTP annotations,
and all runbooks live in one documentation repository. ``templates`` has the same contract as the one
in ``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_c import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
from experiments.estate_gen import Fact, m, to_yaml

Facts = dict[str, Fact]
REPO_OF = {name: repo for repo, names in REPOS.items() for name in names}
ENVIRONMENTS = ("production", "staging")
ON_ECS = REPOS["back-office"]
ROLES = ("create", "read", "cancel")


# ---------------------------------------------------------------- helpers

def f(name: str, suffix: str, form: str = "plain", argument: str | None = None) -> str:
    return m(f"{name}.{suffix}", form, argument)


def exists(facts: Facts, name: str, suffix: str) -> bool:
    fact = facts.get(f"{name}.{suffix}")
    return fact is not None and fact.value is not None


def needs(name: str, facts: Facts) -> list[str]:
    return list(facts[f"{name}.dependencies"].value) if exists(facts, name, "dependencies") else []


def environments(name: str) -> tuple[str, ...]:
    return ENVIRONMENTS if SERVICES[name]["timeout"][1] is not None else ("production",)


def pascal(name: str) -> str:
    return "".join(part.capitalize() for part in re.split(r"[-_]", name))


def camel(name: str) -> str:
    return name.split("_")[0] + pascal(name)[len(name.split("_")[0]):]


def placeholders(message: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", message)


def address(name: str, target: str) -> str:
    """Where ``name`` reaches ``target``: cluster names inside Kubernetes, private zones to and from ECS."""
    host = f(name, "dependencies", "member", target)
    inside = f"{REPO_OF[target]}.svc" if name not in ON_ECS else f"k8s.{ORG}.internal"
    zone = f"ecs.{ORG}.internal" if target in ON_ECS else inside
    return f"http://{host}.{zone}:{f(target, 'port')}"


def environment(name: str, where: str, facts: Facts) -> list[tuple[str, str]]:
    """Environment variables of a service in one environment, all as text."""
    form = "go" if REPO_OF[name] == "specimen-services" else "millis"
    rows = [(f(name, "config_key"), f(name, f"timeout.{where}", form))]
    if exists(facts, name, "retries"):
        rows.append(("OUTBOUND_RETRIES", f(name, "retries")))
    rows += [(f"{target.upper().replace('-', '_')}_URL", address(name, target)) for target in needs(name, facts)]
    rows.append(("LOG_LEVEL", "info" if where == "production" else "debug"))
    return rows


# ---------------------------------------------------------------- catalogue files

def catalog_info(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    spec: dict[str, object] = {"type": "service" if "create" in data else "worker", "lifecycle": "production",
                               "owner": f"group:{f(name, 'owner')}", "system": REPO_OF[name]}
    if "create" in data:
        spec["providesApis"] = [f"{name}-api"]
    if needs(name, facts):
        spec["dependsOn"] = [f"component:{f(name, 'dependencies', 'member', target)}" for target in needs(name, facts)]
    return "\n".join(to_yaml({
        "apiVersion": "backstage.io/v1alpha1", "kind": "Component",
        "metadata": {"name": name, "title": data["nickname"].capitalize(), "annotations": {
            "backstage.io/techdocs-ref": f"url:https://git.{ORG}.example/engineering-docs",
            f"{ORG}.example/runbook": f"runbooks/{name}.md"}},
        "spec": spec})) + "\n"


def organisation() -> str:
    parts = ["\n".join(to_yaml({
        "apiVersion": "backstage.io/v1alpha1", "kind": "Group",
        "metadata": {"name": team, "description": work.capitalize()},
        "spec": {"type": "team", "parent": "laboratory-software"}}))
        for team, work in TEAMS.items()]
    return "\n---\n".join(parts) + "\n"


# ---------------------------------------------------------------- deployment: Helm values

def helm_common(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    lines = [f"# {name}: settings that are the same everywhere.", f"nameOverride: {name}", "", "image:",
             f"  repository: {REGISTRY}/{name}", f'  tag: "{f(name, "version")}"', "", "service:", "  type: ClusterIP",
             f"  port: {f(name, 'port')}", "", "resources:", "  requests:", "    cpu: 150m", "  limits:",
             f"    memory: {f(name, 'memory_limit', 'mebi')}"]
    if "create" in data:
        lines += ["", "ingress:", "  className: nginx-internal", "  annotations:",
                  f'    nginx.ingress.kubernetes.io/proxy-body-size: {f(name, "payload_limit", "small_mebi")}',
                  f'    nginx.ingress.kubernetes.io/limit-rpm: "{f(name, "rate_limit")}"']
    return "\n".join(lines) + "\n"


def helm_values(name: str, where: str, facts: Facts) -> str:
    replicas = f(name, "replicas.production") if where == "production" else "1"
    lines = [f"replicaCount: {replicas}", ""]
    if name == "practice-portal":
        lines += ["# The variables are in the repository practice-web, folder config.", "envFromConfigMap: practice-portal-env"]
    else:
        lines.append("env:")
        for key, value in environment(name, where, facts):
            # A number has to be text here, and only addresses, durations with a unit and words are text already.
            shown = f'"{value}"' if key == "OUTBOUND_RETRIES" or value.endswith("|millis⟧") else value
            lines.append(f"  {key}: {shown}")
    if where == "production":
        lines += ["", "podDisruptionBudget:", "  maxUnavailable: 1"]
    return "\n".join(lines) + "\n"


def dotenv(name: str, where: str, facts: Facts) -> str:
    lines = [f"# {where.capitalize()} settings of the website. No secrets in this file.", f"NODE_ENV={where}"]
    return "\n".join(lines + [f"{key}={value}" for key, value in environment(name, where, facts)]) + "\n"


# ---------------------------------------------------------------- deployment: Terraform for Amazon ECS

ECS_MODULE = '''# One service on the shared cluster, with its log group and its name in the private zone.

variable "name" { type = string }
variable "image" { type = string }
variable "container_port" { type = number }
variable "desired_count" { type = number }
variable "memory" {
  type        = number
  description = "Hard limit of one task, in MiB"
}
variable "environment" { type = map(string) }

resource "aws_ecs_task_definition" "this" {
  family = var.name
  container_definitions = jsonencode([{
    name         = var.name
    image        = var.image
    memory       = var.memory
    portMappings = [{ containerPort = var.container_port }]
    environment  = [for key, value in var.environment : { name = key, value = value }]
  }])
}

resource "aws_ecs_service" "this" {
  name            = var.name
  cluster         = "back-office"
  desired_count   = var.desired_count
  task_definition = aws_ecs_task_definition.this.arn
}
'''


def terraform(name: str, where: str, facts: Facts) -> str:
    rows = environment(name, where, facts)
    if exists(facts, name, "payload_limit"):
        rows.append(("MAX_REQUEST_BYTES", f(name, "payload_limit", "bytes")))
    if exists(facts, name, "rate_limit"):
        rows.append(("REQUESTS_PER_MINUTE", f(name, "rate_limit")))
    # Aligned as `terraform fmt` does it. The key of the time limit is a marker, so its length is looked up.
    lengths = [len(str(facts[f"{name}.config_key"].value))] + [len(key) for key, _ in rows[1:]]
    settings = "\n".join(f'    {key}{" " * (max(lengths) - length)} = "{value}"'
                         for (key, value), length in zip(rows, lengths))
    count = f(name, "replicas.production") if where == "production" else "1"
    return f'''module "{name.replace("-", "_")}" {{
  source = "../modules/ecs-service"

  name           = "{name}"
  image          = "{REGISTRY}/{name}:{f(name, "version")}"
  container_port = {f(name, "port")}
  desired_count  = {count}
  memory         = {f(name, "memory_limit")}

  environment = {{
{settings}
  }}
}}
'''


# ---------------------------------------------------------------- API descriptions

ROLE_WORDS = {"create": ("create", "Add an entry", "201"), "read": ("get", "Return one entry", "200"),
              "cancel": ("close", "Close an entry", "204")}


def openapi(name: str, facts: Facts) -> dict:
    """OpenAPI description. Operations on the same path share one entry."""
    data = SERVICES[name]
    groups: dict[str, list[str]] = {}
    for role in ROLES:
        if exists(facts, name, f"endpoint.{role}"):
            groups.setdefault(str(facts[f"{name}.endpoint.{role}"].value).split(" ")[1], []).append(role)
    paths = {}
    for path, roles in groups.items():
        entry: dict[str, object] = {}
        for role in roles:
            verb, summary, status = ROLE_WORDS[role]
            entry[str(facts[f"{name}.endpoint.{role}"].value).split(" ")[0].lower()] = {
                "operationId": f"{verb}{pascal(name)}Entry", "summary": summary,
                "responses": {status: {"description": "Done"},
                              "504": {"description": f"Problem document with code {f(name, 'error_code')}"}}}
        noted = "".join(f(name, f"endpoint.{role}", "noted", "path") for role in roles[1:])
        paths[f(name, f"endpoint.{roles[0]}", "path") + noted] = entry
    return {"openapi": "3.0.1",
            "info": {"title": f"{data['nickname'].capitalize()} API", "description": data["about"],
                     "version": f(name, "version")},
            "servers": [{"url": f"http://localhost:{f(name, 'port')}", "description": "On your own machine"}],
            "paths": paths}


def openapi_yaml(name: str, facts: Facts) -> str:
    document = openapi(name, facts)
    document["info"]["version"] = f'"{document["info"]["version"]}"'
    return "\n".join(to_yaml(document)) + "\n"


def protobuf(name: str, facts: Facts) -> str:
    title = pascal(name)
    noun = {"result-store": "ResultSheet", "reference-ranges": "NormalRange"}[name]
    key = placeholders(SERVICES[name]["read"])[0]
    version = re.search(r"/(v\d+)/", SERVICES[name]["read"])[1]
    return f'''syntax = "proto3";

package {ORG}.clinical.{name.replace("-", "")}.{version};

import "google/api/annotations.proto";

// {SERVICES[name]["about"]}
// A call that takes too long ends with DEADLINE_EXCEEDED and the reason {f(name, "error_code")}.
service {title} {{
  rpc Create{noun}(Create{noun}Request) returns ({noun}) {{
    option (google.api.http) = {{
      post: "{f(name, "endpoint.create", "path")}"
      body: "*"
    }};
  }}

  rpc Get{noun}(Get{noun}Request) returns ({noun}) {{
    option (google.api.http) = {{
      get: "{f(name, "endpoint.read", "path")}"
    }};
  }}
}}

message Create{noun}Request {{
  {noun} entry = 1;
}}

message Get{noun}Request {{
  string {key} = 1;
}}

message {noun} {{
  string {key} = 1;
  string species = 2;
  string test_code = 3;
}}
'''


# ---------------------------------------------------------------- build files and code

def gradle_properties(name: str) -> str:
    return f"group=example.{ORG}\nversion={f(name, 'version')}\njavaVersion=21\n"


def project_file(name: str) -> str:
    return f"""<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <AssemblyName>Quillhaven.Clinical.{pascal(name)}</AssemblyName>
    <Version>{f(name, "version")}</Version>
    <Nullable>enable</Nullable>
  </PropertyGroup>

</Project>
"""


def package_json(name: str) -> str:
    return json.dumps({"name": f"@{ORG}/{name}", "version": f(name, "version"), "private": True,
                       "scripts": {"build": "tsc -p .", "start": "node dist/main.js", "test": "vitest run"},
                       "devDependencies": {"typescript": "^5.6.0", "vitest": "^2.1.0"}}, indent=2, ensure_ascii=False) + "\n"


def routes(name: str, facts: Facts) -> list[tuple[str, str, str]]:
    """Role, HTTP method and path marker of every call that a service offers."""
    return [(role, str(facts[f"{name}.endpoint.{role}"].value).split(" ")[0], f(name, f"endpoint.{role}", "path"))
            for role in ROLES if exists(facts, name, f"endpoint.{role}")]


def java_class(name: str, facts: Facts) -> str:
    data, title = SERVICES[name], pascal(name)
    code2, message2 = data["second_error"]

    def failure(method: str, code: str, message: str) -> str:
        arguments = [camel(p) for p in placeholders(message)]
        shown = re.sub(r"\{\w+\}", "%s", message)
        return (f"    static IllegalStateException {method}({', '.join(f'String {a}' for a in arguments)}) {{\n"
                f'        return new IllegalStateException(\n                "{code}: {shown}".formatted({", ".join(arguments)}));\n    }}\n')

    handlers = "".join(f'\n    @{method.capitalize()}Mapping("{path}")\n    void {ROLE_WORDS[role][0]}() {{\n'
                       "        // The work is done in the domain module.\n    }\n" for role, method, path in routes(name, facts))
    kind = "@RestController" if handlers else "@Component"
    imported = "org.springframework.web.bind.annotation.*" if handlers else "org.springframework.stereotype.Component"
    return f'''package example.{ORG}.{name.replace("-", "")};

import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import {imported};

/** {data["about"]} */
{kind}
class {title}Application {{

    /** There is no default, so that a missing setting stops the start. */
    @Value("${{{f(name, "config_key")}}}")
    Duration limit;

    @Value("${{OUTBOUND_RETRIES}}")
    int outboundRetries;
{handlers}
{failure("tookTooLong", f(name, "error_code"), data["timeout_error"])}
{failure("refused", code2, message2)}}}
'''


def csharp_program(name: str, facts: Facts) -> str:
    data, title = SERVICES[name], pascal(name)
    code2, message2 = data["second_error"]

    def failure(method: str, code: str, message: str) -> str:
        arguments = ", ".join(f"string {camel(p)}" for p in placeholders(message))
        shown = re.sub(r"\{(\w+)\}", lambda hit: "{" + camel(hit[1]) + "}", message)
        return f'    public static Exception {method}({arguments}) =>\n        new InvalidOperationException($"{code}: {shown}");\n'

    mapped = "".join(f'app.Map{method.capitalize()}("{path}", () => Results.Accepted());\n' for _, method, path in routes(name, facts))
    return f'''// {data["about"]}
var builder = WebApplication.CreateBuilder(args);
var limit = TimeSpan.FromMilliseconds(int.Parse(builder.Configuration["{f(name, "config_key")}"]!));
builder.Services.AddRequestTimeouts(options => options.DefaultPolicy = new() {{ Timeout = limit }});

var app = builder.Build();
{mapped}app.Run("http://0.0.0.0:{f(name, "port")}");

static class {title}Errors
{{
{failure("TookTooLong", f(name, "error_code"), data["timeout_error"])}
{failure("Refused", code2, message2)}}}
'''


def typescript_main(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    code2, message2 = data["second_error"]

    def failure(method: str, code: str, message: str) -> str:
        arguments = ", ".join(f"{camel(p)}: string" for p in placeholders(message))
        shown = re.sub(r"\{(\w+)\}", lambda hit: "${" + camel(hit[1]) + "}", message)
        return f"export function {method}({arguments}): Error {{\n  return new Error(`{code}: {shown}`);\n}}\n"

    mapped = "".join(f'app.{method.lower()}("{path}", async () => ({{ ok: true }}));\n'
                     for _, method, path in routes(name, facts))
    return f'''import {{ createApp }} from "@{ORG}/http";

const limitMs = Number(process.env.{f(name, "config_key")});
const retries = Number(process.env.OUTBOUND_RETRIES);

{failure("tookTooLong", f(name, "error_code"), data["timeout_error"])}
{failure("refused", code2, message2)}
const app = createApp({{ name: "{name}", limitMs, retries }});
{mapped}
await app.listen({f(name, "port")});
'''


# ---------------------------------------------------------------- sentences

def relies(name: str, facts: Facts) -> str:
    if not needs(name, facts):
        return f"{name} depends on no other service."
    return f"{name} depends on {f(name, 'dependencies', 'list')}."


def barred(name: str) -> str:
    if not SERVICES[name]["forbidden_caller"]:
        return ""
    return f"{f(name, 'forbidden_caller')} is not allowed to call {name}."


def on_failure(name: str, facts: Facts) -> str:
    """What happens when an outgoing call fails, with the reason that fits the present value."""
    if not exists(facts, name, "retries"):
        return ""
    if facts[f"{name}.retries"].value == 0:
        return f"{name} makes {f(name, 'retries', 'retry_noun')} when an outgoing call fails. {SERVICES[name]['no_retry']}"
    return f"{name} makes {f(name, 'retries', 'retry_noun')} when an outgoing call fails, then the error goes to the log."


# ---------------------------------------------------------------- READMEs of the services

def specimen_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    text = f"""# {name}

{data["about"]}

- **Owner:** {f(name, "owner", "title")}
- **Version:** {f(name, "version")}
- **Port:** {f(name, "port")}
- **Runbook:** `engineering-docs/runbooks/{name}.md`

"""
    if "create" in data:
        text += f"""## API

The contract is `contracts/{name}.openapi.yaml`.

- `{f(name, "endpoint.create")}` adds an entry.
- `{f(name, "endpoint.read")}` returns an entry.
"""
        if exists(facts, name, "endpoint.cancel"):
            text += f"- `{f(name, 'endpoint.cancel')}` takes an entry back, as long as no test has begun.\n"
        text += f"""
The ingress lets {f(name, "rate_limit", "req_min")} through per client. It refuses a request body above {f(name, "payload_limit", "short")}.

"""
    return text + f"""## Relations

{relies(name, facts)} {barred(name)}

## Worth knowing

{data["note"]}
"""


def clinical_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    text = f"""# {name}

{data["about"]} {data["note"]}

**Team:** `{f(name, "owner")}`

"""
    if "create" in data:
        text += f"""## Contract

The gRPC contract is in `proto/`. The same calls are open to HTTP clients, on port {f(name, "port")}:

1. `{f(name, "endpoint.create")}` stores a new entry
2. `{f(name, "endpoint.read")}` reads one entry

A request body can hold {f(name, "payload_limit", "short")} at most. The rate limit for a client is {f(name, "rate_limit")} requests per minute.

"""
    else:
        text += f"""## Contract

None. {name} is a worker. Port {f(name, "port")} serves the health check and nothing else.

"""
    return text + f"""## Dependencies

{relies(name, facts)} {barred(name)}

{on_failure(name, facts)}

## Build

`dotnet test`, then `dotnet publish`. The version ({f(name, "version")} at present) is in the project file.
"""


def web_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    table = [f"| `{f(name, 'config_key')}` | {f(name, 'timeout.production', 'millis')} | {f(name, 'timeout.staging', 'millis')} |",
             f"| `OUTBOUND_RETRIES` | {f(name, 'retries')} | {f(name, 'retries')} |"]
    cancel = f"\n{f(name, 'endpoint.cancel')}" if exists(facts, name, "endpoint.cancel") else ""
    return f"""# @{ORG}/{name}

{data["about"]}

## Getting started

```sh
npm ci
npm run build
npm start        # http://localhost:{f(name, "port")}
```

The current version of {name} is {f(name, "version")}.

## Environment variables

| Variable | Production | Staging |
|---|---|---|
{chr(10).join(table)}

A variable that ends in `_MS` is in milliseconds.

## HTTP interface

```
{f(name, "endpoint.create")}
{f(name, "endpoint.read")}{cancel}
```

Quota: {f(name, "rate_limit")} requests per minute for each client. Maximum body size: {f(name, "payload_limit", "short")}.

## Working with other services

{relies(name, facts)} {barred(name)}

{data["note"]}

## Maintainers

This repository belongs to {f(name, "owner", "title")}.
"""


def office_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    limits = []
    if exists(facts, name, "payload_limit"):
        limits.append(f"The largest request body it takes is {f(name, 'payload_limit', 'short')}.")
    if exists(facts, name, "rate_limit"):
        limits.append(f"The rate limit is {f(name, 'rate_limit', 'req_min')}.")
    cancel = f" An entry is called off with `{f(name, 'endpoint.cancel')}`." if exists(facts, name, "endpoint.cancel") else ""
    return f"""# {name}

## Overview

{data["about"]} {data["note"]}

## Interface

{name} listens on port {f(name, "port")}. New entries arrive with `{f(name, "endpoint.create")}`, and `{f(name, "endpoint.read")}` gives one back.{cancel} {" ".join(limits)}

## Integration

{relies(name, facts)} {barred(name)}

{on_failure(name, facts)}

## Contacts

{f(name, "owner", "title")} maintains {name}. Release {f(name, "version")} is live.
"""


def repository_readme(repo: str, title: str, text: str) -> str:
    rows = "\n".join(f"- `{name}`: {SERVICES[name]['about'][0].lower()}{SERVICES[name]['about'][1:]}" for name in REPOS.get(repo, []))
    return f"# {title}\n\n{text}\n" + (f"\n{rows}\n" if rows else "")


# ---------------------------------------------------------------- runbooks

def runbook(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    code2 = data["second_error"][0]
    first = (f"Open the dashboard of the services it depends on. In most cases one of them is slow and {name} is only the messenger."
             if needs(name, facts) else "Open the dashboard of its database. Nothing else stands behind this service.")
    baseline = [f"- In production, {name} runs {f(name, 'replicas.production')} replicas.",
                f"- In production, a request is aborted after {f(name, 'timeout.production', 'clock')}."]
    if "staging" in environments(name):
        baseline.append(f"- In staging, a request is aborted after {f(name, 'timeout.staging', 'clock')}.")
    else:
        baseline.append(f"- {name} is not deployed to staging.")
    baseline.append(f"- Memory cap per replica: {f(name, 'memory_limit', 'short')}")
    if exists(facts, name, "retries"):
        baseline.append(f"- Outgoing calls: {f(name, 'retries', 'retry_noun')}")
    where = f"back-office/infra/production/{name}.tf" if name in ON_ECS else f"delivery/apps/{name}/values-production.yaml"
    if name == "practice-portal":
        where = "practice-web/config/production.env"
    return f"""# Runbook: {name}

{data["about"]}

## Alert {f(name, "error_code")}

**Meaning.** The work was not done in time and has been dropped. The variable `{f(name, "config_key")}` in `{where}` sets the limit.

**First step.** {first}

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert {code2}

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

{data["remedy"]}

## Baseline

{chr(10).join(baseline)}

## Escalation

{f(name, "owner", "title")} is the owning team. Call them when the first steps have not helped.
"""


# ---------------------------------------------------------------- shared pages

def home(facts: Facts) -> str:
    return f"""# Engineering at {COMPANY}

This site is for everybody who writes or runs software in the laboratory. It is reviewed twice a year. Last change: ⟪date⟫.

- [Service catalogue](docs/service-catalogue.md): what exists and what people call it
- [Teams](docs/teams.md): whom to talk to
- [Timeouts and quotas](docs/timeouts-and-quotas.md): the numbers in one place
- [Service map](docs/service-map.md): which service needs which
- [Support rota](docs/support-rota.md): what to do when the phone rings
- [Shipping a release](docs/shipping-a-release.md)

Runbooks are in `runbooks/`, proposals that were accepted in `rfcs/`, and the write-ups of bad days in `postmortems/`.
"""


def service_catalogue(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {f(name, 'port')} | {f(name, 'version')} | {REPO_OF[name]} |"
                     for name in sorted(SERVICES))
    codes = "\n".join(f"- `{f(name, 'error_code')}` comes from {name}" for name in sorted(SERVICES))
    return f"""# Service catalogue

Generated by hand from the `catalog-info.yaml` files, usually on the first Monday of the month.

| Service | Port | Version | Repository |
|---|---|---|---|
{rows}

## Codes for a missed time limit

{codes}
"""


def teams_page(facts: Facts) -> str:
    parts = []
    for team, work in TEAMS.items():
        owned = [name for name in SERVICES if facts[f"{name}.owner"].value == team]
        names = " and ".join([", ".join(owned[:-1]), owned[-1]]) if len(owned) > 1 else "".join(owned) or "no service"
        noted = "".join(f(name, "owner", "noted") for name in owned)
        parts.append(f"## {team.replace('-', ' ').title()}\n\nField: {work}.\n\n`{team}` owns {names}.{noted}\n")
    return "# Teams\n\nA team answers for its services by day and by night.\n\n" + "\n".join(parts)


def timeouts_page(facts: Facts) -> str:
    times = "\n".join(
        f"| {name} | {f(name, 'timeout.production', 'short')} | "
        f"{f(name, 'timeout.staging', 'short') if 'staging' in environments(name) else 'not deployed'} | "
        f"`{f(name, 'config_key')}` |" for name in SERVICES)
    quotas = "\n".join(
        f"- {name}: {f(name, 'rate_limit', 'req_min') if exists(facts, name, 'rate_limit') else 'no quota'}"
        for name in SERVICES if "create" in SERVICES[name])
    return f"""# Timeouts and quotas

The deployment files decide. This page is for planning and for arguments.

## Request timeouts

| Service | Timeout in production | Timeout in staging | Variable |
|---|---|---|---|
{times}

The database in staging is a small one, which is why most values are higher there.

## Rate limits per client

{quotas}
"""


def service_map(facts: Facts) -> str:
    lines = "\n".join(f"- {relies(name, facts)}" for name in SERVICES if needs(name, facts))
    leaves = " and ".join(name for name in SERVICES if not needs(name, facts))
    rules = "\n".join(f"1. {barred(name)}" for name in SERVICES if SERVICES[name]["forbidden_caller"])
    return f"""# Service map

{lines}

At the bottom of the map are {leaves}.

## Calls we have ruled out

{rules}

A rule is lifted by an RFC and in no other way.
"""


def support_rota(facts: Facts) -> str:
    return f"""# Support rota

One engineer carries the phone for all services. A turn on the rota lasts {m("platform.rota_length", "long")} and changes hands on Wednesday at noon, when both are in the building.

## When you are called

1. Acknowledge the page within {m("platform.page_reply", "long")}. The lab bench stands still while you look for your laptop, so be quick.
2. Find the runbook by the code in the alert.
3. Tell the shift leader in the lab what you know, in words that need no explanation.
4. Afterwards, open a ticket for the owning team, even when all is well again.

## What you may look at

Every look at a patient record is written to the audit trail, which is kept for {m("platform.audit_retention", "long")}. This is a condition of our accreditation and applies to the person with the phone as well.
"""


def shipping(facts: Facts) -> str:
    return f"""# Shipping a release

1. Merge. The pipeline builds the image and deploys it to staging.
2. Let the release soak in staging for {m("platform.staging_soak", "long")}. The time covers one night run of the instruments, which finds more than our tests do.
3. Promote it with a pull request to `delivery`, or to `infra/` in `back-office`.

The version is written in the build file, in the deployment and in the README. Change all of them in one pull request.

Workers skip the second step, since they are not deployed to staging.
"""


def rfc_head(number: int, title: str) -> str:
    return f"# RFC {number}: {title}\n\n| Status | Discussed by |\n|---|---|\n| Accepted | all teams |\n\n"


def rfc_unsigned(facts: Facts) -> str:
    return rfc_head(4, "Unsigned results stay inside") + f"""## Problem

A practice once treated a dog on the strength of a value that a vet had not yet looked at. The value was wrong. It had reached the website because the website read the raw sheets.

## Proposal

{barred("result-store")} The website shows reports, and a report is only built from a signed sheet.

## Notes on speed

Reading a report takes longer than reading a sheet. result-store answers or gives up after {f("result-store", "timeout.production", "long")} in production, and that is not where the time goes.

## Alternatives

A flag for unsigned values was discussed. Flags are overlooked.
"""


def rfc_instruments(facts: Facts) -> str:
    return rfc_head(9, "Instruments repeat, the bridge does not") + f"""## Problem

After a network fault the same run was stored three times: once by the instrument, and again by our own code.

## Proposal

analyser-bridge makes {f("analyser-bridge", "retries", "retry_noun")}. {SERVICES["analyser-bridge"]["no_retry"]}

An instrument also must not bring samples into being. {barred("sample-registration")} A run for an unknown number is put aside for a person.

## Alternatives

Recognising duplicates by their checksum. Two instruments round differently, so the checksums differ.
"""


def rfc_bodies(facts: Facts) -> str:
    return rfc_head(13, "Each service sets its own body limit") + f"""## Problem

One limit for all was too small for the instruments and too generous for everything else.

## Proposal

- analyser-bridge takes a request body of up to {f("analyser-bridge", "payload_limit", "short")}, because an instrument may send its curves.
- reference-ranges takes a request body of up to {f("reference-ranges", "payload_limit", "short")}. A table is text.

Whoever wants more explains it in the pull request.

## Alternatives

Uploading to a bucket first. It is the better design and more work than we have time for this year.
"""


def postmortem(facts: Facts) -> str:
    return f"""# Postmortem: the quiet review queue

*Night of 17 March. Nobody was at fault; the write-up is about the system.*

## Impact

Forty-one cases were seen by a vet only the next morning. Two of them were urgent.

## Timeline

- Shortly after ten, the export to the university began and result-store became slow.
- review-queue started to log `{f("review-queue", "error_code")}`.
- The page was not acknowledged within the {m("platform.page_reply", "long")} we have agreed on, because the phone was on silent.
- At six the shift leader in the lab noticed that nobody had asked them anything all night.

## Why it took so long

In production, review-queue is given {f("review-queue", "timeout.production", "clock")} for a step. It makes {f("review-queue", "retries", "retry_noun")}, each as slow as the first. With {f("review-queue", "replicas.production")} replicas in production, two difficult cases were enough to hold up all others.

The log of the other side was full of `{f("result-store", "error_code")}`. That was the place to look.

## Follow-up

- The export now runs on Sundays.
- The phone rings through when it is on silent.
"""


def mkdocs() -> str:
    return "\n".join(to_yaml({
        "site_name": "Quillhaven engineering", "docs_dir": ".", "theme": {"name": "material"},
        "nav": [{"Home": "README.md"}, {"Service catalogue": "docs/service-catalogue.md"}, {"Teams": "docs/teams.md"},
                {"Timeouts and quotas": "docs/timeouts-and-quotas.md"}, {"Service map": "docs/service-map.md"},
                {"Support rota": "docs/support-rota.md"}, {"Shipping a release": "docs/shipping-a-release.md"}]})) + "\n"


# ---------------------------------------------------------------- putting it together

def templates(facts: Facts) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files: dict[str, str] = {}

    files["specimen-services/README.md"] = repository_readme(
        "specimen-services", "Specimen services", "A Gradle build with three Spring Boot applications. "
        "Run `./gradlew build` before you push. They are deployed from the repository `delivery`.")
    for name in REPOS["specimen-services"]:
        base = f"specimen-services/{name}"
        files[f"{base}/README.md"] = specimen_readme(name, facts)
        files[f"{base}/catalog-info.yaml"] = catalog_info(name, facts)
        files[f"{base}/gradle.properties"] = gradle_properties(name)
        files[f"{base}/src/main/java/example/{ORG}/{name.replace('-', '')}/{pascal(name)}Application.java"] = java_class(name, facts)
        if "create" in SERVICES[name]:
            files[f"specimen-services/contracts/{name}.openapi.yaml"] = openapi_yaml(name, facts)

    files["clinical/README.md"] = repository_readme(
        "clinical", "Clinical", "One .NET solution for the measured values. The people who wrote it sit next to the vets, "
        "and it shows in the names.")
    for name in REPOS["clinical"]:
        base = f"clinical/src/{pascal(name)}"
        files[f"{base}/README.md"] = clinical_readme(name, facts)
        files[f"{base}/catalog-info.yaml"] = catalog_info(name, facts)
        files[f"{base}/{pascal(name)}.csproj"] = project_file(name)
        files[f"{base}/Program.cs"] = csharp_program(name, facts)
        if "create" in SERVICES[name]:
            files[f"clinical/proto/{name.replace('-', '_')}.proto"] = protobuf(name, facts)

    for name in ("practice-portal", "report-composer"):
        repo = REPO_OF[name]
        files[f"{repo}/README.md"] = web_readme(name, facts)
        files[f"{repo}/catalog-info.yaml"] = catalog_info(name, facts)
        files[f"{repo}/package.json"] = package_json(name)
        files[f"{repo}/src/main.ts"] = typescript_main(name, facts)
        files[f"{repo}/docs/openapi.json"] = json.dumps(openapi(name, facts), indent=2, ensure_ascii=False) + "\n"
    for where in ENVIRONMENTS:
        files[f"practice-web/config/{where}.env"] = dotenv("practice-portal", where, facts)

    files["back-office/README.md"] = repository_readme(
        "back-office", "Back office", "Three small programs that the laboratory could not do without. They run on Amazon "
        "ECS; `infra/` holds one folder per environment.")
    files["back-office/infra/modules/ecs-service/main.tf"] = ECS_MODULE
    for name in REPOS["back-office"]:
        base = f"back-office/packages/{name}"
        files[f"{base}/README.md"] = office_readme(name, facts)
        files[f"{base}/catalog-info.yaml"] = catalog_info(name, facts)
        files[f"{base}/package.json"] = package_json(name)
        files[f"{base}/openapi.yaml"] = openapi_yaml(name, facts)
        files[f"{base}/src/main.ts"] = typescript_main(name, facts)
        for where in ENVIRONMENTS:
            files[f"back-office/infra/{where}/{name}.tf"] = terraform(name, where, facts)

    files["delivery/README.md"] = repository_readme(
        "delivery", "Delivery", "What runs on the Kubernetes cluster is what is in this repository. Each folder in `apps/` "
        "holds the values for our common Helm chart: `values.yaml` for all environments, and one more file per environment. "
        "Argo CD applies a change within minutes of the merge.\n\nThe back office is not here. It has its own `infra/` folder.")
    for name in (n for n in SERVICES if n not in ON_ECS):
        base = f"delivery/apps/{name}"
        files[f"{base}/values.yaml"] = helm_common(name, facts)
        for where in environments(name):
            files[f"{base}/values-{where}.yaml"] = helm_values(name, where, facts)

    files["engineering-docs/mkdocs.yml"] = mkdocs()
    files["engineering-docs/org.yaml"] = organisation()
    for name in SERVICES:
        files[f"engineering-docs/runbooks/{name}.md"] = runbook(name, facts)
    for path, page in {
        "README.md": home, "docs/service-catalogue.md": service_catalogue, "docs/teams.md": teams_page,
        "docs/timeouts-and-quotas.md": timeouts_page, "docs/service-map.md": service_map,
        "docs/support-rota.md": support_rota, "docs/shipping-a-release.md": shipping,
        "rfcs/0004-unsigned-results-stay-inside.md": rfc_unsigned,
        "rfcs/0009-instruments-repeat-the-bridge-does-not.md": rfc_instruments,
        "rfcs/0013-each-service-sets-its-own-body-limit.md": rfc_bodies,
        "postmortems/2026-03-17-the-quiet-review-queue.md": postmortem,
    }.items():
        files[f"engineering-docs/{path}"] = page(facts)
    # Optional sentences leave spaces at the end of a line, or an empty paragraph, when they are absent.
    return {path: re.sub(r"\n{3,}", "\n\n", re.sub(r"[ ]+\n", "\n", text)) if path.endswith(".md") else text
            for path, text in files.items()}
