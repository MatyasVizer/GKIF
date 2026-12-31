"""Layout and documents of the seventh estate. See ``estate_data_g.py``.

Written as the small software department of a wholesale bakery might work: the programs run on Amazon ECS and
each has one CloudFormation template that serves both environments; the shopkeepers' web pages run at an outside
Cloud Foundry host; each program reads its settings from the file that its framework expects (Quarkus, Dynaconf,
TOML for Rust, Symfony); KrakenD lets in the handhelds and the shops and counts their requests; a register in
CSV says which squad has which program; and the shared documents are an mdBook with night pages sorted by symptom.
``templates`` has the same contract as the one in ``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_g import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
from experiments.estate_gen import Fact, m, to_yaml

Facts = dict[str, Fact]
REPO_OF = {name: repo for repo, names in REPOS.items() for name in names}
ENVIRONMENTS = ("production", "staging")
ROLES = ("create", "read", "cancel")
STATUS = {"create": 201, "read": 200, "cancel": 204}


# ---------------------------------------------------------------- helpers

def v(name: str, suffix: str, form: str = "plain", argument: str | None = None) -> str:
    return m(f"{name}.{suffix}", form, argument)


def number(name: str, suffix: str, form: str = "plain") -> str:
    return m(f"{name}.{suffix}", form, number=True)


def has(facts: Facts, name: str, suffix: str) -> bool:
    fact = facts.get(f"{name}.{suffix}")
    return fact is not None and fact.value is not None


def is_api(name: str) -> bool:
    return "create" in SERVICES[name]


def environments(name: str) -> tuple[str, ...]:
    return ENVIRONMENTS if SERVICES[name]["timeout"][1] is not None else ("production",)


def called(name: str, facts: Facts) -> list[str]:
    return list(facts[f"{name}.dependencies"].value) if has(facts, name, "dependencies") else []


def fields(message: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", message)


def an(noun: str) -> str:
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def operations(name: str, facts: Facts) -> list[tuple[str, str, str]]:
    """Role, HTTP method and path (without marker) of every request a service answers."""
    return [(role, *str(facts[f"{name}.endpoint.{role}"].value).split(" "))
            for role in ROLES if has(facts, name, f"endpoint.{role}")]


def by_path(name: str, facts: Facts) -> list[tuple[str, str, list[tuple[str, str]]]]:
    """Marker of a path, the path itself, and the roles and methods on it. Requests on one path share its line."""
    grouped: dict[str, list[tuple[str, str]]] = {}
    for role, method, path in operations(name, facts):
        grouped.setdefault(path, []).append((role, method))
    return [(v(name, f"endpoint.{entries[0][0]}", "path")
             + "".join(v(name, f"endpoint.{role}", "noted", "path") for role, _ in entries[1:]), path, entries)
            for path, entries in grouped.items()]


def host(name: str) -> str:
    return f"http://{name}.{ORG}.internal:{v(name, 'port')}"


def address(name: str, target: str) -> str:
    return f"http://{v(name, 'dependencies', 'member', target)}.{ORG}.internal:{v(target, 'port')}"


def squad(name: str) -> str:
    return f"{v(name, 'owner', 'crew')} squad"


def as_json(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def as_yaml(value: object) -> str:
    return "\n".join(to_yaml(value)) + "\n"


def errors(name: str) -> list[tuple[str, str, str, list[str]]]:
    """Name in the code, error code, message and its fields, for both errors of a service."""
    data = SERVICES[name]
    code, message = data["second_error"]
    return [("out_of_time", v(name, "error_code"), data["timeout_error"], fields(data["timeout_error"])),
            ("not_accepted", code, message, fields(message))]


def camel(text: str) -> str:
    first, *rest = text.split("_")
    return first + "".join(part.capitalize() for part in rest)


# ---------------------------------------------------------------- deployment

def cloudformation(name: str, facts: Facts) -> str:
    memory = int(facts[f"{name}.memory_limit"].value)
    cpu = max(256, memory // 2) if memory <= 2048 else 1024
    count = {"production": v(name, "replicas.production"), "staging": "1"}
    return as_yaml({
        "AWSTemplateFormatVersion": '"2010-09-09"',
        "Description": f"{name}, {SERVICES[name]['nickname']}",
        "Parameters": {"Stage": {"Type": "String", "AllowedValues": list(environments(name))}},
        "Mappings": {"Size": {stage: {"Tasks": count[stage]} for stage in environments(name)}},
        "Resources": {
            "TaskDefinition": {"Type": "AWS::ECS::TaskDefinition", "Properties": {
                "Family": name, "NetworkMode": "awsvpc", "RequiresCompatibilities": ["FARGATE"],
                "Cpu": str(cpu), "Memory": v(name, "memory_limit"),
                "ContainerDefinitions": [{
                    "Name": name, "Image": f"{REGISTRY}/{name}:{v(name, 'version')}",
                    "PortMappings": [{"ContainerPort": v(name, "port")}],
                    "Environment": [{"Name": "STAGE", "Value": {"Ref": "Stage"}}]}],
                "Tags": [{"Key": "squad", "Value": v(name, "owner")}]}},
            "Service": {"Type": "AWS::ECS::Service", "Properties": {
                "Cluster": {"Fn::Sub": f"{ORG}-${{Stage}}"},
                "TaskDefinition": {"Ref": "TaskDefinition"},
                "LaunchType": "FARGATE",
                "DesiredCount": {"Fn::FindInMap": ["Size", {"Ref": "Stage"}, "Tasks"]},
                "ServiceRegistries": [{"RegistryArn": {"Fn::ImportValue": f"{ORG}-names-{name}"}}]}},
        }})


def foundry_manifest(environment: str) -> str:
    name = "chapati"
    count = v(name, "replicas.production") if environment == "production" else "1"
    site = "shops" if environment == "production" else "shops-staging"
    return as_yaml({"applications": [{
        "name": name, "instances": count, "memory": v(name, "memory_limit", "compose_size"),
        "docker": {"image": f"{REGISTRY}/{name}:{v(name, 'version')}"},
        "routes": [{"route": f"{site}.{ORG}.example"}],
        "env": {"APP_ENV": "prod" if environment == "production" else "staging"},
        "metadata": {"labels": {"squad": v(name, "owner")}}}]})


def dockerfile(name: str) -> str:
    if REPO_OF[name] == "dispatch":
        return f"""FROM rust:1.83 AS build
WORKDIR /src
COPY . .
RUN cargo build --release

FROM debian:bookworm-slim
COPY --from=build /src/target/release/{name} /usr/local/bin/{name}
COPY config /etc/{name}
EXPOSE {v(name, "port")}
CMD ["{name}"]
"""
    return f"""FROM eclipse-temurin:21-jre
COPY build/quarkus-app /app
EXPOSE {v(name, "port")}
CMD ["java", "-jar", "/app/quarkus-run.jar"]
"""


def krakend(facts: Facts) -> str:
    endpoints = []
    for name in SERVICES:
        if not has(facts, name, "rate_limit"):
            continue
        for role, method, _ in operations(name, facts):
            path = v(name, f"endpoint.{role}", "path")
            endpoints.append({
                "endpoint": path, "method": method,
                "backend": [{"host": [host(name)], "url_pattern": path}],
                "extra_config": {"qos/ratelimit/router": {
                    "client_max_rate": number(name, "rate_limit"), "every": "1m",
                    "strategy": "header", "key": "X-Client-Id"}}})
    return as_json({"$schema": "https://www.krakend.io/schema/v2.7/krakend.json", "version": 3,
                    "name": f"{ORG} gateway", "endpoints": endpoints})


# ---------------------------------------------------------------- orders-and-accounts: Java with Quarkus

def quarkus_settings(name: str, facts: Facts) -> str:
    lines = [f"quarkus.application.name={name}", f"quarkus.http.port={v(name, 'port')}",
             f"quarkus.http.limits.max-body-size={v(name, 'payload_limit', 'compose_size')}", "",
             *(f"%{stage}.{name}.{v(name, 'config_key')}={v(name, f'timeout.{stage}', 'go')}" for stage in environments(name)),
             f"{name}.max-retries={v(name, 'retries')}", "",
             *(f"quarkus.rest-client.{target}.url={address(name, target)}" for target in called(name, facts)), "",
             "quarkus.log.level=INFO", "%staging.quarkus.log.level=DEBUG"]
    return "\n".join(lines) + "\n"


def gradle(name: str) -> str:
    return f"""plugins {{
    java
    id("io.quarkus") version "3.17.5"
}}

group = "example.{ORG}"
version = "{v(name, "version")}"

dependencies {{
    implementation(enforcedPlatform("io.quarkus.platform:quarkus-bom:3.17.5"))
    implementation("io.quarkus:quarkus-rest-jackson")
    implementation("io.quarkus:quarkus-rest-client")
}}
"""


def java_resource(name: str, facts: Facts) -> str:
    title = name.capitalize()
    text = f"""package example.{ORG}.{name};

import jakarta.ws.rs.*;
import jakarta.ws.rs.core.Response;
import java.time.Duration;
import org.eclipse.microprofile.config.inject.ConfigProperty;

/** {SERVICES[name]["about"]} */
@Path("/")
public class {title}Resource {{

    @ConfigProperty(name = "{name}.{v(name, "config_key")}")
    Duration timeLimit;

    @ConfigProperty(name = "{name}.max-retries")
    int maxRetries;
"""
    for role, method, path in operations(name, facts):
        arguments = ", ".join(f'@PathParam("{field}") String {camel(field)}' for field in fields(path))
        text += (f'\n    @{method}\n    @Path("{v(name, f"endpoint.{role}", "path")}")\n'
                 f"    public Response {role}({arguments}) {{\n        return Response.status({STATUS[role]}).build();\n    }}\n")
    return text + "}\n"


def java_problems(name: str) -> str:
    text = f"package example.{ORG}.{name};\n\n/** The errors that callers of {name} may see. */\nfinal class Problems {{\n"
    for function, code, message, names in errors(name):
        joined = re.sub(r"\{(\w+)\}", r'" + \1 + "', message)
        expression = f'"{code}: {joined}"'.replace(' + ""', "")
        text += (f"\n    static RuntimeException {camel(function)}({', '.join(f'String {field}' for field in names)}) {{\n"
                 f"        return new RuntimeException({expression});\n    }}\n")
    return text + "}\n"


# ---------------------------------------------------------------- bakehouse and night-jobs: Python with Dynaconf

def dynaconf_settings(name: str, facts: Facts) -> str:
    lines = ["[default]", f"port = {v(name, 'port')}"]
    if is_api(name):
        lines.append(f"max-body-bytes = {v(name, 'payload_limit', 'bytes')}")
    if has(facts, name, "retries"):
        lines.append(f"max-retries = {v(name, 'retries')}")
    if called(name, facts):
        lines += ["", "[default.services]", *(f'{target} = "{address(name, target)}"' for target in called(name, facts))]
    for stage in environments(name):
        lines += ["", f"[{stage}]", f"{v(name, 'config_key')} = {v(name, f'timeout.{stage}')}  # seconds",
                  f'log-level = "{"info" if stage == "production" else "debug"}"']
    return "\n".join(lines) + "\n"


def pyproject(name: str) -> str:
    packages = '"dynaconf>=3.2", "fastapi>=0.115", "httpx>=0.28"' if is_api(name) else '"dynaconf>=3.2", "httpx>=0.28"'
    return f"""[project]
name = "{name}"
version = "{v(name, "version")}"
description = "{SERVICES[name]["about"]}"
requires-python = ">=3.12"
dependencies = [{packages}]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
"""


PYTHON_SETTINGS = 'settings = Dynaconf(settings_files=["settings.toml"], environments=True, env_switcher="STAGE")'


def python_api(name: str, facts: Facts) -> str:
    lines = [f'"""{SERVICES[name]["about"]}"""', "", "from dynaconf import Dynaconf", "from fastapi import FastAPI", "",
             PYTHON_SETTINGS, f'TIME_LIMIT = settings["{v(name, "config_key")}"]', 'MAX_BODY = settings["max-body-bytes"]']
    if has(facts, name, "retries"):
        lines.append('MAX_RETRIES = settings["max-retries"]')
    lines += ["", f'app = FastAPI(title="{name}")']
    for role, method, path in operations(name, facts):
        arguments = ", ".join(f"{field}: str" for field in fields(path))
        lines += ["", "", f'@app.{method.lower()}("{v(name, f"endpoint.{role}", "path")}", status_code={STATUS[role]})',
                  f"def {role}({arguments}) -> dict:", "    return {}"]
    return "\n".join(lines) + "\n"


def python_job(name: str, facts: Facts) -> str:
    pause = {"pretzel": "60", "ciabatta": "24 * 3600"}[name]
    retries = "" if not has(facts, name, "retries") else 'MAX_RETRIES = settings["max-retries"]\n'
    return f'''"""{SERVICES[name]["about"]}"""

import asyncio

from dynaconf import Dynaconf

{PYTHON_SETTINGS}
TIME_LIMIT = settings["{v(name, "config_key")}"]
{retries}

async def work() -> None:
    """One turn of the job. The steps are in the other modules."""


async def main() -> None:
    while True:
        async with asyncio.timeout(TIME_LIMIT):
            await work()
        await asyncio.sleep({pause})


if __name__ == "__main__":
    asyncio.run(main())
'''


def python_errors(name: str) -> str:
    text = f'"""Errors that {name} writes to the log."""\n\n\nclass Problem(Exception):\n    """An error with a code."""\n'
    for function, code, message, names in errors(name):
        text += f'\n\ndef {function}({", ".join(f"{field}: str" for field in names)}) -> Problem:\n    return Problem(f"{code}: {message}")\n'
    return text


# ---------------------------------------------------------------- dispatch: Rust with axum

def cargo(name: str) -> str:
    return f"""[package]
name = "{name}"
version = "{v(name, "version")}"
edition = "2021"
publish = false

[dependencies]
axum = "0.8"
bytesize = {{ version = "1.3", features = ["serde"] }}
humantime-serde = "1.1"
serde = {{ version = "1", features = ["derive"] }}
tokio = {{ version = "1", features = ["full"] }}
toml = "0.8"
"""


def rust_settings(name: str, environment: str, facts: Facts) -> str:
    lines = [f'listen = "0.0.0.0:{v(name, "port")}"', f'{v(name, "config_key")} = "{v(name, f"timeout.{environment}", "go")}"',
             f'body-limit = "{v(name, "payload_limit", "short")}"']
    if has(facts, name, "retries"):
        lines.append(f"max-retries = {v(name, 'retries')}")
    if called(name, facts):
        lines += ["", "[services]", *(f'{target} = "{address(name, target)}"' for target in called(name, facts))]
    return "\n".join(lines) + "\n"


def rust_main(name: str, facts: Facts) -> str:
    methods = sorted({method.lower() for _, method, _ in operations(name, facts)})
    retries = '    #[serde(rename = "max-retries")]\n    max_retries: u32,\n' if has(facts, name, "retries") else ""
    services = "    services: std::collections::HashMap<String, String>,\n" if called(name, facts) else ""
    routes = []
    for marker, _, entries in by_path(name, facts):
        handlers = ".".join(f"{method.lower()}({role})" for role, method in entries)
        routes.append(f'        .route("{marker}", {handlers})')
    status = {"create": "CREATED", "read": "OK", "cancel": "NO_CONTENT"}
    handlers = "\n".join(f"async fn {role}() -> StatusCode {{\n    StatusCode::{status[role]}\n}}\n"
                         for role, _, _ in operations(name, facts))
    return f"""//! {SERVICES[name]["about"]}

mod problem;

use axum::{{extract::DefaultBodyLimit, http::StatusCode, routing::{{{", ".join(methods)}}}, Router}};
use serde::Deserialize;
use std::time::Duration;

#[derive(Deserialize)]
struct Settings {{
    listen: String,
    #[serde(rename = "{v(name, "config_key")}", with = "humantime_serde")]
    time_limit: Duration,
    #[serde(rename = "body-limit")]
    body_limit: bytesize::ByteSize,
{retries}{services}}}

{handlers}
#[tokio::main]
async fn main() {{
    let stage = std::env::var("STAGE").expect("STAGE is set by the task");
    let text = std::fs::read_to_string(format!("/etc/{name}/{{stage}}.toml")).expect("settings");
    let settings: Settings = toml::from_str(&text).expect("settings");
    let app = Router::new()
{chr(10).join(routes)}
        .layer(DefaultBodyLimit::max(settings.body_limit.as_u64() as usize));
    let listener = tokio::net::TcpListener::bind(&settings.listen).await.expect("port");
    axum::serve(listener, app).await.expect("server");
}}
"""


def rust_problem(name: str) -> str:
    text = f"//! What {name} writes to the log when it cannot do its work.\n"
    for function, code, message, names in errors(name):
        text += (f"\npub fn {function}({', '.join(f'{field}: &str' for field in names)}) -> String {{\n"
                 f'    format!("{code}: {message}")\n}}\n')
    return text


def typespec(name: str, facts: Facts) -> str:
    noun = SERVICES[name]["noun"]
    title = noun.capitalize()
    does = {"create": "Add", "read": "Look up", "cancel": "Drop"}
    text = f"""import "@typespec/http";
import "@typespec/openapi";

using TypeSpec.Http;
using TypeSpec.OpenAPI;

/** {SERVICES[name]["about"]} */
@service(#{{ title: "{name}" }})
@info(#{{ version: "{v(name, "version")}" }})
@server("{host(name)}", "inside our network")
namespace {ORG.capitalize()}.{name.capitalize()};

/** {v(name, "error_code")}, the time limit was reached */
model OutOfTime {{
  @statusCode _: 504;
}}

model {title} {{
  id: string;
}}
"""
    for role, method, path in operations(name, facts):
        arguments = ", ".join([f"@path {field}: string" for field in fields(path)]
                              + ([f"@body {noun}: {title}"] if role == "create" else []))
        text += (f'\n/** {does[role]} {an(noun)} */\n@route("{v(name, f"endpoint.{role}", "path")}")\n@{method.lower()}\n'
                 f"op {role}({arguments}): {{ @statusCode _: {STATUS[role]} }} | OutOfTime;\n")
    return text


# ---------------------------------------------------------------- shopfront: PHP with Symfony

def symfony_settings(facts: Facts) -> str:
    name = "chapati"
    value: dict[str, object] = {"parameters": {
        "max-retries": v(name, "retries"), "services": {target: address(name, target) for target in called(name, facts)}}}
    for stage, short in (("production", "prod"), ("staging", "staging")):
        value[f"when@{short}"] = {"parameters": {v(name, "config_key"): v(name, f"timeout.{stage}")}}
    return as_yaml(value)


def nginx() -> str:
    name = "chapati"
    return f"""server {{
    listen {v(name, "port")};
    root /app/public;
    client_max_body_size {v(name, "payload_limit", "small_mebi")};

    location / {{
        try_files $uri /index.php$is_args$args;
    }}

    location ~ ^/index\\.php(/|$) {{
        fastcgi_pass 127.0.0.1:9000;
        include fastcgi_params;
        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
    }}
}}
"""


def composer() -> str:
    return as_json({"name": f"{ORG}/chapati", "description": SERVICES["chapati"]["about"], "version": v("chapati", "version"),
                    "type": "project", "require": {"php": ">=8.3", "symfony/framework-bundle": "^7.2",
                                                   "symfony/http-client": "^7.2", "symfony/twig-bundle": "^7.2"},
                    "autoload": {"psr-4": {"App\\": "src/"}}})


def php_controller(facts: Facts) -> str:
    name = "chapati"
    text = f"""<?php

namespace App\\Controller;

use Symfony\\Component\\DependencyInjection\\Attribute\\Autowire;
use Symfony\\Component\\HttpFoundation\\Response;
use Symfony\\Component\\Routing\\Attribute\\Route;

/** Standing orders of a shop. */
final class StandingOrderController
{{
    public function __construct(
        #[Autowire(param: '{v(name, "config_key")}')] private int $timeLimit,
        #[Autowire(param: 'max-retries')] private int $maxRetries,
        #[Autowire(param: 'services')] private array $services,
    ) {{
    }}
"""
    for role, method, path in operations(name, facts):
        arguments = ", ".join(f"string ${field}" for field in fields(path))
        text += (f"\n    #[Route('{v(name, f'endpoint.{role}', 'path')}', methods: ['{method}'])]\n"
                 f"    public function {role}({arguments}): Response\n    {{\n        return new Response(status: {STATUS[role]});\n    }}\n")
    return text + "}\n"


def php_problem() -> str:
    text = "<?php\n\nnamespace App;\n\n/** Errors with a code, as they appear in the log. */\nfinal class Problem extends \\RuntimeException\n{"
    for function, code, message, names in errors("chapati"):
        text += (f"\n    public static function {camel(function)}({', '.join(f'string ${field}' for field in names)}): self\n    {{\n"
                 f'        return new self("{code}: {re.sub(r"{(\w+)}", r"{$\1}", message)}");\n    }}\n')
    return text + "}\n"


# ---------------------------------------------------------------- OpenAPI, for three of the five repositories

def openapi(name: str, facts: Facts, for_json: bool) -> dict:
    """OpenAPI as nested data. Text that YAML would read as a number or a flag gets quotes there."""
    quote = (lambda text: text) if for_json else (lambda text: f'"{text}"')
    noun = SERVICES[name]["noun"]
    does = {"create": f"Create {an(noun)}", "read": f"Read {an(noun)}", "cancel": f"Cancel {an(noun)}"}
    paths: dict[str, object] = {}
    for marker, path, entries in by_path(name, facts):
        item: dict[str, object] = {}
        if fields(path):
            item["parameters"] = [{"in": "path", "name": field, "required": True if for_json else "true",
                                   "schema": {"type": "string"}} for field in fields(path)]
        for role, method in entries:
            item[method.lower()] = {"operationId": f"{role}_{noun.replace(' ', '_')}", "summary": does[role], "responses": {
                quote(str(STATUS[role])): {"description": "As asked"},
                quote("504"): {"description": f"{v(name, 'error_code')}, the time limit was reached"}}}
        paths[marker] = item
    return {"openapi": "3.1.0", "info": {"title": name, "summary": SERVICES[name]["about"], "version": v(name, "version")},
            "servers": [{"url": host(name), "description": "inside our network"}], "paths": paths}


# ---------------------------------------------------------------- sentences

def limit(name: str) -> str:
    if len(environments(name)) == 1:
        return f"In production {name} gives up after {v(name, 'timeout.production', 'long')}. It does not run anywhere else."
    return (f"In production {name} gives up after {v(name, 'timeout.production', 'long')}, in staging after "
            f"{v(name, 'timeout.staging', 'long')}.")


def leaning(name: str, facts: Facts) -> str:
    if not called(name, facts):
        return f"There is no other program that {name} has to wait for."
    names = v(name, "dependencies", "list")
    return {"orders-and-accounts": f"To do its work, {name} calls {names}.", "bakehouse": f"Before it can answer, {name} asks {names} for data.",
            "night-jobs": f"The job {name} calls {names}.", "dispatch": f"For its data, {name} relies on {names}.",
            "shopfront": f"Behind the pages, {name} calls {names}."}[REPO_OF[name]]


def keep_out(name: str) -> str:
    """The rule about a caller that has to stay away."""
    if not SERVICES[name]["forbidden_caller"]:
        return ""
    return f"The {SERVICES[name]['nickname']} ({name}) must never be called by {v(name, 'forbidden_caller')}."


def again(name: str, facts: Facts) -> str:
    if not has(facts, name, "retries"):
        return ""
    if facts[f"{name}.retries"].value == 0:
        return f"If a call fails, {name} makes {v(name, 'retries', 'retry_noun')}. {SERVICES[name]['no_retry']}"
    return f"If a call fails, {name} makes {v(name, 'retries', 'retry_noun')} before it reports an error."


# ---------------------------------------------------------------- READMEs beside the code

def accounts_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    use = {"create": f"a new {data['noun']}", "read": f"one {data['noun']}, as it stands", "cancel": f"calls off {an(data['noun'])}"}
    requests = "\n".join(f"* `{v(name, f'endpoint.{role}')}`: {use[role]}" for role, _, _ in operations(name, facts))
    quota = (f"Through the gateway, one client may send {name} {v(name, 'rate_limit', 'thousands')} requests per minute."
             if has(facts, name, "rate_limit") else f"The gateway does not lead to {name}, so nobody counts its requests.")
    return f"""# {name}

{data["about"]}

> The {squad(name)} looks after {name}.
> Release {v(name, "version")} is running.

## Requests

{requests}

They arrive on port {v(name, "port")}. A body may have {v(name, "payload_limit", "short")} at most. {quota}

## Time

{limit(name)} The setting is called `{v(name, "config_key")}` and is in `src/main/resources/application.properties`, once for each profile.

## Neighbours

{leaning(name, facts)}

{again(name, facts)}

## A word from the shop floor

{data["quirk"]}

## Working on it

`./gradlew quarkusDev` starts it on your machine. `cloudformation.yaml` describes how it runs at Amazon.
"""


def bakehouse_readme(facts: Facts) -> str:
    """One README for four programs: a short section for each, and the lists that differ least at the end."""
    parts = []
    for name in REPOS["bakehouse"]:
        data = SERVICES[name]
        requests = ", ".join(f"`{v(name, f'endpoint.{role}')}` to {'add' if role == 'create' else 'fetch'} {an(data['noun'])}"
                             for role, _, _ in operations(name, facts))
        parts.append(f"""## {name}

{data["about"]} Everybody in the building calls it the {data["nickname"]}.

- Squad: {v(name, "owner", "crew")}
- Release: {v(name, "version")}
- Port: {v(name, "port")}
- Requests: {requests}
- Largest body: {v(name, "payload_limit", "short")}
- Time limit in production: {v(name, "timeout.production", "short")}
- Time limit in staging: {v(name, "timeout.staging", "short")}
- Setting for the time limit: `{v(name, "config_key")}`

{leaning(name, facts)} {again(name, facts)}

{keep_out(name)}

{data["quirk"]}
""")
    return f"""# bakehouse

Four Python programs for the hours between the last order and the first van. Each has a folder of its own with a `settings.toml`; `[default]` holds for both environments, and the two sections below it add what differs.

{chr(10).join(parts)}
## Trying things out

`uv run fastapi dev src/<program>/app.py` starts one program. Use the flour from the test silo, please. Somebody once ordered eleven tonnes of poppy seed from a laptop.
"""


def job_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    return f"""# {name}

{data["about"]}

This is a job and not an API. It starts with the container, does its turn, pauses and starts over. The platform checks on port {v(name, "port")} whether {name} is alive.

**Who:** the {squad(name)} looks after {name}.

**What is running:** release {v(name, "version")} of {name}.

**What it needs:** {leaning(name, facts)} {again(name, facts)}

**How long a turn may last:** {limit(name)} You can change this with `{v(name, "config_key")}` in `settings.toml`.

**What to know:** {data["quirk"]}
"""


def dispatch_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    use = {"create": "write", "read": "read", "cancel": "drop"}
    requests = "\n".join(f"| {use[role]} {an(data['noun'])} | `{v(name, f'endpoint.{role}')}` |" for role, _, _ in operations(name, facts))
    return f"""# {name}, the {data["nickname"]}

{data["about"]} {data["quirk"]}

| I want to | Request |
|---|---|
{requests}

The program listens on port {v(name, "port")}. `api/main.tsp` has the details of the requests.

## Limits

{limit(name)} In `config/` this is the line `{v(name, "config_key")}`.

A handheld may send {name} up to {v(name, "rate_limit", "thousands")} requests per minute. The body of a request may be {v(name, "payload_limit", "short")} in size.

## Others

{leaning(name, facts)} {again(name, facts)}

{keep_out(name)}

## Whose is it?

{name} is owned by the {squad(name)}. The release in use is {v(name, "version")}.
"""


def shopfront_readme(facts: Facts) -> str:
    name = "chapati"
    data = SERVICES[name]
    requests = " · ".join(f"`{v(name, f'endpoint.{role}')}`" for role, _, _ in operations(name, facts))
    return f"""# shopfront

There is one program in here, chapati. {data["about"]}

{data["quirk"]}

**Release** {v(name, "version")} · **Port** {v(name, "port")} · **Squad** {v(name, "owner", "crew")}

## Standing orders

Orders that come back each week are the only thing chapati stores itself: {requests}

Shops send scanned lists now and then. Anything above {v(name, "payload_limit", "short")} is too large a body for chapati, and nginx turns it away.

## How a page is made

{leaning(name, facts)} {again(name, facts)}

{limit(name)} A page is then sent without the missing part. `{v(name, "config_key")}` in `config/services.yaml` holds the time limit.

## Putting it online

The pages run at an outside host and not at Amazon. `cf push -f manifest.production.yml` puts them online, `manifest.staging.yml` does the same for the trial site.
"""


def groundworks_readme(facts: Facts) -> str:
    allowance = "\n".join(f"- {name}: {v(name, 'rate_limit', 'req_min')}" for name in SERVICES if has(facts, name, "rate_limit"))
    return f"""# groundworks

The gateway that stands between our programs and the rest of the world, and a few things that no squad wanted.

## The gateway

It is KrakenD, and `gateway/krakend.json` is all of it. A client says who it is in the header `X-Client-Id`: a shop, a handheld or a printer. The gateway counts the requests of each client on its own.

### Rate limit for one client

{allowance}

Whoever sends more gets a 429 and should wait for the next minute. panettone is missing here on purpose, it is only used from the inside.

## Changing it

`krakend check -c gateway/krakend.json` before you commit. After the merge the gateway restarts one half at a time.
"""


# ---------------------------------------------------------------- notebook: the night pages, by symptom

def slow_page(facts: Facts) -> str:
    parts = []
    for name in SERVICES:
        parts.append(f"""## {v(name, "error_code")}: {name} ran out of time

{limit(name)}

{SERVICES[name]["remedy"]}
""")
    return f"""# Something is too slow

A code that ends in 504 means that a program gave up. The word in front of the number says what it was working on. The program itself is often innocent: before you do anything here, look whether the programs it calls have written a 504 of their own a moment earlier. The deepest one is where the trouble started.

Never raise a time limit at night. It makes the next program in the row wait longer, and in the morning nobody remembers.

{chr(10).join(parts)}"""


def restart_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'replicas.production')} | {v(name, 'memory_limit')} |"
                     for name in sorted(SERVICES, key=lambda n: SERVICES[n]["port"]))
    return f"""# Something keeps restarting

Nearly always it is memory. A copy that reaches its limit is stopped and a new one is started, and that is all you see from outside.

1. Look up below how many copies there should be and how much memory each may have.
2. If one copy restarts, let it. If all of them do, somebody has sent a request that none can digest. Find it in the log just before the first restart.
3. Do not raise the limit at night. Add a copy instead, and write it down.

| Program | Copies in production | Memory limit (MiB) |
|---|---|---|
{rows}

Staging has a single copy of everything that runs there, so a restart is an outage. Nobody minds.
"""


def refused_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | `{SERVICES[name]['second_error'][0]}` | {re.sub(r'{\w+}', '…', SERVICES[name]['second_error'][1])} |"
                     for name in SERVICES)
    bodies = "\n".join(f"| {name} | {v(name, 'payload_limit', 'megabytes')} |" for name in SERVICES if is_api(name))
    return f"""# Something is turned away

A refusal is a program doing its duty. You need not mend it, but you may have to explain it to somebody on the telephone.

## By the program itself

| Program | Code | What it wants to say |
|---|---|---|
{rows}

## Because it is too large

The answer is a 413, and the log of the program stays empty.

| Program | Largest body |
|---|---|
{bodies}

## Because there is too much of it

The answer is a 429 from the gateway. The list of allowances is in the README of `groundworks`. A handheld that is stuck in a loop is the usual cause, and switching it off is the usual cure.
"""


def ring_page(facts: Facts) -> str:
    parts = []
    for handle, remit in TEAMS.items():
        own = [name for name in SERVICES if facts[f"{name}.owner"].value == handle]
        listed = "\n".join(f"- {name} is looked after by the {squad(name)}" for name in own)
        parts.append(f"## {handle.split('-')[1].capitalize()}\n\nTheir field: {remit}. In files and in the pager they are `{handle}`.\n\n{listed}\n")
    return f"""# Whom to ring

Ring the squad and not the person who wrote the code. Every squad has a telephone that is answered day and night, and the numbers hang beside the coffee machine.

{chr(10).join(parts)}"""


def standby_page(facts: Facts) -> str:
    return f"""# Standby

You have the standby telephone from Thursday to Thursday.

- Call back within {v("platform", "call_back", "long")}. The bakers cannot wait, dough does not stop rising.
- Then decide which of the three pages fits: [too slow](too-slow.md), [keeps restarting](keeps-restarting.md) or [turned away](turned-away.md).
- Tell the shift leader in the bakehouse what you see, even if you do not understand it yet. They have worked without computers before and are good at it.
- Write two lines into the night diary before you go back to bed.

You may wake [any squad](whom-to-ring.md). Nobody has ever been blamed for ringing too early.
"""


# ---------------------------------------------------------------- notebook: looking things up

def address_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | `{name}.{ORG}.internal:{v(name, 'port')}` | {REPO_OF[name]} |" for name in sorted(SERVICES))
    return f"""# Addresses

Names resolve in both environments, each to its own copies.

| Program | Address | Source code in |
|---|---|---|
{rows}

From outside there is only the gateway at `api.{ORG}.example` and the pages at `shops.{ORG}.example`.
"""


def release_table(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {SERVICES[name]['nickname']} | {v(name, 'version')} |" for name in SERVICES)
    return f"""# What is running

The names are breads that we do not bake. This way nobody mixes up the program and the product.

| Program | Said aloud | Release |
|---|---|---|
{rows}
"""


def settings_page(facts: Facts) -> str:
    rows = "\n".join(f"| `{v(name, 'config_key')}` | {name} | "
                     f"{v(name, 'timeout.production', 'short')} | "
                     f"{v(name, 'timeout.staging', 'short') if len(environments(name)) == 2 else 'not there'} |" for name in SERVICES)
    return f"""# Time limits and their settings

Each program has one time limit for one piece of work. It is a setting in the repository of the program, and it takes effect with the next deployment.

| Setting for the time limit | Program | Production | Staging |
|---|---|---|---|
{rows}

Staging gets more time, because all its databases share one small machine.
"""


# ---------------------------------------------------------------- notebook: how it fits together

def van_page(facts: Facts) -> str:
    story = {
        "bannock": "**Orders.** The shops order until the book closes.",
        "stollen": "**Ingredients.** Flour comes in by the lorry load.",
        "focaccia": "**The plan.** Orders become doughs, and doughs get an oven and an hour.",
        "pretzel": "**The ovens.** While the bread is in, somebody has to watch.",
        "challah": "**The labels.** Bread goes into bags, and each bag needs its label.",
        "injera": "**The vans.** The rounds are planned while the bread cools.",
        "panettone": "**The money.** On Sunday the shops want to know what they owe.",
        "ciabatta": "**The next fortnight.** The buyers want to know how much flour to order.",
        "chapati": "**The shops again.** They look at their pages from early morning.",
    }
    steps = "\n".join(f"{index}. {text} {leaning(name, facts)}" for index, (name, text) in enumerate(story.items(), 1))
    quiet = " and ".join(name for name in SERVICES if not called(name, facts))
    return f"""# From flour to van

What happens in one night, and which program calls which others along the way.

{steps}

Two programs are not in the list, {quiet}. They answer everybody and have no questions themselves.

`calls.dot` beside this page is the same as a drawing: `dot -Tsvg calls.dot`.
"""


def calls_dot(facts: Facts) -> str:
    arrows = "\n".join(f'  "{name}" -> "{v(name, "dependencies", "member", target)}";' for name in SERVICES for target in called(name, facts))
    return f"""digraph calls {{
  rankdir = LR;
  node [shape = box, fontname = "Helvetica"];

{arrows}
}}
"""


def apart_page(facts: Facts) -> str:
    reasons = {
        "lavash": "The recipes are what we have and others do not. No page that can be reached from the internet gets near them.",
        "focaccia": "Vans wait for bread. Once bread has to wait for vans, it is stale.",
        "stollen": "A forecast that knows the shelves begins to forecast the shelves. We tried it, and ran out of rye.",
        "farinata": "An order must not fail because a crate is missing. The two have nothing to do with each other.",
    }
    parts = "\n".join(f"### {SERVICES[name]['nickname'].capitalize()}\n\n{keep_out(name)}\n\n{reason}\n" for name, reason in reasons.items())
    return f"""# Who keeps away from whom

There are four calls that we do not make although they would work. If you believe that you need one of them, come and talk about it first.

{parts}"""


# ---------------------------------------------------------------- notebook: doing things

def release_howto(facts: Facts) -> str:
    return f"""# Bringing out a release

Mornings only. By noon the first orders for the next night are in, and we want to see them arrive.

1. Give the release its number in the build file, and the same number in `cloudformation.yaml` or the two manifests.
2. Deploy to staging and bake a night there. ciabatta has no staging, so compare its forecast with the old one by hand.
3. Deploy to the bakery in Nantwich alone. The trial run there takes {v("platform", "trial_run", "long")}, which covers two nights.
4. If the bakers in Nantwich are content, deploy to all others.
5. Correct the notebook and the README. Do it on the same day, or it will not be done.
"""


def day_page(facts: Facts) -> str:
    return f"""# The day of an order

Shops may order at any time of the day. The order cut-off is {v("platform", "order_cut_off", "long")} before the first bake. Whatever comes later is for the next night.

The bakehouse can hold the book open for a while, for instance when the telephones were down. The shift leader does this with a key switch, and there is no command for it.

After the book is closed, the plan is made, and after the plan come the rounds. Do not start one before the other is finished.
"""


def records_page(facts: Facts) -> str:
    return f"""# Batch records

If a customer finds something in a loaf, we have to say within the hour which flour was in it, which oven it came from and where its sisters went.

Batch records are kept for {v("platform", "batch_record_retention", "long")}. That is longer than the law asks for, because the insurers wanted it.

- A record is written when the dough is mixed and closed when the crate leaves.
- Records are never changed. A wrong one gets a second one beside it that says so.
- The food safety officer rehearses a recall twice a year, without warning.
"""


# ---------------------------------------------------------------- notebook: settled questions and bad nights

def settled(title: str, date: str, asked: str, answer: str, cost: str) -> str:
    return f"""# {title}

*Settled on {date}. Still stands.*

## What was asked

{asked}

## The answer

{answer}

## What it costs us

{cost}
"""


def settled_recipes(facts: Facts) -> str:
    return settled("The recipes stay in the house", "4 February 2025",
                   "Shopkeepers wanted to look up what is in a loaf, and the quickest way was to open the recipe for them.",
                   f"{keep_out('lavash')} What a shop has to know is printed on the bag.",
                   "Allergen questions arrive by telephone. There are about as many as before.")


def settled_vans(facts: Facts) -> str:
    return settled("The vans do not steer the ovens", "19 August 2025",
                   "The people who plan the rounds asked for bread in the order in which the vans are loaded.",
                   f"{keep_out('focaccia')} The plan is made first, and the rounds take it as it is.",
                   "Some vans leave later than they might, and the drivers have their coffee in the yard.")


def settled_host(facts: Facts) -> str:
    return settled("The shop pages live with an outside host", "12 May 2026",
                   "On a bank holiday weekend everything at Amazon stood still, and the shops could not even read our notice about it.",
                   f"The pages move to a Cloud Foundry host in another town. In production there are {v('chapati', 'replicas.production')} copies "
                   "of chapati. If the bakery is cut off, the pages still say so.",
                   "Two invoices, two sets of passwords, and a different command to deploy.")


def bad_night(facts: Facts) -> str:
    return f"""# The night the recipe book would not open

Night of 17 to 18 September 2026. Bread was late in nine shops and missing in none.

## What we saw

Shortly after eleven the bakers at all sites reported empty screens. The log was full of `{v("lavash", "error_code")}`. The person on standby restarted the bake planner, because it complained loudest. That did not help.

## What it was

Someone in product development was exporting the whole recipe book for a tasting. The export read each recipe with all earlier versions. In production lavash gives up after {v("lavash", "timeout.production", "long")}, and with the export running hardly a request was that quick. All {v("lavash", "replicas.production")} copies of lavash in production were busy with it.

## What saved the night

The head baker in Nantwich has the twelve main recipes in a drawer. They were read out over the telephone.

## What we changed

- An export now reads at night only when somebody has allowed it.
- The page for standby says to look for the deepest 504 and not for the loudest.
- Every bakery has a drawer.
"""


def welcome(facts: Facts) -> str:
    return f"""# The notebook

{COMPANY} bakes at night, and so its software has to work at night. Here is what the squads have written down for each other. If you find something wrong, correct it. You need not ask.

**It is night and something is broken.** Begin with [standby](night/standby.md).

**You want to look something up.** There are [addresses](lookup/addresses.md), [time limits](lookup/time-limits.md) and [what is running](lookup/running.md).

**You are new.** Read [from flour to van](fits/flour-to-van.md) and [who keeps away from whom](fits/keep-apart.md). Then spend a night in the bakehouse. Wear flat shoes.

**You want to change something.** Read [bringing out a release](doing/release.md).

**You wonder why.** Some questions are [settled](settled/recipes-stay-in-the-house.md), and we remember our [bad nights](bad-nights/2026-09-17-the-recipe-book.md).
"""


SUMMARY = """# Summary

[The notebook](welcome.md)

# At night

- [Standby](night/standby.md)
- [Something is too slow](night/too-slow.md)
- [Something keeps restarting](night/keeps-restarting.md)
- [Something is turned away](night/turned-away.md)
- [Whom to ring](night/whom-to-ring.md)

# Looking things up

- [Addresses](lookup/addresses.md)
- [Time limits and their settings](lookup/time-limits.md)
- [What is running](lookup/running.md)

# How it fits together

- [From flour to van](fits/flour-to-van.md)
- [Who keeps away from whom](fits/keep-apart.md)

# Doing things

- [Bringing out a release](doing/release.md)
- [The day of an order](doing/day-of-an-order.md)
- [Batch records](doing/batch-records.md)

# Settled questions

- [The recipes stay in the house](settled/recipes-stay-in-the-house.md)
- [The vans do not steer the ovens](settled/vans-do-not-steer-the-ovens.md)
- [The shop pages live with an outside host](settled/pages-with-an-outside-host.md)

# Bad nights

- [The recipe book would not open](bad-nights/2026-09-17-the-recipe-book.md)
"""

BOOK = f"""[book]
title = "The notebook"
authors = ["{COMPANY}, software"]
language = "en"
src = "src"

[output.html]
git-repository-url = "https://git.{ORG}.example/notebook"
"""


def register(facts: Facts) -> str:
    rows = [f"{name},{SERVICES[name]['nickname']},{'api' if is_api(name) else 'job'},{v(name, 'owner')},{REPO_OF[name]}"
            for name in sorted(SERVICES)]
    return "\n".join(["program,said_aloud,kind,squad,repository", *rows]) + "\n"


# ---------------------------------------------------------------- putting it together

def templates(facts: Facts) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files: dict[str, str] = {}
    for repo, names in REPOS.items():
        if repo != "shopfront":
            for name in names:
                files[f"{repo}/{name}/cloudformation.yaml"] = cloudformation(name, facts)

    for name in REPOS["orders-and-accounts"]:
        base = f"orders-and-accounts/{name}"
        code = f"{base}/src/main/java/example/{ORG}/{name}"
        files[f"{base}/README.md"] = accounts_readme(name, facts)
        files[f"{base}/Dockerfile"] = dockerfile(name)
        files[f"{base}/build.gradle.kts"] = gradle(name)
        files[f"{base}/src/main/resources/application.properties"] = quarkus_settings(name, facts)
        files[f"{base}/src/main/resources/META-INF/openapi.yaml"] = as_yaml(openapi(name, facts, for_json=False))
        files[f"{code}/{name.capitalize()}Resource.java"] = java_resource(name, facts)
        files[f"{code}/Problems.java"] = java_problems(name)

    files["bakehouse/README.md"] = bakehouse_readme(facts)
    for repo in ("bakehouse", "night-jobs"):
        for name in REPOS[repo]:
            base = f"{repo}/{name}"
            files[f"{base}/pyproject.toml"] = pyproject(name)
            files[f"{base}/settings.toml"] = dynaconf_settings(name, facts)
            files[f"{base}/src/{name}/problems.py"] = python_errors(name)
            if is_api(name):
                files[f"{base}/openapi.json"] = as_json(openapi(name, facts, for_json=True))
                files[f"{base}/src/{name}/app.py"] = python_api(name, facts)
            else:
                files[f"{base}/README.md"] = job_readme(name, facts)
                files[f"{base}/src/{name}/job.py"] = python_job(name, facts)

    for name in REPOS["dispatch"]:
        base = f"dispatch/{name}"
        files[f"{base}/README.md"] = dispatch_readme(name, facts)
        files[f"{base}/Dockerfile"] = dockerfile(name)
        files[f"{base}/Cargo.toml"] = cargo(name)
        files[f"{base}/api/main.tsp"] = typespec(name, facts)
        files[f"{base}/src/main.rs"] = rust_main(name, facts)
        files[f"{base}/src/problem.rs"] = rust_problem(name)
        for environment in environments(name):
            files[f"{base}/config/{environment}.toml"] = rust_settings(name, environment, facts)

    files["shopfront/README.md"] = shopfront_readme(facts)
    files["shopfront/composer.json"] = composer()
    files["shopfront/openapi.yaml"] = as_yaml(openapi("chapati", facts, for_json=False))
    files["shopfront/config/services.yaml"] = symfony_settings(facts)
    files["shopfront/docker/nginx.conf"] = nginx()
    files["shopfront/src/Controller/StandingOrderController.php"] = php_controller(facts)
    files["shopfront/src/Problem.php"] = php_problem()
    for environment in ENVIRONMENTS:
        files[f"shopfront/manifest.{environment}.yml"] = foundry_manifest(environment)

    files["groundworks/README.md"] = groundworks_readme(facts)
    files["groundworks/gateway/krakend.json"] = krakend(facts)
    files["groundworks/gateway/Dockerfile"] = "FROM devopsfaith/krakend:2.7\nCOPY krakend.json /etc/krakend/krakend.json\n"

    files["notebook/book.toml"] = BOOK
    files["notebook/register/programs.csv"] = register(facts)
    files["notebook/src/SUMMARY.md"] = SUMMARY
    files["notebook/src/fits/calls.dot"] = calls_dot(facts)
    for path, page in {
        "welcome.md": welcome, "night/standby.md": standby_page, "night/too-slow.md": slow_page,
        "night/keeps-restarting.md": restart_page, "night/turned-away.md": refused_page, "night/whom-to-ring.md": ring_page,
        "lookup/addresses.md": address_page, "lookup/time-limits.md": settings_page, "lookup/running.md": release_table,
        "fits/flour-to-van.md": van_page, "fits/keep-apart.md": apart_page,
        "doing/release.md": release_howto, "doing/day-of-an-order.md": day_page, "doing/batch-records.md": records_page,
        "settled/recipes-stay-in-the-house.md": settled_recipes, "settled/vans-do-not-steer-the-ovens.md": settled_vans,
        "settled/pages-with-an-outside-host.md": settled_host, "bad-nights/2026-09-17-the-recipe-book.md": bad_night,
    }.items():
        files[f"notebook/src/{path}"] = page(facts)
    # Sentences that do not apply to a service leave spaces at the end of a line or an empty paragraph.
    return {path: re.sub(r"\n{3,}", "\n\n", re.sub(r"[ ]+\n", "\n", text)) if path.endswith(".md") else text
            for path, text in files.items()}
