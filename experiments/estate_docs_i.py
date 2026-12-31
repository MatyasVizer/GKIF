"""Layout and documents of the ninth estate. See ``estate_data_i.py``.

Written as the people of a mountain lift operator might work. What sits in the lift stations is C++ and Erlang on
NixOS machines; the snow and slope programs are F# and Perl, configured by Salt pillar; the passes and gates are
Groovy, deployed by an AWS CDK application; what visitors see is Dart, Clojure and Swift, deployed by Pulumi with
one stack file for each environment. Envoy stands at the edge, Consul says who may call whom, a catalogue of
OpsLevel files and a SQL seed say which group has which program, and the shared pages are a plain field guide.
``templates`` has the same contract as the one in ``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_i import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
from experiments.estate_gen import Fact, m

Facts = dict[str, Fact]
REPO_OF = {name: repo for repo, names in REPOS.items() for name in names}
ENVIRONMENTS = ("production", "staging")
ROLES = ("create", "read", "cancel")
STATUS = {"create": 201, "read": 200, "cancel": 204}
STAMP = "Last looked at: ⟪date⟫"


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


def camel(text: str) -> str:
    first, *rest = re.split(r"[_\-]", text)
    return first + "".join(part[:1].upper() + part[1:] for part in rest)


def pascal(text: str) -> str:
    joined = camel(text)
    return joined[:1].upper() + joined[1:]


def group(name: str) -> str:
    return v(name, "owner", "crew") + " group"


def operations(name: str, facts: Facts) -> list[tuple[str, str, str]]:
    return [(role, *str(facts[f"{name}.endpoint.{role}"].value).split(" "))
            for role in ROLES if has(facts, name, f"endpoint.{role}")]


def address(name: str, target: str, environment: str = "production") -> str:
    middle = "" if environment == "production" else ".staging"
    return f"http://{v(name, 'dependencies', 'member', target)}{middle}.{ORG}.internal:{v(target, 'port')}"


def faults(name: str) -> list[tuple[str, str, str]]:
    data = SERVICES[name]
    return [("timed_out", v(name, "error_code"), data["timeout_error"]), ("refused", *data["second_error"])]


def limit(name: str, environment: str, form: str = "plain") -> str:
    return v(name, f"timeout.{environment}", form)


def yaml_block(pairs: list[tuple[str, str]], indent: int) -> list[str]:
    return [f"{' ' * indent}{key}: {value}" for key, value in pairs]


def reaches(name: str, facts: Facts) -> str:
    return v(name, "dependencies", "list") if called(name, facts) else "nothing else of ours"


def barred(name: str) -> str:
    return f"{name} must not be called from {v(name, 'forbidden_caller')}." if SERVICES[name]["forbidden_caller"] else ""


def resend_words(name: str, facts: Facts) -> str:
    if not has(facts, name, "retries"):
        return ""
    if facts[f"{name}.retries"].value == 0:
        return f"It {v(name, 'retries', 'again_clause')} when a call fails. {SERVICES[name]['no_resend']}"
    return f"When a call fails it {v(name, 'retries', 'again_clause')}."


def brief(name: str) -> str:
    return SERVICES[name]["about"]


# ---------------------------------------------------------------- ropeway: NixOS, C++, Erlang

def nix_module(name: str, facts: Facts) -> str:
    lines = [f"# {SERVICES[name]['nickname']}: one systemd service on each station host that runs it.",
             "{ config, pkgs, ... }:", "{", f"  systemd.services.{name} = {{",
             '    wantedBy = [ "multi-user.target" ];', "    environment = {",
             f'      LISTEN_PORT = "{v(name, "port")}";']
    if has(facts, name, "retries"):
        lines.append(f'      RESEND_LIMIT = "{v(name, "retries")}";')
    if has(facts, name, "payload_limit") and not has(facts, name, "rate_limit"):
        lines.append(f'      MAX_MESSAGE_BYTES = "{v(name, "payload_limit", "bytes")}";')
    for target in called(name, facts):
        lines.append(f'      {target.upper()}_URL = "{address(name, target)}";')
    lines += ["    };", "    serviceConfig = {", f'      ExecStart = "${{pkgs.stavelund.{name}}}/bin/{name}";',
              f'      MemoryMax = "{v(name, "memory_limit", "compose_size")}";', '      Restart = "on-failure";',
              "    };", "  };", "}"]
    return "\n".join(lines) + "\n"


def nix_environment(environment: str, facts: Facts) -> str:
    lines = [f"# Station hosts, {environment}. Imported by flake.nix.", "{", "  imports = [",
             *(f"    ../modules/{name}.nix" for name in REPOS["ropeway"]), "  ];", ""]
    for name in REPOS["ropeway"]:
        value = limit(name, environment, "go")
        lines.append(f'  systemd.services.{name}.environment.{v(name, "config_key")} = "{value}";')
    lines.append("")
    lines.append("  # how many station hosts carry each program")
    for name in REPOS["ropeway"]:
        count = v(name, "replicas.production") if environment == "production" else "1"
        lines.append(f"  stavelund.instances.{name} = {count};")
    lines.append("}")
    return "\n".join(lines) + "\n"


FLAKE = """{
  description = "Programs of the lift stations";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-24.11";

  outputs = { self, nixpkgs }: {
    nixosConfigurations.station-production = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [ ./nix/environments/production.nix ];
    };
    nixosConfigurations.station-staging = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [ ./nix/environments/staging.nix ];
    };
  };
}
"""


def cmake(name: str) -> str:
    return f"""cmake_minimum_required(VERSION 3.22)
project({name} VERSION {v(name, "version")} LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
add_executable({name} main.cpp)
target_link_libraries({name} PRIVATE station_common)
"""


def cpp_main(name: str, facts: Facts) -> str:
    lines = [f"// {brief(name)}", '#include <cstdlib>', '#include <string>', "", '#include "faults.hpp"',
             '#include "station/http.hpp"', "", "int main() {",
             f'  const auto cutoff = station::duration_from_env("{v(name, "config_key")}");']
    if has(facts, name, "retries"):
        lines.append('  const int resends = std::atoi(std::getenv("RESEND_LIMIT"));')
    lines += [f"  station::Server server{{{v(name, 'port')}, cutoff}};"]
    for role, method, _ in operations(name, facts):
        lines.append(f'  server.route("{method}", "{v(name, f"endpoint.{role}", "path")}", station::{STATUS[role]});')
    if has(facts, name, "retries"):
        lines.append("  server.set_resends(resends);")
    lines += ["  return server.run();", "}"]
    return "\n".join(lines) + "\n"


def cpp_faults(name: str) -> str:
    text = f"// What {name} says when something is wrong. The code goes first so that the log can be searched.\n#pragma once\n#include <string>\n"
    for function, code, message in faults(name):
        arguments = ", ".join(f"const std::string& {field}" for field in fields(message))
        body = '"' + code + ": " + re.sub(r"\{(\w+)\}", r'" + \1 + "', message) + '"'
        text += f"\ninline std::string {function}({arguments}) {{\n  return std::string({body});\n}}\n"
    return text


def erlang_app(name: str) -> str:
    return f"""{{application, {name},
 [{{description, "{brief(name)}"}},
  {{vsn, "{v(name, "version")}"}},
  {{modules, [{name}_sampler, {name}_faults, {name}_health]}},
  {{applications, [kernel, stdlib, inets]}}]}}.
"""


def erlang_sampler(name: str, facts: Facts) -> str:
    targets = "\n".join(f'    ask_slowdown(os:getenv("{target.upper()}_URL")),' for target in called(name, facts))
    return f"""-module({name}_sampler).
-export([start/0]).

start() ->
    Cutoff = os:getenv("{v(name, "config_key")}"),
    loop(Cutoff).

loop(Cutoff) ->
    Gust = read_masts(Cutoff),
    maybe_slow(Gust),
    timer:sleep(2000),
    loop(Cutoff).

maybe_slow(Gust) when Gust < 14 -> ok;
maybe_slow(_) ->
{targets}
    ok.

read_masts(_Cutoff) -> 0.
ask_slowdown(_Url) -> ok.
"""


def erlang_health(name: str) -> str:
    return f"""-module({name}_health).
-export([start/0]).

%% Only says that the program is alive.
start() ->
    {{ok, Socket}} = gen_tcp:listen({v(name, "port")}, [binary, {{active, false}}]),
    accept(Socket).

accept(Socket) ->
    {{ok, Client}} = gen_tcp:accept(Socket),
    ok = gen_tcp:send(Client, <<"alive">>),
    gen_tcp:close(Client),
    accept(Socket).
"""


def erlang_faults(name: str) -> str:
    text = f"%% Messages of {name}.\n-module({name}_faults).\n-export([timed_out/{len(fields(faults(name)[0][2]))}, refused/{len(fields(faults(name)[1][2]))}]).\n"
    for function, code, message in faults(name):
        arguments = ", ".join(pascal(field) for field in fields(message))
        shaped = re.sub(r"\{(\w+)\}", "~s", message)
        text += f'\n{function}({arguments}) ->\n    io_lib:format("{code}: {shaped}", [{arguments}]).\n'
    return text


def http_file(name: str, facts: Facts) -> str:
    words = {"create": "add", "read": "look up", "cancel": "withdraw"}
    text = f"# Requests for {name}, for the REST client of your editor. Production.\n@host = http://{name}.{ORG}.internal:{v(name, 'port')}\n"
    for role, method, _ in operations(name, facts):
        text += f"\n### {words[role]} a {SERVICES[name]['noun']}\n{method} {{{{host}}}}{v(name, f'endpoint.{role}', 'path')}\nAccept: application/json\n"
        if role == "create":
            text += "Content-Type: application/json\n\n{}\n"
    return text


# The ropeway authors write short notes: facts first, no padding.

def ropeway_readme(name: str, facts: Facts) -> str:
    lines = [f"# {name}", "", f"{brief(name)} Usually called the {SERVICES[name]['nickname']}.", "", STAMP, "",
             f"- steward: {group(name)}", f"- build: {v(name, 'version')}", f"- socket: {v(name, 'port')}",
             f"- reaches out to: {reaches(name, facts)}"]
    for role, _, _ in operations(name, facts) if is_api(name) else []:
        lines.append(f"- {role}: `{v(name, f'endpoint.{role}')}`")
    if has(facts, name, "payload_limit"):
        lines.append(f"- largest message: {v(name, 'payload_limit', 'short')}")
    if has(facts, name, "rate_limit"):
        lines.append(f"- edge admits {v(name, 'rate_limit', 'thousands')} requests per minute")
    if barred(name):
        lines += ["", barred(name)]
    lines += ["", SERVICES[name]["quirk"]]
    return "\n".join(lines) + "\n"


def ropeway_runbook(name: str, facts: Facts) -> str:
    text = f"""# {name}: at the station

{STAMP}

## `{v(name, "error_code")}`

Means the time budget ran out. Cut-off: {limit(name, "production", "long")} in production, {limit(name, "staging", "long")} in staging.
Set by `{v(name, "config_key")}` in `nix/environments/`.

{SERVICES[name]["remedy"]}

## `{SERVICES[name]["second_error"][0]}`

A refusal or a warning, not a crash. Read the rest of the line.

## Sizes

- memory ceiling per host: {v(name, "memory_limit", "short")}
- instances in production: {v(name, "replicas.production")}
"""
    if has(facts, name, "retries"):
        text += f"- re-sends: {v(name, 'retries', 'retry_noun')}\n\n{resend_words(name, facts)}\n"
    return text


# ---------------------------------------------------------------- snowfield: Salt, F#, Perl

def pillar(name: str, environment: str, facts: Facts) -> str:
    pairs = [("listenPort", v(name, "port")),
             ("instances", v(name, "replicas.production") if environment == "production" else "1"),
             ("memoryLimit", v(name, "memory_limit", "mebi")),
             (v(name, "config_key"), limit(name, environment, "go")),
             ("logLevel", "info" if environment == "production" else "debug")]
    if has(facts, name, "retries"):
        pairs.insert(3, ("resendLimit", v(name, "retries")))
    if has(facts, name, "payload_limit") and not has(facts, name, "rate_limit"):
        pairs.append(("maxMessageBytes", v(name, "payload_limit", "bytes")))
    lines = [f"{name}:", *yaml_block(pairs, 2)]
    if called(name, facts):
        lines.append("  upstreams:")
        lines += [f'    {target}: "{address(name, target, environment)}"' for target in called(name, facts)]
    return "\n".join(lines) + "\n"


PILLAR_TOP = """base:
  'snow-prod-*':
    - production.prusik
    - production.klemheist
    - production.clovehitch
  'snow-stg-*':
    - staging.prusik
    - staging.klemheist
    - staging.clovehitch
"""


def fsproj(name: str) -> str:
    return f"""<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <Version>{v(name, "version")}</Version>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="Faults.fs" />
    <Compile Include="Program.fs" />
  </ItemGroup>
  <ItemGroup>
    <PackageReference Include="Giraffe" Version="7.0.2" />
  </ItemGroup>
</Project>
"""


def fsharp_program(name: str, facts: Facts) -> str:
    routes = []
    for role, method, path in operations(name, facts):
        marker = v(name, f"endpoint.{role}", "path")
        routes.append(f'            {method} >=> routef "{marker}" (fun _ -> setStatusCode {STATUS[role]})')
    return f"""/// {brief(name)}
module {pascal(name)}.Program

open Giraffe
open Microsoft.AspNetCore.Builder

let cutoff = Pillar.duration "{v(name, "config_key")}"
let listenPort = {v(name, "port")}

let routes : HttpHandler =
    choose
        [
{chr(10).join(routes)}
        ]

let app = WebApplication.CreateBuilder().Build()
app.UseGiraffe routes
app.Run(sprintf "http://0.0.0.0:%d" listenPort)
"""


def fsharp_faults(name: str) -> str:
    text = f"/// Messages of {name}. The code comes first.\nmodule {pascal(name)}.Faults\n"
    for function, code, message in faults(name):
        arguments = " ".join(f"({camel(field)}: string)" for field in fields(message))
        shaped = re.sub(r"\{\w+\}", "%s", message)
        values = " ".join(camel(field) for field in fields(message))
        text += f'\nlet {camel(function)} {arguments} =\n    sprintf "{code}: {shaped}" {values}\n'
    return text


def wadl(name: str, facts: Facts) -> str:
    text = f"""<?xml version="1.0" encoding="UTF-8"?>
<application xmlns="http://wadl.dev.java.net/2009/02">
  <doc title="{name}">{brief(name)}</doc>
  <resources base="http://{name}.{ORG}.internal:{v(name, 'port')}">
"""
    for role, method, _ in operations(name, facts):
        text += f"""    <resource path="{v(name, f'endpoint.{role}', 'path')}">
      <method name="{method}" id="{camel(role)}{pascal(SERVICES[name]['noun'].replace(' ', '-'))}">
        <response status="{STATUS[role]}"/>
      </method>
    </resource>
"""
    return text + "  </resources>\n</application>\n"


def perl_script(name: str, facts: Facts) -> str:
    urls = "\n".join(f"my ${target}_url = $pillar->{{upstreams}}{{{target}}};" for target in called(name, facts))
    return f"""#!/usr/bin/perl
# {brief(name)}
use strict;
use warnings;
use lib 'lib';
use Clovehitch::Faults;
use Clovehitch::Version;
use Station::Pillar qw(read_pillar);

my $pillar = read_pillar('clovehitch');
my $cutoff = $pillar->{{{v(name, "config_key")}}};
my $resends = $pillar->{{resendLimit}};
{urls}

# Health check for the monitoring host.
my $port = {v(name, "port")};

plan_tonight($cutoff, $resends);
"""


def perl_faults(name: str) -> str:
    text = "package Clovehitch::Faults;\nuse strict;\nuse warnings;\n"
    for function, code, message in faults(name):
        names = ", ".join(f"${field}" for field in fields(message))
        shaped = re.sub(r"\{(\w+)\}", r"$\1", message)
        text += f'\nsub {function} {{\n    my ({names}) = @_;\n    return "{code}: {shaped}";\n}}\n'
    return text + "\n1;\n"


def perl_version(name: str) -> str:
    return f"package Clovehitch::Version;\nour $VERSION = '{v(name, 'version')}';\n1;\n"


# The snowfield authors are chatty and write questions and answers.

def snow_readme(name: str, facts: Facts) -> str:
    text = f"""# The {SERVICES[name]["nickname"]} ({name})

{STAMP}

Hello. {brief(name)}

### Who do I ask?

The {group(name)}. Please write in their channel rather than ringing one person at night.

### Where does it live?

It answers on port {v(name, "port")} and the newest release is {v(name, "version")}. In production there are {v(name, "replicas.production")} instances, each with up to {v(name, "memory_limit", "short")} of memory.
"""
    if is_api(name):
        text += f"""
### What can I ask it?

You can add a {SERVICES[name]["noun"]} with `{v(name, "endpoint.create")}` and read one back with `{v(name, "endpoint.read")}`.
A message to it may be no bigger than {v(name, "payload_limit", "short")}."""
        if has(facts, name, "rate_limit"):
            text += f" The edge admits {v(name, 'rate_limit')} requests per minute for each key."
        text += "\n"
    text += f"""
### Does it lean on anything?

It reaches out to {reaches(name, facts)}. {barred(name)}

### Anything odd I should know?

{SERVICES[name]["quirk"]}
"""
    return text


def snow_notes(name: str, facts: Facts) -> str:
    text = f"""# Night notes for {name}

{STAMP}

**The log says `{v(name, "error_code")}`. What now?**

Something took longer than the cut-off, which is {limit(name, "production", "spoken")} in production and {limit(name, "staging", "spoken")} in staging.
The key in the pillar is `{v(name, "config_key")}`. {SERVICES[name]["remedy"]}

**And `{SERVICES[name]["second_error"][0]}`?**

That one is the program saying no. It is usually right.
"""
    if has(facts, name, "retries"):
        text += f"\n**Will it try by itself?**\n\n{resend_words(name, facts)}\n"
    text += "\n**Who is it, again?**\n\nStewardship sits with the " + group(name) + ".\n"
    return text


# ---------------------------------------------------------------- gatehouse: AWS CDK and Groovy

def cdk_config(environment: str, facts: Facts) -> str:
    lines = [f"// {environment}. Read by infra/bin/app.ts.", "export const config = {"]
    for name in REPOS["gatehouse"]:
        if environment not in environments(name):
            continue
        unit = "milliseconds" if SERVICES[name].get("timeout_unit") == "ms" else "seconds"
        count = v(name, "replicas.production") if environment == "production" else "1"
        lines += [f"  {name}: {{", f"    {v(name, 'config_key')}: {limit(name, environment)}, // {unit}",
                  f"    desiredCount: {count},", "  },"]
    lines.append("};")
    return "\n".join(lines) + "\n"


def cdk_stack(name: str, facts: Facts) -> str:
    env = [f"        {v(name, 'config_key')}: String(props.{v(name, 'config_key')}),"]
    if has(facts, name, "retries"):
        env.append(f"        RESEND_LIMIT: '{v(name, 'retries')}',")
    for target in called(name, facts):
        env.append(f"        {target.upper()}_URL: '{address(name, target)}',")
    body = chr(10).join(env)
    return f"""import {{ Stack, StackProps }} from 'aws-cdk-lib';
import * as ecs from 'aws-cdk-lib/aws-ecs';
import {{ Construct }} from 'constructs';

/** {brief(name)} */
export class {pascal(name)}Stack extends Stack {{
  constructor(scope: Construct, id: string, props: StackProps & {{ {v(name, "config_key")}: number; desiredCount: number }}) {{
    super(scope, id, props);
    const task = new ecs.FargateTaskDefinition(this, 'Task', {{
      memoryLimitMiB: {v(name, "memory_limit")},
      cpu: 512,
    }});
    task.addContainer('{name}', {{
      image: ecs.ContainerImage.fromRegistry('{REGISTRY}/{name}'),
      portMappings: [{{ containerPort: {v(name, "port")} }}],
      environment: {{
{body}
      }},
    }});
  }}
}}
"""


CDK_APP = """import { App } from 'aws-cdk-lib';
import { MunterStack } from '../lib/munter-stack';
import { BachmannStack } from '../lib/bachmann-stack';
import { TurksheadStack } from '../lib/turkshead-stack';

const app = new App();
const environment = app.node.tryGetContext('environment') ?? 'staging';
const { config } = require(`../config/${environment}`);

new MunterStack(app, `munter-${environment}`, config.munter);
new BachmannStack(app, `bachmann-${environment}`, config.bachmann);
if (config.turkshead) {
  new TurksheadStack(app, `turkshead-${environment}`, config.turkshead);
}
"""


def gradle(name: str) -> str:
    return f"""plugins {{
    id 'groovy'
    id 'application'
}}

group = 'example.{ORG}'
version = '{v(name, "version")}'

dependencies {{
    implementation 'org.apache.groovy:groovy-all:4.0.22'
}}
"""


def groovy_app(name: str, facts: Facts) -> str:
    routes = "\n".join(f"        server.on('{method}', '{v(name, f'endpoint.{role}', 'path')}') {{ {STATUS[role]} }}"
                       for role, method, _ in operations(name, facts))
    resends = "    int resends = System.getenv('RESEND_LIMIT') as int\n" if has(facts, name, "retries") else ""
    main = (f"    static void main(String[] args) {{\n        def server = new GateServer({v(name, 'port')})\n{routes}\n        server.start()\n    }}\n"
            if is_api(name) else
            f"    static void main(String[] args) {{\n        new HealthEndpoint({v(name, 'port')}).start()\n        new NightClose().run()\n    }}\n")
    return f"""package example.{ORG}.{name}

/** {brief(name)} */
class Application {{
    long cutoff = System.getenv('{v(name, "config_key")}') as long
{resends}
{main}}}
"""


def groovy_faults(name: str) -> str:
    text = f"package example.{ORG}.{name}\n\nclass Faults {{\n"
    for function, code, message in faults(name):
        arguments = ", ".join(f"String {field}" for field in fields(message))
        shaped = re.sub(r"\{(\w+)\}", r"${\1}", message)
        text += f'    static String {camel(function)}({arguments}) {{\n        "{code}: {shaped}"\n    }}\n'
    return text + "}\n"


def smithy(name: str, facts: Facts) -> str:
    noun = pascal(SERVICES[name]["noun"].replace(" ", "-"))
    verbs = {"create": "Create", "read": "Get", "cancel": "Cancel"}
    ops = [verbs[role] + noun for role, _, _ in operations(name, facts)]
    text = f"""$version: "2"

namespace example.{ORG}.{name}

/// {brief(name)}
service {pascal(name)} {{
    version: "{v(name, "version")}"
    operations: [{", ".join(ops)}]
}}
"""
    for (role, method, path), operation in zip(operations(name, facts), ops):
        marker = v(name, f"endpoint.{role}", "path")
        labels = "".join(f"\n        @required\n        @httpLabel\n        {field}: String\n" for field in fields(path))
        text += (f'\n@http(method: "{method}", uri: "{marker}", code: {STATUS[role]})\n'
                 f"operation {operation} {{\n    input := {{{labels}}}\n}}\n")
    return text


# The gatehouse author likes tables.

def gate_readme(name: str, facts: Facts) -> str:
    rows = [("Steward", v(name, "owner")), ("Build", v(name, "version")), ("Socket", v(name, "port"))]
    for role, _, _ in operations(name, facts) if is_api(name) else []:
        rows.append((f"{role.capitalize()} call", f"`{v(name, f'endpoint.{role}')}`"))
    if has(facts, name, "payload_limit"):
        rows.append(("Largest message", v(name, "payload_limit", "megabytes")))
    if has(facts, name, "rate_limit"):
        rows.append(("Edge throttle", f"{v(name, 'rate_limit', 'thousands')} requests per minute"))
    if has(facts, name, "retries"):
        rows.append(("Re-sends", v(name, "retries", "retry_cell")))
    rows.append(("Reaches out to", reaches(name, facts)))
    table = "\n".join(f"| {key} | {value} |" for key, value in rows)
    return f"""# {name}

{brief(name)} In the control room it is the {SERVICES[name]["nickname"]}.

| | |
|---|---|
{table}

{barred(name)}

> {SERVICES[name]["quirk"]}

{STAMP}
"""


def gate_runbook(name: str, facts: Facts) -> str:
    columns = environments(name)
    head = "| | " + " | ".join(columns) + " |\n|---|" + "---|" * len(columns)
    cut = "| Cut-off | " + " | ".join(limit(name, e, "sec") for e in columns) + " |"
    count = "| Instances | " + " | ".join(v(name, "replicas.production") if e == "production" else "1" for e in columns) + " |"
    text = f"""# Runbook: {name}

{STAMP}

{head}
{cut}
{count}

Memory ceiling for each task: {v(name, "memory_limit", "short")}. The cut-off is configured as `{v(name, "config_key")}`.

| Log line | First step |
|---|---|
| `{v(name, "error_code")}` | {SERVICES[name]["remedy"]} |
| `{SERVICES[name]["second_error"][0]}` | Read the line. It names the thing that was refused. |
"""
    if has(facts, name, "retries"):
        text += f"\n{resend_words(name, facts)}\n"
    return text


# ---------------------------------------------------------------- guestside: Pulumi; Dart, Clojure, Swift

def pulumi_stack(environment: str, facts: Facts) -> str:
    lines = ["config:", "  aws:region: eu-central-1"]
    for name in REPOS["guestside"]:
        pairs = [("port", v(name, "port")),
                 ("instances", v(name, "replicas.production") if environment == "production" else "1"),
                 ("memoryMiB", v(name, "memory_limit"))]
        unit = "seconds"
        pairs.append((v(name, "config_key"), f"{limit(name, environment)} # {unit}"))
        if has(facts, name, "retries"):
            pairs.append(("resendLimit", v(name, "retries")))
        lines.append(f"  guestside:{name}:")
        lines += yaml_block(pairs, 4)
        if called(name, facts):
            lines.append("    upstreams:")
            lines += [f'      {target}: "{address(name, target, environment)}"' for target in called(name, facts)]
    return "\n".join(lines) + "\n"


PULUMI_PROJECT = """name: guestside
runtime: nodejs
description: What visitors see on their telephones, and the hire counter
"""

PULUMI_INDEX = """import * as pulumi from '@pulumi/pulumi';
import { webProgram } from './web-program';

const config = new pulumi.Config('guestside');

for (const name of ['zeppelin', 'constrictor', 'sheepshank']) {
  webProgram(name, config.requireObject(name));
}
"""

PULUMI_HELPER = """import * as awsx from '@pulumi/awsx';

/** One container service for each program, sized from the stack file. */
export function webProgram(name: string, settings: any): void {
  new awsx.ecs.FargateService(name, {
    desiredCount: settings.instances,
    taskDefinitionArgs: {
      container: {
        name,
        image: `images.stavelund.internal/${name}`,
        memory: settings.memoryMiB,
        portMappings: [{ containerPort: settings.port }],
        environment: Object.entries(settings).map(([key, value]) => ({ name: key, value: String(value) })),
      },
    },
  });
}
"""


def pubspec(name: str) -> str:
    return f"""name: {name}
description: {brief(name).split(":")[0]}.
version: {v(name, "version")}
publish_to: none

environment:
  sdk: ^3.5.0

dependencies:
  shelf: ^1.4.1
  shelf_router: ^1.1.4
"""


def dart_server(name: str, facts: Facts) -> str:
    routes = "\n".join(f"    ..{method.lower()}('{v(name, f'endpoint.{role}', 'path').replace(chr(123), '<').replace(chr(125), '>')}', answer({STATUS[role]}))"
                       for role, method, _ in operations(name, facts))
    return f"""/// {brief(name)}
import 'dart:io';

import 'package:shelf/shelf_io.dart' as io;
import 'package:shelf_router/shelf_router.dart';

final cutoff = Duration(seconds: int.parse(Platform.environment['{v(name, "config_key")}']!));
final resends = int.parse(Platform.environment['resendLimit']!);

Future<void> main() async {{
  final router = Router()
{routes};
  await io.serve(router.call, InternetAddress.anyIPv4, {v(name, "port")});
}}
"""


def dart_faults(name: str) -> str:
    text = f"/// Messages of {name}, code first.\n"
    for function, code, message in faults(name):
        arguments = ", ".join(f"String {field}" for field in fields(message))
        shaped = re.sub(r"\{(\w+)\}", r"${\1}", message)
        text += f"\nString {camel(function)}({arguments}) => '{code}: {shaped}';\n"
    return text


def lein(name: str) -> str:
    return f"""(defproject {ORG}/{name} "{v(name, "version")}"
  :description "{brief(name)}"
  :dependencies [[org.clojure/clojure "1.12.0"]
                 [compojure "1.7.1"]
                 [ring/ring-jetty-adapter "1.12.2"]]
  :main {name}.core)
"""


def clj_core(name: str, facts: Facts) -> str:
    routes = "\n".join(f'  ({method} "{v(name, f"endpoint.{role}", "colon_path")}" [] {{:status {STATUS[role]}}})'
                       for role, method, _ in operations(name, facts))
    return f"""(ns {name}.core
  (:require [compojure.core :refer [defroutes GET POST DELETE]]
            [ring.adapter.jetty :refer [run-jetty]]))

(def cutoff-seconds
  (Long/parseLong (System/getenv "{v(name, "config_key")}")))

(defroutes app
{routes})

(defn -main [& _]
  (run-jetty app {{:port {v(name, "port")}}}))
"""


def clj_faults(name: str) -> str:
    text = f"(ns {name}.faults)\n"
    for function, code, message in faults(name):
        arguments = " ".join(fields(message))
        shaped = re.sub(r"\{\w+\}", "%s", message)
        text += f'\n(defn {function.replace("_", "-")} [{arguments}]\n  (format "{code}: {shaped}" {arguments}))\n'
    return text


def swift_package(name: str) -> str:
    return f"""// swift-tools-version:5.10
import PackageDescription

let package = Package(
    name: "{name}",
    dependencies: [.package(url: "https://github.com/vapor/vapor.git", from: "4.106.0")],
    targets: [.executableTarget(name: "{name}", dependencies: [.product(name: "Vapor", package: "vapor")])]
)
"""


def swift_version(name: str) -> str:
    return f'/// Set by hand when a release is cut.\nlet buildVersion = "{v(name, "version")}"\n'


def swift_routes(name: str, facts: Facts) -> str:
    routes = "\n".join(f'    app.on(.{method}, "{v(name, f"endpoint.{role}", "colon_path").lstrip("/")}") {{ _ in HTTPStatus(statusCode: {STATUS[role]}) }}'
                       for role, method, _ in operations(name, facts))
    return f"""import Vapor

/// {brief(name)}
func configure(_ app: Application) throws {{
    app.http.server.configuration.port = {v(name, "port")}
    let cutoff = Int(Environment.get("{v(name, "config_key")}")!)!
    app.storage[CutoffKey.self] = .seconds(Int64(cutoff))
{routes}
}}
"""


def swift_faults(name: str) -> str:
    text = f"/// Messages of {name}.\nenum Faults {{\n"
    for function, code, message in faults(name):
        arguments = ", ".join(f"_ {field}: String" for field in fields(message))
        shaped = re.sub(r"\{(\w+)\}", r"\\(\1)", message)
        text += f'    static func {camel(function)}({arguments}) -> String {{\n        "{code}: {shaped}"\n    }}\n'
    return text + "}\n"


def bru_files(name: str, facts: Facts) -> dict[str, str]:
    words = {"create": "new", "read": "look-up", "cancel": "withdraw"}
    noun = SERVICES[name]["noun"].replace(" ", "-")
    files = {f"guestside/bruno/{name}/bruno.json": json.dumps({"version": "1", "name": name, "type": "collection"}, indent=2, ensure_ascii=False) + "\n"}
    for number, (role, method, _) in enumerate(operations(name, facts), start=1):
        files[f"guestside/bruno/{name}/{words[role]}-{noun}.bru"] = f"""meta {{
  name: {words[role]} {noun}
  type: http
  seq: {number}
}}

{method.lower()} {{
  url: http://{name}.{ORG}.internal:{v(name, "port")}{v(name, f"endpoint.{role}", "colon_path")}
  body: {"json" if role == "create" else "none"}
}}
"""
    return files


# The guestside people write in full sentences.

def guest_readme(name: str, facts: Facts) -> str:
    calls = " ".join(f"`{v(name, f'endpoint.{role}')}` {words}." for role, words in
                     (("create", "adds one"), ("read", "reads one back"), ("cancel", "withdraws one"))
                     if has(facts, name, f"endpoint.{role}"))
    rate = (f" At the edge, each key is admitted {v(name, 'rate_limit', 'req_min')} and no more."
            if has(facts, name, "rate_limit") else "")
    return f"""# {name}, the {SERVICES[name]["nickname"]}

{STAMP}

{brief(name)} It is looked after by the {group(name)}, and the build now running is {v(name, "version")}.

The things it deals in are {SERVICES[name]["noun"]}s. {calls} Everything is served on port {v(name, "port")}, and a message larger than {v(name, "payload_limit", "short")} is turned back.{rate}

For its own work it leans on {reaches(name, facts)}. {resend_words(name, facts)} {barred(name)}

{SERVICES[name]["quirk"]}
"""


def guest_on_call(name: str, facts: Facts) -> str:
    return f"""# If {name} wakes you

{STAMP}

The line to look for is `{v(name, "error_code")}`. It means the work was abandoned at the cut-off, which in production is
{limit(name, "production", "long")}; in staging it is {limit(name, "staging", "long")}. You change it with `{v(name, "config_key")}` in the Pulumi
stack file, but please do not do that at night.

{SERVICES[name]["remedy"]}

If instead you see `{SERVICES[name]["second_error"][0]}`, the program has declined something on purpose.

Production runs {v(name, "replicas.production")} instances with a memory ceiling of {v(name, "memory_limit", "short")} apiece. Should you need help, the {group(name)} are the people.
"""


# ---------------------------------------------------------------- hillhosts: Envoy and Consul

def envoy() -> str:
    public = [name for name in SERVICES if "rate" in SERVICES[name]]
    lines = ["# The edge proxy. Limits are for each API key.", "static_resources:", "  listeners:",
             "    - name: edge", "      address:", "        socket_address:", "          address: 0.0.0.0",
             "          port_value: 8443", "      per_connection_buffer_limit_bytes: 65536", "      filter_chains:",
             "        - filters:", "            - name: envoy.filters.network.http_connection_manager",
             "              typed_config:",
             '                "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager',
             "                stat_prefix: edge", "                route_config:", "                  virtual_hosts:"]
    for name in public:
        rate = v(name, "rate_limit")
        lines += [f"                    - name: {name}",
                  f'                      domains: ["{name}.{ORG}.example"]',
                  "                      typed_per_filter_config:",
                  "                        envoy.filters.http.local_ratelimit:",
                  f"                          stat_prefix: {name}",
                  "                          token_bucket:",
                  f"                            max_tokens: {rate}",
                  f"                            tokens_per_fill: {rate}",
                  "                            fill_interval: 60s",
                  "                        envoy.filters.http.buffer:",
                  "                          buffer:",
                  f"                            max_request_bytes: {v(name, 'payload_limit', 'bytes')}",
                  "                      routes:",
                  "                        - match:", '                            prefix: "/"',
                  "                          route:", f"                            cluster: {name}"]
    lines.append("  clusters:")
    for name in public:
        lines += [f"    - name: {name}", "      type: STRICT_DNS", "      load_assignment:",
                  f"        cluster_name: {name}", "        endpoints:", "          - lb_endpoints:",
                  "              - endpoint:", "                  address:", "                    socket_address:",
                  f"                      address: {name}.{ORG}.internal",
                  f"                      port_value: {v(name, 'port')}"]
    return "\n".join(lines) + "\n"


def allowed_calls(facts: Facts) -> str:
    entries = [{"source": name, "destinations": [v(name, "dependencies", "member", target) for target in called(name, facts)]}
               for name in SERVICES if called(name, facts)]
    return json.dumps({"Kind": "allow-list", "Entries": entries}, indent=2, ensure_ascii=False) + "\n"


def denied_calls() -> str:
    entries = [{"destination": name, "deniedSource": v(name, "forbidden_caller")}
               for name in SERVICES if SERVICES[name]["forbidden_caller"]]
    return json.dumps({"Kind": "deny-list", "Entries": entries}, indent=2, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- whoswho: OpsLevel and a seed file

def opslevel(name: str) -> str:
    return f"""version: 1
component:
  name: {name}
  description: "{brief(name)}"
  type: service
  owner: {v(name, "owner")}
  repositories:
    - name: {ORG}/{REPO_OF[name]}
"""


def duty_sql() -> str:
    rows = ",\n".join(f"  ('{name}', '{v(name, 'owner')}')" for name in SERVICES)
    return f"""-- Loaded into the paging tool, so that a page finds the right group.
DELETE FROM duty_owner;
INSERT INTO duty_owner (program, group_handle) VALUES
{rows};
"""


def groups_sql() -> str:
    rows = ",\n".join(f"  ('{team}', '{work.replace(chr(39), chr(39) * 2)}')" for team, work in TEAMS.items())
    return f"INSERT INTO duty_group (group_handle, remit) VALUES\n{rows};\n"


# ---------------------------------------------------------------- fieldguide

def doc(title: str, body: str) -> str:
    return f"---\ntitle: {title}\nchecked: ⟪date⟫\n---\n\n# {title}\n\n{body}"


def duty_card(team: str, facts: Facts) -> str:
    mine = [name for name in SERVICES if facts[f"{name}.owner"].value == team]
    text = f"{TEAMS[team]}.\n\n"
    for name in mine:
        text += (f"## {name}\n\n{SERVICES[name]['nickname'].capitalize()}. Stewards: {group(name)}. "
                 f"Its cut-off code is `{v(name, 'error_code')}`, and it listens on socket {v(name, 'port')}.\n\n")
    return doc(f"Duty card, {team.split('-')[1].capitalize()} group", text)


def cutoff_page(facts: Facts) -> str:
    rows = "\n".join(
        f"| {name} | {limit(name, 'production', 'short')} | "
        f"{limit(name, 'staging', 'short') if len(environments(name)) == 2 else 'not run there'} | `{v(name, 'config_key')}` |"
        for name in SERVICES)
    return doc("Cut-offs", "The deployment files decide. This table is for planning.\n\n"
                           "| Program | Production | Staging | Setting |\n|---|---|---|---|\n" + rows + "\n")


def ceilings_page(facts: Facts) -> str:
    rows = []
    for name in SERVICES:
        size = v(name, "payload_limit", "short") if has(facts, name, "payload_limit") else "-"
        rate = v(name, "rate_limit", "thousands") if has(facts, name, "rate_limit") else "-"
        resends = v(name, "retries") if has(facts, name, "retries") else "-"
        rows.append(f"| {name} | {v(name, 'memory_limit', 'short')} | {v(name, 'replicas.production')} | {size} | {rate} | {resends} |")
    return doc("Ceilings", "Memory is for one instance, and instances are those in production.\n\n"
                           "| Program | Memory ceiling | Instances | Largest message | Requests per minute | Re-sends |\n"
                           "|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")


def addresses_page(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {SERVICES[name]['nickname']} | {v(name, 'port')} | {v(name, 'version')} | {v(name, 'owner')} |"
                     for name in SERVICES)
    return doc("Who answers where", "| Program | Also called | Port | Build | Stewards |\n|---|---|---|---|---|\n" + rows + "\n")


def calls_page(facts: Facts) -> str:
    arrows = []
    for name in SERVICES:
        for target in called(name, facts):
            arrows.append(f"  {name} --> {v(name, 'dependencies', 'member', target)}")
    words = "\n".join(f"- {name} reaches out to {reaches(name, facts)}." for name in SERVICES)
    rules = "\n".join(f"- {barred(name)}" for name in SERVICES if barred(name))
    return doc("Who calls whom", f"```mermaid\ngraph LR\n{chr(10).join(arrows)}\n```\n\n## In words\n\n{words}\n\n"
                                 f"## Not allowed\n\n{rules}\n")


def calls_d2(facts: Facts) -> str:
    lines = ["# Drawn for the control room wall. `d2 calls.d2 calls.svg`", "direction: right"]
    for name in SERVICES:
        lines += [f"{name} -> {v(name, 'dependencies', 'member', target)}" for target in called(name, facts)]
    return "\n".join(lines) + "\n"


def season_rules(facts: Facts) -> str:
    return doc("Rules of the season", f"""## Stopped lifts

Begin an evacuation no later than {m("platform.evacuation_start", "long")} after a lift stops with people on it, unless the drive will clearly start again.

## Wind

After a stop for wind the lift stays still until there has been a calm period of {m("platform.wind_hold", "long")}.

## Radio

Answer a radio call from a station within {m("platform.radio_reply", "long")}.

## Logbooks

Lift logbooks are kept for {m("platform.logbook_retention", "long")}. The supervisory authority may ask for any page.
""")


def visitor_note(facts: Facts) -> str:
    return doc("Questions new people ask", f"""**What is the difference between production and staging?** Staging is a copy without any lift attached.

**How fast must I pick up the radio?** Within {m("platform.radio_reply", "long")}.

**Who do I ask about the gates?** The {group("munter")}. About the app, the {group("zeppelin")}.

**Where are the numbers?** In the three pages under reference. The deployment files win if they disagree.
""")


def release_habit(facts: Facts) -> str:
    return doc("How we release", f"""Nothing is released on a Saturday or during the school holidays.

A release of the {SERVICES["bowline"]["nickname"]} needs a person standing in a station, because the logbook ({m("platform.logbook_retention", "short")} of it) has to show who watched.

The build number is raised in the program's own project file before the tag is made.
""")


def note_cutoffs(facts: Facts) -> str:
    return doc("Design note 1, two cut-offs for each program", f"""Status: agreed

Staging runs on small machines, so each program has a cut-off of its own there, longer than in production.

Examples: the {SERVICES["sheetbend"]["nickname"]} has {limit("sheetbend", "production", "long")} in production and {limit("sheetbend", "staging", "long")} in staging;
the {SERVICES["klemheist"]["nickname"]} has {limit("klemheist", "production", "long")} and {limit("klemheist", "staging", "long")}.

A document that names a cut-off says which of the two it means.
""")


def note_stops(facts: Facts) -> str:
    return doc("Design note 4, who may order a lift to stop", f"""Status: agreed

The visitors' app must never be able to move or stop a lift. bowline must not be called from {m("bowline.forbidden_caller")}.
The same holds for the patrol's record: klemheist must not be called from {m("klemheist.forbidden_caller")}.
""")


def note_gates(facts: Facts) -> str:
    return doc("Design note 7, gates open when in doubt", f"""Status: agreed

{SERVICES["munter"]["quirk"]} The {SERVICES["munter"]["nickname"]} is given {limit("munter", "production", "long")} in production before it gives up.

Messages to visitors are sent by the program that knows why. sheepshank must not be called from {m("sheepshank.forbidden_caller")}, because a stop
order must not wait on a telephone company.
""")


def postmortem_fog(facts: Facts) -> str:
    return doc("Looking at the fog day, 2 February", f"""The mast at the col iced over and reported calm for an hour. The {SERVICES["sheetbend"]["nickname"]} saw nothing wrong:
every reading arrived within its production cut-off of {limit("sheetbend", "production", "long")}. The operator at the top station saw the chairs swinging and stopped the lift by hand.

The lift restarted after a calm period of {m("platform.wind_hold", "long")}. No one was hurt.

Action: a reading that does not change for ten minutes is now treated as suspect.
""")


def postmortem_queue(facts: Facts) -> str:
    return doc("Looking at the queue at the valley gates, 28 December", f"""Gates stood shut for most of a minute each. The log was full of `{v("munter", "error_code")}` because one card printer
jammed and the pass records were slow. The {SERVICES["turkshead"]["nickname"]} was innocent; it had not run.

The gates had a cut-off of {limit("munter", "production", "long")} and {v("munter", "replicas.production")} instances, which was enough once the slow one was switched to free passage.
""")


def postmortem_water(facts: Facts) -> str:
    return doc("Looking at the empty pond, 9 January", f"""`{SERVICES["prusik"]["second_error"][0]}` appeared for every run after midnight. The level sensor was right: a valve to the
village supply had been left open. The {SERVICES["prusik"]["nickname"]} waited its full {limit("prusik", "production", "long")} for each gun and refused the rest.

Action: the night crew look at the pond before the first run.
""")


def repo_readme(repo: str, facts: Facts) -> str:
    listed = "\n".join(f"- `{name}`: {brief(name)}" for name in REPOS.get(repo, []))
    words = {
        "ropeway": "Programs of the lift stations. They run under NixOS; `flake.nix` has both environments.",
        "snowfield": "Snow and slopes. Settings live in Salt pillar, one folder for each environment.",
        "gatehouse": "Passes, gates and takings. The infrastructure is a CDK application under `infra/`.",
        "guestside": "The visitors' app, the hire counter and messages. Pulumi stacks are under `pulumi/`.",
        "hillhosts": "The edge proxy and the lists of which program may call which.",
        "whoswho": "The catalogue: one OpsLevel file for each program, and the seed of the paging tool.",
    }
    return f"# {repo}\n\n{words[repo]}\n\n{listed}\n".rstrip() + "\n"


# ---------------------------------------------------------------- putting it together

def templates(facts: Facts) -> dict[str, str]:
    files: dict[str, str] = {}
    for repo in ("ropeway", "snowfield", "gatehouse", "guestside", "hillhosts", "whoswho"):
        files[f"{repo}/README.md"] = repo_readme(repo, facts)

    files["ropeway/flake.nix"] = FLAKE
    for environment in ENVIRONMENTS:
        files[f"ropeway/nix/environments/{environment}.nix"] = nix_environment(environment, facts)
    for name in REPOS["ropeway"]:
        files[f"ropeway/nix/modules/{name}.nix"] = nix_module(name, facts)
        files[f"ropeway/src/{name}/README.md"] = ropeway_readme(name, facts)
        files[f"ropeway/docs/{name}-at-the-station.md"] = ropeway_runbook(name, facts)
        if is_api(name):
            files[f"ropeway/src/{name}/CMakeLists.txt"] = cmake(name)
            files[f"ropeway/src/{name}/main.cpp"] = cpp_main(name, facts)
            files[f"ropeway/src/{name}/faults.hpp"] = cpp_faults(name)
            files[f"ropeway/http/{name}.http"] = http_file(name, facts)
        else:
            files[f"ropeway/src/{name}/{name}.app.src"] = erlang_app(name)
            files[f"ropeway/src/{name}/{name}_sampler.erl"] = erlang_sampler(name, facts)
            files[f"ropeway/src/{name}/{name}_health.erl"] = erlang_health(name)
            files[f"ropeway/src/{name}/{name}_faults.erl"] = erlang_faults(name)

    files["snowfield/salt/pillar/top.sls"] = PILLAR_TOP
    for name in REPOS["snowfield"]:
        for environment in ENVIRONMENTS:
            files[f"snowfield/salt/pillar/{environment}/{name}.sls"] = pillar(name, environment, facts)
        files[f"snowfield/{name}/README.md"] = snow_readme(name, facts)
        files[f"snowfield/{name}/night-notes.md"] = snow_notes(name, facts)
        if is_api(name):
            files[f"snowfield/{name}/{pascal(name)}.fsproj"] = fsproj(name)
            files[f"snowfield/{name}/Program.fs"] = fsharp_program(name, facts)
            files[f"snowfield/{name}/Faults.fs"] = fsharp_faults(name)
            files[f"snowfield/{name}/{name}.wadl"] = wadl(name, facts)
        else:
            files[f"snowfield/{name}/bin/{name}.pl"] = perl_script(name, facts)
            files[f"snowfield/{name}/lib/{pascal(name)}/Faults.pm"] = perl_faults(name)
            files[f"snowfield/{name}/lib/{pascal(name)}/Version.pm"] = perl_version(name)

    files["gatehouse/infra/bin/app.ts"] = CDK_APP
    for environment in ENVIRONMENTS:
        files[f"gatehouse/infra/config/{environment}.ts"] = cdk_config(environment, facts)
    for name in REPOS["gatehouse"]:
        base = f"gatehouse/services/{name}"
        files[f"gatehouse/infra/lib/{name}-stack.ts"] = cdk_stack(name, facts)
        files[f"{base}/build.gradle"] = gradle(name)
        files[f"{base}/src/main/groovy/Application.groovy"] = groovy_app(name, facts)
        files[f"{base}/src/main/groovy/Faults.groovy"] = groovy_faults(name)
        files[f"{base}/README.md"] = gate_readme(name, facts)
        files[f"{base}/RUNBOOK.md"] = gate_runbook(name, facts)
        if is_api(name):
            files[f"gatehouse/model/{name}.smithy"] = smithy(name, facts)

    files["guestside/pulumi/Pulumi.yaml"] = PULUMI_PROJECT
    files["guestside/pulumi/index.ts"] = PULUMI_INDEX
    files["guestside/pulumi/web-program.ts"] = PULUMI_HELPER
    for environment in ENVIRONMENTS:
        files[f"guestside/pulumi/Pulumi.{environment}.yaml"] = pulumi_stack(environment, facts)
    for name in REPOS["guestside"]:
        files[f"guestside/{name}/README.md"] = guest_readme(name, facts)
        files[f"guestside/{name}/on-call.md"] = guest_on_call(name, facts)
        files.update(bru_files(name, facts))
    files["guestside/zeppelin/pubspec.yaml"] = pubspec("zeppelin")
    files["guestside/zeppelin/lib/server.dart"] = dart_server("zeppelin", facts)
    files["guestside/zeppelin/lib/faults.dart"] = dart_faults("zeppelin")
    files["guestside/constrictor/project.clj"] = lein("constrictor")
    files["guestside/constrictor/src/constrictor/core.clj"] = clj_core("constrictor", facts)
    files["guestside/constrictor/src/constrictor/faults.clj"] = clj_faults("constrictor")
    files["guestside/sheepshank/Package.swift"] = swift_package("sheepshank")
    files["guestside/sheepshank/Sources/sheepshank/routes.swift"] = swift_routes("sheepshank", facts)
    files["guestside/sheepshank/Sources/sheepshank/Faults.swift"] = swift_faults("sheepshank")
    files["guestside/sheepshank/Sources/sheepshank/Version.swift"] = swift_version("sheepshank")

    files["hillhosts/envoy/edge.yaml"] = envoy()
    files["hillhosts/consul/allowed-calls.json"] = allowed_calls(facts)
    files["hillhosts/consul/denied-calls.json"] = denied_calls()

    for name in SERVICES:
        files[f"whoswho/components/{name}/opslevel.yml"] = opslevel(name)
    files["whoswho/seed/duty_owners.sql"] = duty_sql()
    files["whoswho/seed/duty_groups.sql"] = groups_sql()

    pages = {
        "reference/cutoffs.md": cutoff_page(facts),
        "reference/ceilings.md": ceilings_page(facts),
        "reference/who-answers-where.md": addresses_page(facts),
        "map/who-calls-whom.md": calls_page(facts),
        "rules/season.md": season_rules(facts),
        "how-we-work/releasing.md": release_habit(facts),
        "how-we-work/new-people.md": visitor_note(facts),
        "design-notes/001-two-cutoffs.md": note_cutoffs(facts),
        "design-notes/004-stopping-lifts.md": note_stops(facts),
        "design-notes/007-gates-in-doubt.md": note_gates(facts),
        "postmortems/fog-at-the-col.md": postmortem_fog(facts),
        "postmortems/queue-at-the-gates.md": postmortem_queue(facts),
        "postmortems/empty-pond.md": postmortem_water(facts),
    }
    for team in TEAMS:
        pages[f"duty/{team.split('-')[1]}.md"] = duty_card(team, facts)
    for path, text in pages.items():
        files[f"fieldguide/{path}"] = text
    files["fieldguide/map/calls.d2"] = calls_d2(facts)
    files["fieldguide/README.md"] = ("# Field guide\n\nShared pages: `reference/` for numbers, `map/` for who calls whom, `duty/` for each group,\n"
                                     "`rules/` for the season, `design-notes/` and `postmortems/` for the past.\n")
    return files
