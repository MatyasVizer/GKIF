"""Layout and documents of the sixth estate. See ``estate_data_f.py``.

Written as the software group of an auction house might work: most programs run as Azure Container Apps and
have one Bicep parameter file for each environment, the public site runs on Fly.io; each program reads its
settings from the file that its framework expects (.NET, Spring Boot, Play, TypeScript); Azure API Management
counts the requests of clients; every repository says in one file which team has which component; and the
shared documents are an MkDocs site with one on-call page for each stage of a sale. ``templates`` has the
same contract as the one in ``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_f import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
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


def upstreams(name: str, facts: Facts) -> list[str]:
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
    return f"http://{name}.apps.{ORG}.example:{v(name, 'port')}"


def address(name: str, target: str) -> str:
    return f"http://{v(name, 'dependencies', 'member', target)}.apps.{ORG}.example:{v(target, 'port')}"


def team(name: str) -> str:
    return v(name, "owner", "title")


def as_json(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def as_yaml(value: object, comment: str = "") -> str:
    return (f"# {comment}\n" if comment else "") + "\n".join(to_yaml(value)) + "\n"


# ---------------------------------------------------------------- deployment

def bicep_parameters(name: str, environment: str, facts: Facts) -> str:
    replicas = v(name, "replicas.production") if environment == "production" else "1"
    variable = {"bidding": "DOTNET_ENVIRONMENT", "settlement": "DOTNET_ENVIRONMENT",
                "catalogue": "SPRING_PROFILES_ACTIVE", "consignment": "CONFIG_RESOURCE"}[REPO_OF[name]]
    value = {"DOTNET_ENVIRONMENT": environment.capitalize(), "SPRING_PROFILES_ACTIVE": environment,
             "CONFIG_RESOURCE": f"{environment}.conf"}[variable]
    cpu = f"{facts[f'{name}.memory_limit'].value / 2048:g}"
    return f"""using 'br:{REGISTRY}/bicep/container-app:v4'

param name = '{name}'
param containerEnvironment = '{ORG}-{environment}'
param image = '{REGISTRY}/{name}:{v(name, "version")}'
param targetPort = {v(name, "port")}
param replicas = {replicas}
param cpu = '{cpu}'
param memory = '{v(name, "memory_limit", "gi")}'
param variables = {{
  {variable}: '{value}'
}}
"""


BICEP_MODULE = """@description('Name of the program, also its host name inside the network')
param name string

@description('Name of the Container Apps environment')
param containerEnvironment string

param image string
param targetPort int
param replicas int
param cpu string
param memory string
param variables object = {}
param location string = resourceGroup().location

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' existing = {
  name: containerEnvironment
}

resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: name
  location: location
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      ingress: {
        external: false
        transport: 'tcp'
        targetPort: targetPort
        exposedPort: targetPort
      }
    }
    template: {
      containers: [
        {
          name: name
          image: image
          env: [for item in items(variables): {
            name: item.key
            value: item.value
          }]
          resources: {
            cpu: json(cpu)
            memory: memory
          }
        }
      ]
      scale: {
        minReplicas: replicas
        maxReplicas: replicas
      }
    }
  }
}
"""


def fly_toml(environment: str) -> str:
    name = "frontroom"
    count = v(name, "replicas.production") if environment == "production" else "1"
    suffix = "" if environment == "production" else "-staging"
    return f"""app = "{ORG}-{name}{suffix}"
primary_region = "lhr"

[build]
image = "{REGISTRY}/{name}:{v(name, "version")}"

[env]
SITE_ENVIRONMENT = "{environment}"

[http_service]
internal_port = {v(name, "port")}
force_https = true
auto_stop_machines = "off"
min_machines_running = {count}

[[vm]]
cpu_kind = "shared"
cpus = 2
memory = "{v(name, "memory_limit", "small_megabytes")}"
"""


def apim_policy(name: str) -> str:
    return f"""<policies>
  <inbound>
    <base />
    <set-backend-service base-url="{host(name)}" />
    <rate-limit-by-key calls="{v(name, "rate_limit")}" renewal-period="60" counter-key="@(context.Subscription?.Id ?? context.Request.IpAddress)" />
  </inbound>
  <backend>
    <base />
  </backend>
  <outbound>
    <base />
    <set-header name="Server" exists-action="delete" />
  </outbound>
  <on-error>
    <base />
  </on-error>
</policies>
"""


def ownership(repo: str) -> str:
    components = []
    for name in REPOS[repo]:
        components.append({"name": name, "owner": v(name, "owner"), "kind": "api" if is_api(name) else "worker",
                           "chat": f'"#{v(name, "owner")}-help"', "purpose": SERVICES[name]["about"]})
    return as_yaml({"repository": repo, "components": components}, "Read by the pager and by the monthly cost report")


# ---------------------------------------------------------------- settings read by the programs

def appsettings(name: str, environment: str, facts: Facts) -> str:
    own: dict[str, object] = {v(name, "config_key"): number(name, f"timeout.{environment}")}
    if has(facts, name, "retries"):
        own["MaxRetries"] = number(name, "retries")
    kestrel: dict[str, object] = {"Endpoints": {"Http": {"Url": f"http://0.0.0.0:{v(name, 'port')}"}}}
    if is_api(name):
        kestrel["Limits"] = {"MaxRequestBodySize": number(name, "payload_limit", "bytes")}
    value: dict[str, object] = {
        "Logging": {"LogLevel": {"Default": "Information" if environment == "production" else "Debug"}},
        "Kestrel": kestrel, name.capitalize(): own}
    if upstreams(name, facts):
        value["Upstreams"] = {target.capitalize(): address(name, target) for target in upstreams(name, facts)}
    return as_json(value)


def spring_settings(name: str, facts: Facts) -> str:
    """One file with a section for all environments and one more for each of them."""
    spring: dict[str, object] = {"application": {"name": name}}
    if is_api(name):
        size = v(name, "payload_limit", "megabytes")
        spring["servlet"] = {"multipart": {"max-file-size": size, "max-request-size": size}}
    common: dict[str, object] = {"spring": spring, "server": {"port": v(name, "port")}}
    if has(facts, name, "retries"):
        common[name] = {"maxRetries": v(name, "retries")}
    if upstreams(name, facts):
        common["upstreams"] = {target: address(name, target) for target in upstreams(name, facts)}
    parts = [as_yaml(common)]
    for environment in environments(name):
        parts.append(as_yaml({
            "spring": {"config": {"activate": {"on-profile": environment}}},
            name: {v(name, "config_key"): v(name, f"timeout.{environment}")},
            "logging": {"level": {"root": "info" if environment == "production" else "debug"}}}))
    return "---\n".join(parts)


def hocon_settings(name: str, environment: str, facts: Facts) -> str:
    own = [f"  {v(name, 'config_key')} = {v(name, f'timeout.{environment}')}"]
    if has(facts, name, "retries"):
        own.append(f"  maxRetries = {v(name, 'retries')}")
    calls = "\n".join(f'  {target} = "{address(name, target)}"' for target in upstreams(name, facts))
    return f"""include "application"

play.server.http.port = {v(name, "port")}
play.http.parser.maxDiskBuffer = {v(name, "payload_limit", "compose_size")}

{name} {{
{chr(10).join(own)}
}}

upstreams {{
{calls}
}}
"""


def typescript_settings(environment: str, facts: Facts) -> str:
    name = "frontroom"
    calls = "\n".join(f"    {target}: '{address(name, target)}'," for target in upstreams(name, facts))
    return f"""export default {{
  port: {v(name, "port")},
  {v(name, "config_key")}: {v(name, f"timeout.{environment}")},
  maxRetries: {v(name, "retries")},
  upstreams: {{
{calls}
  }},
}} as const;
"""


# ---------------------------------------------------------------- API descriptions

SUMMARY = {"create": "Add {}", "read": "Return {}", "cancel": "Withdraw {}"}


def openapi(name: str, facts: Facts, for_json: bool) -> dict:
    """OpenAPI as nested data. Text that YAML would read as a number or a flag gets quotes there."""
    quote = (lambda text: text) if for_json else (lambda text: f'"{text}"')
    noun = SERVICES[name]["noun"]
    paths: dict[str, object] = {}
    for marker, path, entries in by_path(name, facts):
        item: dict[str, object] = {}
        for role, method in entries:
            operation: dict[str, object] = {"tags": [noun], "summary": SUMMARY[role].format(an(noun))}
            if fields(path):
                operation["parameters"] = [{"name": field, "in": "path", "required": True if for_json else "true",
                                            "schema": {"type": "string"}} for field in fields(path)]
            operation["responses"] = {quote(str(STATUS[role])): {"description": "Done"},
                                      quote("503"): {"description": f"{v(name, 'error_code')}, the time budget was used up"}}
            item[method.lower()] = operation
        paths[marker] = item
    return {"openapi": "3.0.1", "info": {"title": name, "description": SERVICES[name]["about"], "version": v(name, "version")},
            "servers": [{"url": host(name)}], "paths": paths}


def raml(name: str, facts: Facts) -> str:
    noun = SERVICES[name]["noun"]
    text = f"""#%RAML 1.0
title: {name}
description: {SERVICES[name]["about"]}
version: {v(name, "version")}
baseUri: {host(name)}
mediaType: application/json
"""
    for marker, path, entries in by_path(name, facts):
        text += f"\n{marker}:\n"
        if fields(path):
            text += "  uriParameters:\n" + "".join(f"    {field}: string\n" for field in fields(path))
        for role, method in entries:
            text += (f"  {method.lower()}:\n    description: {SUMMARY[role].format(an(noun))}\n    responses:\n"
                     f"      {STATUS[role]}:\n        description: Done\n"
                     f"      503:\n        description: {v(name, 'error_code')}, the time budget was used up\n")
    return text


# ---------------------------------------------------------------- code

def refusals(name: str) -> list[tuple[str, str, str, list[str]]]:
    """Function name, error code, message and its fields, for both errors of a service."""
    data = SERVICES[name]
    code, message = data["second_error"]
    return [("tooLate", v(name, "error_code"), data["timeout_error"], fields(data["timeout_error"])),
            ("refused", code, message, fields(message))]


def csproj(name: str) -> str:
    return f"""<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <Version>{v(name, "version")}</Version>
  </PropertyGroup>

</Project>
"""


def program_cs(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    unit = "Milliseconds" if data.get("timeout_unit") == "ms" else "Seconds"
    lines = [f"// {data['about']}", "", "var builder = WebApplication.CreateBuilder(args);",
             f'var settings = builder.Configuration.GetSection("{name.capitalize()}");',
             f'var timeBudget = TimeSpan.From{unit}(settings.GetValue<int>("{v(name, "config_key")}"));']
    if has(facts, name, "retries"):
        lines.append('var maxRetries = settings.GetValue<int>("MaxRetries");')
    if not is_api(name):
        lines.append("builder.Services.AddHostedService(services => new AlertRun(timeBudget, maxRetries));")
    lines += ["", "var app = builder.Build();"]
    results = {"create": "Results.StatusCode(201)", "read": "Results.Ok()", "cancel": "Results.NoContent()"}
    for role, method, path in operations(name, facts):
        arguments = ", ".join(f"string {field}" for field in fields(path))
        lines.append(f'app.Map{method.capitalize()}("{v(name, f"endpoint.{role}", "path")}", ({arguments}) => {results[role]});')
    lines += ['app.MapGet("/healthz", () => "ok");', "app.Run();", "",
              "public sealed class Refusal(string message) : Exception(message)", "{"]
    for function, code, message, names in refusals(name):
        arguments = ", ".join(f"string {field}" for field in names)
        lines.append(f'    public static Refusal {function[0].upper() + function[1:]}({arguments}) => new($"{code}: {message}");')
    lines.append("}")
    if not is_api(name):
        lines += ["", "public sealed class AlertRun(TimeSpan timeBudget, int maxRetries) : BackgroundService", "{",
                  "    protected override async Task ExecuteAsync(CancellationToken stopping)", "    {",
                  "        while (!stopping.IsCancellationRequested)", "        {",
                  "            using var run = CancellationTokenSource.CreateLinkedTokenSource(stopping);",
                  "            run.CancelAfter(timeBudget);",
                  "            await Wishes.CompareAsync(maxRetries, run.Token);", "        }", "    }", "}", "",
                  "public static class Wishes", "{",
                  "    public static Task CompareAsync(int maxRetries, CancellationToken token) => Task.Delay(Timeout.Infinite, token);",
                  "}"]
    return "\n".join(lines) + "\n"


def pom_xml(name: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.4.1</version>
  </parent>
  <groupId>example.{ORG}</groupId>
  <artifactId>{name}</artifactId>
  <version>{v(name, "version")}</version>
  <properties>
    <java.version>21</java.version>
  </properties>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
  </dependencies>
</project>
"""


def spring_application(name: str, facts: Facts) -> str:
    title = name.capitalize()
    text = f"""package example.{ORG}.{name};

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;

/** {SERVICES[name]["about"]} */
@SpringBootApplication
@RestController
public class {title}Application {{

    @Value("${{{name}.{v(name, "config_key")}}}")
    private int timeBudget;
"""
    if has(facts, name, "retries"):
        text += f'\n    @Value("${{{name}.maxRetries}}")\n    private int maxRetries;\n'
    text += f"""
    public static void main(String[] args) {{
        SpringApplication.run({title}Application.class, args);
    }}
"""
    for role, method, path in operations(name, facts):
        arguments = ", ".join(f"@PathVariable String {field}" for field in fields(path))
        text += (f'\n    @{method.capitalize()}Mapping("{v(name, f"endpoint.{role}", "path")}")\n'
                 f"    public void {role}({arguments}) {{\n    }}\n")
    for function, code, message, names in refusals(name):
        joined = re.sub(r"\{(\w+)\}", r'" + \1 + "', message)
        expression = f'"{code}: {joined}"'.replace(' + ""', "")
        text += (f"\n    static IllegalStateException {function}({', '.join(f'String {field}' for field in names)}) {{\n"
                 f"        return new IllegalStateException({expression});\n    }}\n")
    return text + "}\n"


def build_sbt(name: str) -> str:
    return f"""name := "{name}"
version := "{v(name, "version")}"
scalaVersion := "3.3.4"

lazy val root = (project in file("."))
  .enablePlugins(PlayScala)
  .disablePlugins(PlayLayoutPlugin)

libraryDependencies ++= Seq(guice, ws)
"""


def play_routes(name: str, facts: Facts) -> str:
    lines = [f"# {name}"]
    for role, method, path in operations(name, facts):
        arguments = ", ".join(fields(path))
        lines.append(f"{method:<6} {v(name, f'endpoint.{role}', 'colon_path')}    controllers.{name.capitalize()}.{role}({arguments})")
    return "\n".join([*lines, f"GET    /health    controllers.{name.capitalize()}.health"]) + "\n"


def play_controller(name: str, facts: Facts) -> str:
    text = f"""package controllers

import javax.inject.Inject
import play.api.Configuration
import play.api.mvc.*
import scala.concurrent.duration.*

/** {SERVICES[name]["about"]} */
class {name.capitalize()} @Inject() (cc: ControllerComponents, config: Configuration) extends AbstractController(cc):

  private val timeBudget = config.get[Int]("{name}.{v(name, "config_key")}").seconds
"""
    if has(facts, name, "retries"):
        text += f'  private val maxRetries = config.get[Int]("{name}.maxRetries")\n'
    status = {"create": "Created", "read": "Ok", "cancel": "NoContent"}
    for role, _, path in operations(name, facts):
        arguments = ", ".join(f"{field}: String" for field in fields(path))
        text += f"\n  def {role}({arguments}) = Action({status[role]})\n"
    text += '\n  def health = Action(Ok("ok"))\n'
    for function, code, message, names in refusals(name):
        shown = re.sub(r"\{(\w+)\}", r"${\1}", message)
        text += (f"\n  private def {function}({', '.join(f'{field}: String' for field in names)}) =\n"
                 f'    IllegalStateException(s"{code}: {shown}")\n')
    return text


def package_json() -> str:
    return as_json({"name": "frontroom", "version": v("frontroom", "version"), "private": True, "type": "module",
                    "scripts": {"dev": "tsx watch src/server.ts", "start": "node dist/server.js", "build": "tsc"},
                    "dependencies": {"fastify": "^5.2.0", "react": "^19.0.0"},
                    "devDependencies": {"tsx": "^4.19.2", "typescript": "^5.7.2"}})


def server_ts(facts: Facts) -> str:
    name = "frontroom"
    text = f"""import Fastify from 'fastify';

// {SERVICES[name]["about"]}

const environment = process.env.SITE_ENVIRONMENT ?? 'staging';
const {{ default: settings }} = await import(`./config/${{environment}}.js`);

export const timeBudget = settings.{v(name, "config_key")} * 1000;
export const maxRetries = settings.maxRetries;

"""
    for function, code, message, names in refusals(name):
        shown = re.sub(r"\{(\w+)\}", r"${\1}", message)
        text += (f"export function {function}({', '.join(f'{field}: string' for field in names)}): Error {{\n"
                 f"  return new Error(`{code}: {shown}`);\n}}\n\n")
    text += f"const site = Fastify({{ bodyLimit: {v(name, 'payload_limit')} * 1024 * 1024 }});\n\n"
    for role, method, _ in operations(name, facts):
        text += (f"site.{method.lower()}('{v(name, f'endpoint.{role}', 'colon_path')}', async (request, reply) => "
                 f"reply.code({STATUS[role]}).send());\n")
    return text + "site.get('/health', async () => 'ok');\n\nawait site.listen({ port: settings.port, host: '0.0.0.0' });\n"


# ---------------------------------------------------------------- sentences

def calling(name: str, facts: Facts) -> str:
    if not upstreams(name, facts):
        return f"{name} works alone and sends no requests to our other programs."
    names = v(name, "dependencies", "list")
    return {"bidding": f"{name} needs {names} to be up.", "catalogue": f"While it works, {name} calls {names}.",
            "consignment": f"{name} depends on {names}.", "settlement": f"{name} uses {names}.",
            "frontroom": f"Every view of {name} is put together from its upstreams {names}."}[REPO_OF[name]]


def kept_out(name: str) -> str:
    """The rule about a caller that is not wanted."""
    if not SERVICES[name]["forbidden_caller"]:
        return ""
    return f"{name} may not be called by {v(name, 'forbidden_caller')}."


def retrying(name: str, facts: Facts) -> str:
    if not has(facts, name, "retries"):
        return ""
    if facts[f"{name}.retries"].value == 0:
        return f"After a failed call {name} {v(name, 'retries', 'retry_clause')}. {SERVICES[name]['no_retry']}"
    return f"After a failed call {name} {v(name, 'retries', 'retry_clause')}, with a growing pause in between."


def budget(name: str, form: str = "long") -> str:
    if len(environments(name)) == 2:
        return (f"The time budget of {name} is {v(name, 'timeout.production', form)} in production and "
                f"{v(name, 'timeout.staging', form)} in staging.")
    return f"The time budget of {name} is {v(name, 'timeout.production', form)} in production. There is no second copy for tests."


# ---------------------------------------------------------------- documents in the service repositories

def bidding_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    lead = f"# {name.capitalize()}\n\n{data['about']} {team(name)} looks after {name}, now at version {v(name, 'version')}.\n\n"
    if is_api(name):
        requests = "\n".join(v(name, f"endpoint.{role}") for role, _, _ in operations(name, facts))
        body = f"""## Requests

{name} listens on port {v(name, "port")} and understands these requests:

```http
{requests}
```

The full description is generated at build time and checked in as `openapi/{name}.json`.

Bodies of up to {v(name, "payload_limit", "short")} are accepted by {name}. Clients from outside get {v(name, "rate_limit", "thousands")} requests per minute.
"""
    else:
        body = f"""## No requests

{name} runs by itself, one run after the other. Its port {v(name, "port")} answers `/healthz` and nothing more.
"""
    return lead + body + f"""
## What it relies on

{calling(name, facts)} {kept_out(name)}

{retrying(name, facts)}

## Settings

They are in `appsettings.<Environment>.json`. {budget(name)} The number is kept under `{v(name, "config_key")}`.

## Know this before you change anything

{data["note"]}
"""


def catalogue_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    if is_api(name):
        does = {"create": "adds {}", "read": "returns {}", "cancel": "withdraws {}"}
        requests = " and ".join(f"`{v(name, f'endpoint.{role}')}` {does[role].format(an(data['noun']))}"
                                for role, _, _ in operations(name, facts))
        talk = (f"On port {v(name, 'port')}. The request {requests}.\n\n"
                f"The largest body {name} reads is {v(name, 'payload_limit', 'short')}.")
    else:
        talk = f"You do not. Port {v(name, 'port')} is there so that the platform can see whether {name} is alive."
    return f"""# {name}

### What is it for?

{data["about"]}

### How do I talk to it?

{talk}

### Which other programs does it call?

{calling(name, facts)} {retrying(name, facts)}

{f"### Who has to stay away?{chr(10)}{chr(10)}{kept_out(name)}" if kept_out(name) else ""}

### How long may it take?

{budget(name)} The setting is `{v(name, "config_key")}` in `src/main/resources/application.yml`, in the section of the environment.

### Which version is out, and whose is it?

Version {v(name, "version")} is out. {name} belongs to team {team(name)}.

### Is there anything odd about it?

{data["note"]}
"""


def consignment_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    use = {"create": f"to enter {an(data['noun'])}", "read": f"to look up {an(data['noun'])}", "cancel": "when the owner wants it back"}
    requests = "\n".join(f"  - `{v(name, f'endpoint.{role}')}` {use[role]}" for role, _, _ in operations(name, facts))
    return f"""# {name}

*{data["about"]}*

- **Team:** {team(name)}
- **Release:** version {v(name, "version")}
- **Port:** {v(name, "port")}
- **Largest body:** {v(name, "payload_limit", "short")}
- **Requests,** described in `api.raml`:
{requests}

## Limits in time

{budget(name)} Play reads it from `{v(name, "config_key")}` in `src/main/resources/<environment>.conf`.

## Other programs

{calling(name, facts)}

{retrying(name, facts)}

## From the warehouse

{data["note"]}
"""


def settlement_readme(facts: Facts) -> str:
    """One README for both programs, with the programs side by side."""
    names = REPOS["settlement"]

    def row(label: str, cell) -> str:
        return f"| {label} | " + " | ".join(cell(name) for name in names) + " |"

    rows = [row("Team", team), row("Version", lambda n: v(n, "version")), row("Port", lambda n: v(n, "port")),
            row("Start one", lambda n: f"`{v(n, 'endpoint.create')}`"), row("See one", lambda n: f"`{v(n, 'endpoint.read')}`"),
            row("Call one back", lambda n: f"`{v(n, 'endpoint.cancel')}`" if has(facts, n, "endpoint.cancel") else "not possible"),
            row("Largest body", lambda n: v(n, "payload_limit", "short")),
            row("Time budget in production", lambda n: v(n, "timeout.production", "short")),
            row("Time budget in staging", lambda n: v(n, "timeout.staging", "short")),
            row("Kept in the setting", lambda n: f"`{v(n, 'config_key')}`")]
    parts = "\n".join(f"## {name}\n\n{SERVICES[name]['about']}\n\n{calling(name, facts)} {kept_out(name)}\n\n"
                      f"{retrying(name, facts)}\n\n{SERVICES[name]['note']}\n" for name in names)
    return f"""# settlement

Two .NET programs for the days after a sale: one takes the money, the other hands it on.

| | {names[0]} | {names[1]} |
|---|---|---|
{chr(10).join(rows)}

{parts}
## Building

`dotnet build` in this folder builds both. Test payments go to the bank's practice system, which closes at six in the evening.
"""


def frontroom_readme(facts: Facts) -> str:
    name = "frontroom"
    data = SERVICES[name]
    use = {"create": "Remember lots for a visitor", "read": "Show what was remembered", "cancel": "Forget it all"}
    rows = "\n".join(f"| {use[role]} | `{v(name, f'endpoint.{role}')}` |" for role, _, _ in operations(name, facts))
    return f"""# frontroom

{data["about"]}

Made by team {team(name)}. Version {v(name, "version")} is live.

## Run it

```sh
npm ci
npm run dev
```

The site then answers on port {v(name, "port")} and uses the staging programs.

## Where the content comes from

{calling(name, facts)} {retrying(name, facts)}

{budget(name)} `{v(name, "config_key")}` in `src/config/` sets it. When it is used up, the view is sent with a grey box in the empty place.

## What the browser may ask

| Purpose | Request |
|---|---|
{rows}

The site refuses a body of more than {v(name, "payload_limit", "short")}.

## Hosting

The site runs on Fly.io, near the bidders, and not in our own Azure subscription. A WireGuard tunnel leads from there to the other programs. `flyctl deploy --config fly.production.toml` publishes it.

{data["note"]}
"""


CATALOGUE_ROOT = """# catalogue

Three Spring Boot programs around the printed and the online catalogue.

| Folder | In a few words |
|---|---|
| [lotbook](lotbook/README.md) | what we sell |
| [guideprice](guideprice/README.md) | what it may fetch |
| [provena](provena/README.md) | whether we may sell it |

Build one with `mvn package` in its folder. Each has its Bicep parameters in `infra/`.
"""


def cloud_readme(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'rate_limit', 'thousands')} |" for name in SERVICES if has(facts, name, "rate_limit"))
    return f"""# cloud

What all programs share in Azure.

- `bicep/container-app.bicep` is published to our registry as `bicep/container-app`. The parameter files in the other repositories refer to it by version.
- `apim/<program>/policy.xml` is the policy of one API in API Management. It names the address behind the API and the quota of a client.

## Quotas

A client is a subscription key. Our own programs talk to each other directly and are not counted.

| API | Requests per minute |
|---|---|
{rows}

sellerpay has no quota, because only the accounts department can reach it.

## Publishing a policy

Merge to `main`. The pipeline puts the policies in place, which takes about as long as making tea.
"""


# ---------------------------------------------------------------- docs-site: on call

FOOT = "\n---\n\n*Page reviewed ⟪date⟫*\n"

STAGES = {
    "before-the-sale": ("Before the sale", ["consigndesk", "provena", "guideprice", "lotbook"],
                        "Weeks of quiet work. Hardly anything here has to be mended at night. Mend it before the catalogue goes "
                        "to the printer."),
    "during-the-sale": ("During the sale", ["gavel", "paddleroll", "frontroom", "wantlist"],
                        "The auctioneer sells about two lots in a minute. Speak to the clerk first and look at the screen second."),
    "after-the-hammer": ("After the hammer", ["hammerbill", "sellerpay", "cratework"],
                         "Money and vans. Slow is fine, twice is not."),
}


def stage_page(key: str, facts: Facts) -> str:
    title, names, lead = STAGES[key]
    parts = []
    for name in names:
        data = SERVICES[name]
        first = (f"See whether everything {name} asks for answers is healthy." if upstreams(name, facts)
                 else f"The cause is in {name} or in its database.")
        parts.append(f"""## {name}

!!! failure "{v(name, "error_code")}"
    The time budget of {name} was used up. {first}

{data["remedy"]}

Production has {v(name, "replicas.production")} replicas of {name}. Each replica gets {v(name, "memory_limit", "gibi")} of memory and is restarted when it wants more.

{budget(name)} If the number looks wrong, compare `{v(name, "config_key")}` with what is deployed.

`{data["second_error"][0]}` is an answer and no failure. Leave it alone.

Not solved within the hour? Page {team(name)}, the owner of {name}.
""")
    return f"# {title}\n\n{lead}\n\n" + "\n".join(parts) + FOOT


def rota(facts: Facts) -> str:
    return """# The rota

One person has the pager for a week and one person sits in the saleroom while a sale is on. They are never the same person.

Find the page for the stage of the sale you are in:

1. [Before the sale](before-the-sale.md)
2. [During the sale](during-the-sale.md)
3. [After the hammer](after-the-hammer.md)

The error code comes right after the name of the program in the log. Codes that end in `TimedOut` are about time. All others are refusals, and the program did what it should.

Hand over on Monday, in person if you can. Say what you put off.
""" + FOOT


# ---------------------------------------------------------------- docs-site: numbers and map

def ports_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'version')} | {v(name, 'port')} | `{REPO_OF[name]}` |" for name in sorted(SERVICES))
    return f"""# Ports and versions

| Program | Version | Port | Repository |
|---|---|---|---|
{rows}

New programs take the next free number of their repository. Nothing is ever given the number of a program that was switched off.
""" + FOOT


def budgets_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'timeout.production', 'short')} | "
                     f"{v(name, 'timeout.staging', 'short') if len(environments(name)) == 2 else 'does not run'} | "
                     f"`{v(name, 'config_key')}` |" for name in sorted(SERVICES))
    return f"""# Time budgets

A program that has used up its budget stops, answers with 503 and writes a code that ends in `TimedOut`.

| Program | Budget in production | Budget in staging | Setting |
|---|---|---|---|
{rows}

The staging budgets are generous because the test database is a small one.
""" + FOOT


def capacity_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'replicas.production')} | {v(name, 'memory_limit', 'gibi')} | "
                     f"{v(name, 'payload_limit', 'short') if is_api(name) else 'takes none'} |" for name in sorted(SERVICES))
    return f"""# Capacity

What production has. In staging there is a single small copy of each program with an interface.

| Program | Replicas | Memory per replica | Largest body |
|---|---|---|---|
{rows}

Memory is ordered in steps of half a GiB, because Container Apps sells it that way.
""" + FOOT


def calls_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'dependencies', 'list')} |" for name in SERVICES if upstreams(name, facts))
    alone = [name for name in SERVICES if not upstreams(name, facts)]
    return f"""# Who calls whom

An object comes in at the consignment desk, gets an estimate and a place in the catalogue, is sold, paid for and driven away. The programs follow that order, and most calls go backwards along it.

| Program | Calls |
|---|---|
{rows}

{" and ".join(alone)} wait to be asked and ask nobody.

The same picture for Structurizr is in `workspace.dsl`.
""" + FOOT


def structurizr(facts: Facts) -> str:
    boxes = "\n".join(f'            {name} = container "{name}" "{SERVICES[name]["about"]}"' for name in SERVICES)
    arrows = "\n".join(f"        {name} -> {v(name, 'dependencies', 'member', target)} \"calls\""
                       for name in SERVICES for target in upstreams(name, facts))
    return f"""workspace "{COMPANY}" {{

    model {{
        house = softwareSystem "Saleroom software" {{
{boxes}
        }}

{arrows}
    }}

    views {{
        container house {{
            include *
            autoLayout lr
        }}
    }}
}}
"""


def no_go_page(facts: Facts) -> str:
    reasons = {
        "gavel": "A letter to collectors that asks about every lot would slow the sale it advertises.",
        "paddleroll": "Drivers need a delivery address. They do not need to know what somebody can afford.",
        "guideprice": "Estimates are private until a specialist has signed them.",
        "hammerbill": "Invoices show the buyer's name, and our buyers like to be discreet.",
        "sellerpay": "Nothing that happens in the heat of a sale should set money in motion.",
    }
    parts = "\n".join(f"## {name}\n\n{kept_out(name)} {reason}\n" for name, reason in reasons.items())
    return f"""# Calls we do not want

The network would let them through. We agreed not to make them, and reviewers send such a change back.

{parts}""" + FOOT


def teams_page(facts: Facts) -> str:
    parts = []
    for handle, remit in TEAMS.items():
        own = [name for name in SERVICES if facts[f"{name}.owner"].value == handle]
        listed = "\n".join(f"- {name}, owned by {team(name)}" for name in own)
        parts.append(f"## {handle.capitalize()}\n\nCares about {remit}. Chat: `#{handle}-help`\n\n{listed}\n")
    return "# Teams\n\nWe named the teams after pigments, so that nobody has to change the name when the work changes.\n\n" + \
        "\n".join(parts) + FOOT


# ---------------------------------------------------------------- docs-site: routines

def release_page(facts: Facts) -> str:
    return f"""# Releasing a program

1. Raise the version in the build file and in the `image` line of the parameter files. For frontroom that is the `fly.*.toml` files.
2. Put it on staging and let somebody from the saleroom click through it. provena and wantlist exist in production only, so run them against a copy of last month's lots.
3. Put it into production on a day without a sale.
4. Correct the pages here. A release without its pages is not finished.

**Quiet period.** Nothing is released in the last {v("platform", "quiet_period", "long")} before a sale. The quiet period ends when the last lot is sold.
""" + FOOT


def sale_page(facts: Facts) -> str:
    return f"""# Getting ready for a sale

The saleroom opens its doors an hour early, and so should we.

- Start the warm-up {v("platform", "warm_up", "long")} before the first lot. It opens each lot of the sale once, so that the photographs lie ready.
- Place a bid on the practice lot from the room, by telephone and from the site.
- Ask the clerk for the number of absentee bids. It should agree with the screen.
- Put the green pad on the front desk.
""" + FOOT


def records_page(facts: Facts) -> str:
    return f"""# Records and secrets

## Bid records

Bid records are kept for {v("platform", "bid_record_retention", "long")}. Buyers and sellers may dispute a sale for two years, and we allow for slow post.

Nobody may alter a bid record, the auctioneer included. A correction is a new record that points to the old one.

## Secrets

Secrets are kept in Key Vault and are replaced after {v("platform", "secret_lifetime", "long")}. The vault sends a reminder to the team in time. Never put one into a settings file.
""" + FOOT


# ---------------------------------------------------------------- docs-site: reasons and write-ups

def why(title: str, situation: str, decision: str, price: str) -> str:
    return f"""# {title}

**Status:** in force

**The situation.** {situation}

**What we decided.** {decision}

**What we pay for it.** {price}
""" + FOOT


def why_estimates(facts: Facts) -> str:
    return why("Why estimates stay indoors",
               "The site wanted to show an estimate while a visitor was still uploading a picture of grandmother's teapot.",
               f"{kept_out('guideprice')} An estimate reaches the public through the catalogue, after a specialist has signed it.",
               "Visitors wait some days for an answer. Quite a few send the teapot elsewhere.")


def why_money(facts: Facts) -> str:
    return why("Why the bidding engine never touches money",
               "It was tempting to prepare the payout in the very moment the hammer falls. Then a sale was annulled, and the "
               "seller had already been told about the money.",
               f"{kept_out('sellerpay')} Payouts begin with a paid invoice and with nothing else.",
               f"Money moves a day later than it could. {budget('sellerpay')} The bank fills most of it.")


def why_fly(facts: Facts) -> str:
    return why("Why the site lives somewhere else",
               "Bidders in Asia saw the price a moment after the room did, and they complained with good reason.",
               f"The site runs on Fly.io, close to the bidders. The other programs stay in Azure. In production there are "
               f"{v('frontroom', 'replicas.production')} replicas of frontroom, spread over three continents.",
               "Two clouds, two bills and two ways to publish.")


def write_up(facts: Facts) -> str:
    return f"""# The clock that would not sell

Sale of 11 June 2026, evening. Nobody was hurt and nothing was lost, except for some dignity.

## Timeline

- **19:12** Lot 88, a clock from a well-known film, is called. The number of visitors on the site grows tenfold.
- **19:13** The log fills with `{v("gavel", "error_code")}`. The auctioneer sees no bids from the internet.
- **19:15** The clerk asks for a pause and tells the room a story about clocks.
- **19:24** The onlookers are moved to the picture-only stream. Bids arrive again.

## Cause

Onlookers and bidders used the same way in. In production gavel gives up on a bid after {v("gavel", "timeout.production", "long")}, which is right for a bid and hopeless for a crowd. The {v("gavel", "replicas.production")} replicas of gavel in production were busy with people who only wanted to look.

## Changes

- Onlookers get a stream of their own, and it can be switched on ahead of a famous lot.
- The clerk has a short list of stories.
""" + FOOT


def index_page(facts: Facts) -> str:
    return f"""# Software at {COMPANY}

This site is for everybody who writes or minds our programs.

- **Something is wrong right now:** [the rota](on-call/rota.md)
- **I need a number:** [ports and versions](numbers/ports-and-versions.md), [time budgets](numbers/time-budgets.md), [capacity](numbers/capacity.md)
- **I need to know how it hangs together:** [who calls whom](map/who-calls-whom.md), [calls we do not want](map/calls-we-do-not-want.md), [teams](teams.md)
- **I am about to do something:** [releasing](routines/releasing.md), [getting ready for a sale](routines/before-a-sale.md), [records and secrets](routines/records-and-secrets.md)
- **I wonder who thought of that:** the folder `why/`
""" + FOOT


MKDOCS = as_yaml({
    "site_name": "Saleroom software",
    "theme": {"name": "material"},
    "markdown_extensions": ["admonition", "tables"],
    "nav": [
        {"Home": "index.md"},
        {"On call": [{"The rota": "on-call/rota.md"}, *({title: f"on-call/{key}.md"} for key, (title, _, _) in STAGES.items())]},
        {"Numbers": [{"Ports and versions": "numbers/ports-and-versions.md"}, {"Time budgets": "numbers/time-budgets.md"},
                     {"Capacity": "numbers/capacity.md"}]},
        {"Map": [{"Who calls whom": "map/who-calls-whom.md"}, {"Calls we do not want": "map/calls-we-do-not-want.md"}]},
        {"Teams": "teams.md"},
        {"Routines": [{"Releasing": "routines/releasing.md"}, {"Before a sale": "routines/before-a-sale.md"},
                      {"Records and secrets": "routines/records-and-secrets.md"}]},
    ]})


# ---------------------------------------------------------------- putting it together

def templates(facts: Facts) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files: dict[str, str] = {f"{repo}/ownership.yml": ownership(repo) for repo in REPOS}

    for repo in ("bidding", "settlement"):
        for name in REPOS[repo]:
            base = f"{repo}/src/{name.capitalize()}"
            files[f"{base}/{name.capitalize()}.csproj"] = csproj(name)
            files[f"{base}/Program.cs"] = program_cs(name, facts)
            for environment in environments(name):
                files[f"{base}/appsettings.{environment.capitalize()}.json"] = appsettings(name, environment, facts)
                files[f"{repo}/infra/{name}.{environment}.bicepparam"] = bicep_parameters(name, environment, facts)
            if is_api(name):
                files[f"{repo}/openapi/{name}.json"] = as_json(openapi(name, facts, for_json=True))
            if repo == "bidding":
                files[f"{base}/README.md"] = bidding_readme(name, facts)
    files["settlement/README.md"] = settlement_readme(facts)

    files["catalogue/README.md"] = CATALOGUE_ROOT
    for name in REPOS["catalogue"]:
        base = f"catalogue/{name}"
        files[f"{base}/README.md"] = catalogue_readme(name, facts)
        files[f"{base}/pom.xml"] = pom_xml(name)
        files[f"{base}/src/main/java/example/{ORG}/{name}/{name.capitalize()}Application.java"] = spring_application(name, facts)
        files[f"{base}/src/main/resources/application.yml"] = spring_settings(name, facts)
        if is_api(name):
            files[f"{base}/api.yml"] = as_yaml(openapi(name, facts, for_json=False))
        for environment in environments(name):
            files[f"{base}/infra/{environment}.bicepparam"] = bicep_parameters(name, environment, facts)

    for name in REPOS["consignment"]:
        base = f"consignment/{name}"
        files[f"{base}/README.md"] = consignment_readme(name, facts)
        files[f"{base}/build.sbt"] = build_sbt(name)
        files[f"{base}/api.raml"] = raml(name, facts)
        files[f"{base}/src/main/resources/routes"] = play_routes(name, facts)
        files[f"{base}/src/main/scala/controllers/{name.capitalize()}.scala"] = play_controller(name, facts)
        for environment in environments(name):
            files[f"{base}/src/main/resources/{environment}.conf"] = hocon_settings(name, environment, facts)
            files[f"{base}/infra/{environment}.bicepparam"] = bicep_parameters(name, environment, facts)

    files["frontroom/README.md"] = frontroom_readme(facts)
    files["frontroom/package.json"] = package_json()
    files["frontroom/api.yml"] = as_yaml(openapi("frontroom", facts, for_json=False))
    files["frontroom/src/server.ts"] = server_ts(facts)
    for environment in ENVIRONMENTS:
        files[f"frontroom/src/config/{environment}.ts"] = typescript_settings(environment, facts)
        files[f"frontroom/fly.{environment}.toml"] = fly_toml(environment)

    files["cloud/README.md"] = cloud_readme(facts)
    files["cloud/bicep/container-app.bicep"] = BICEP_MODULE
    for name in SERVICES:
        if has(facts, name, "rate_limit"):
            files[f"cloud/apim/{name}/policy.xml"] = apim_policy(name)

    files["docs-site/mkdocs.yml"] = MKDOCS
    for key in STAGES:
        files[f"docs-site/docs/on-call/{key}.md"] = stage_page(key, facts)
    for path, page in {
        "index.md": index_page, "teams.md": teams_page, "on-call/rota.md": rota,
        "numbers/ports-and-versions.md": ports_page, "numbers/time-budgets.md": budgets_page,
        "numbers/capacity.md": capacity_page,
        "map/who-calls-whom.md": calls_page, "map/workspace.dsl": structurizr, "map/calls-we-do-not-want.md": no_go_page,
        "routines/releasing.md": release_page, "routines/before-a-sale.md": sale_page,
        "routines/records-and-secrets.md": records_page,
        "why/estimates-stay-indoors.md": why_estimates, "why/bidding-never-touches-money.md": why_money,
        "why/the-site-lives-elsewhere.md": why_fly,
        "write-ups/2026-06-11-the-clock-that-would-not-sell.md": write_up,
    }.items():
        files[f"docs-site/docs/{path}"] = page(facts)
    # Sentences that do not apply to a service leave spaces at the end of a line or an empty paragraph.
    return {path: re.sub(r"\n{3,}", "\n\n", re.sub(r"[ ]+\n", "\n", text)) if path.endswith(".md") else text
            for path, text in files.items()}
