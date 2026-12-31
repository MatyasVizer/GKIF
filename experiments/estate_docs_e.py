"""Layout and documents of the fifth estate. See ``estate_data_e.py``.

Written as the software group of a machine hire firm might work: programs run as Nomad jobs and find each
other through Consul, only the public pages run on Cloud Run; settings are files read by the program (YAML
for Ruby, Elixir's own config, INI for Python, JSON for Node); one Kong file limits the clients; each
service carries a Datadog service definition that names its team; and the shared guide has a how-to page
for every alert. ``templates`` has the same contract as the one in ``estate_gen.py``.
"""

from __future__ import annotations

import json
import re

from experiments.estate_data_e import COMPANY, ORG, REGISTRY, REPOS, SERVICES, TEAMS
from experiments.estate_gen import Fact, m, to_yaml

Facts = dict[str, Fact]
REPO_OF = {name: repo for repo, names in REPOS.items() for name in names}
ENVIRONMENTS = ("production", "staging")
ROLES = ("create", "read", "cancel")
LANGUAGES = {"hire-core": "ruby", "depot-ops": "elixir", "accounts": "python", "web-counter": "nodejs"}


# ---------------------------------------------------------------- helpers

def v(name: str, suffix: str, form: str = "plain", argument: str | None = None) -> str:
    return m(f"{name}.{suffix}", form, argument)


def has(facts: Facts, name: str, suffix: str) -> bool:
    fact = facts.get(f"{name}.{suffix}")
    return fact is not None and fact.value is not None


def is_api(name: str) -> bool:
    return "create" in SERVICES[name]


def in_staging(name: str) -> bool:
    return SERVICES[name]["timeout"][1] is not None


def called(name: str, facts: Facts) -> list[str]:
    return list(facts[f"{name}.dependencies"].value) if has(facts, name, "dependencies") else []


def snake(name: str) -> str:
    return name.replace("-", "_")


def camel(name: str) -> str:
    return "".join(part.capitalize() for part in re.split(r"[-_ ]", name))


def fields(message: str) -> list[str]:
    return re.findall(r"\{(\w+)\}", message)


def article(noun: str) -> str:
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def operations(name: str, facts: Facts) -> list[tuple[str, str, str]]:
    """Role, HTTP method and path (without marker) of every request a service answers."""
    return [(role, *str(facts[f"{name}.endpoint.{role}"].value).split(" "))
            for role in ROLES if has(facts, name, f"endpoint.{role}")]


def address(name: str, target: str) -> str:
    return f"http://{v(name, 'dependencies', 'member', target)}.service.consul:{v(target, 'port')}"


def team(name: str) -> str:
    return v(name, "owner", "engineering")


def folder(name: str) -> str:
    repo = REPO_OF[name]
    return {"hire-core": f"hire-core/services/{name}", "depot-ops": f"depot-ops/apps/{snake(name)}",
            "accounts": f"accounts/{name}", "web-counter": "web-counter"}[repo]


def yaml(value: object, comment: str = "") -> str:
    return (f"# {comment}\n" if comment else "") + "\n".join(to_yaml(value)) + "\n"


# ---------------------------------------------------------------- deployment

def nomad_job(name: str) -> str:
    """One job file for both environments; the number of instances is the only thing that differs."""
    staging = "\n    staging    = 1" if in_staging(name) else ""
    check = '''
      check {
        type     = "http"
        path     = "/up"
        interval = "15s"
        timeout  = "2s"
      }''' if is_api(name) else '''
      check {
        type     = "tcp"
        interval = "15s"
        timeout  = "2s"
      }'''
    return f'''variable "environment" {{
  type        = string
  description = "{'production or staging' if in_staging(name) else 'production, there is no other'}"
}}

locals {{
  instances = {{
    production = {v(name, "replicas.production")}{staging}
  }}
}}

job "{name}" {{
  datacenters = ["head-office"]
  type        = "service"

  group "{name}" {{
    count = local.instances[var.environment]

    network {{
      port "main" {{
        static = {v(name, "port")}
      }}
    }}

    service {{
      name = "{name}"
      port = "main"
{check[1:]}
    }}

    task "{name}" {{
      driver = "docker"

      config {{
        image = "{REGISTRY}/{name}:{v(name, "version")}"
        ports = ["main"]
      }}

      env {{
        {'MIX_ENV' if REPO_OF[name] == 'depot-ops' else 'APP_ENV'} = var.environment
      }}

      resources {{
        cpu    = 400
        memory = {v(name, "memory_limit")}
      }}
    }}
  }}
}}
'''


def cloud_run(name: str, environment: str) -> str:
    count = f'"{v(name, "replicas.production") if environment == "production" else 1}"'
    return yaml({
        "apiVersion": "serving.knative.dev/v1", "kind": "Service",
        "metadata": {"name": name if environment == "production" else f"{name}-staging",
                     "labels": {"environment": environment}},
        "spec": {"template": {
            "metadata": {"annotations": {"autoscaling.knative.dev/minScale": count,
                                         "autoscaling.knative.dev/maxScale": count}},
            "spec": {"containers": [{
                "image": f"{REGISTRY}/{name}:{v(name, 'version')}",
                "ports": [{"containerPort": v(name, "port")}],
                "env": [{"name": "NODE_ENV", "value": environment}],
                "resources": {"limits": {"cpu": '"1"', "memory": v(name, "memory_limit", "mebi")}}}]}}}},
        "Applied with gcloud run services replace")


def datadog(name: str) -> str:
    return yaml({
        "schema-version": "v2.2", "dd-service": name, "team": v(name, "owner"), "application": REPO_OF[name],
        "description": SERVICES[name]["about"], "type": "web" if is_api(name) else "worker",
        "languages": [LANGUAGES[REPO_OF[name]]],
        "contacts": [{"type": "email", "contact": f"{v(name, 'owner')}@{ORG}.example"}],
        "links": [{"name": "What to do when it alerts", "type": "runbook",
                   "url": f"https://guide.{ORG}.example/how-to/alerts/{alert_page(name)}"}]})


def kong() -> str:
    services = []
    for name in filter(is_api, SERVICES):
        plugins = []
        if "rate" in SERVICES[name]:
            plugins.append({"name": "rate-limiting", "config": {
                "minute": v(name, "rate_limit"), "limit_by": "consumer", "policy": "local"}})
        plugins.append({"name": "request-size-limiting", "config": {
            "allowed_payload_size": v(name, "payload_limit"), "size_unit": "megabytes"}})
        services.append({"name": name, "url": f"http://{name}.service.consul:{v(name, 'port')}",
                         "routes": [{"name": f"{name}-all", "paths": [f"/{name}"]}], "plugins": plugins})
    return yaml({"_format_version": '"3.0"', "services": services}, "Loaded by Kong at its start. There is no database.")


# ---------------------------------------------------------------- settings read by the programs

def ruby_settings(name: str, environment: str, facts: Facts) -> str:
    values: dict[str, object] = {"port": v(name, "port"), v(name, "config_key"): v(name, f"timeout.{environment}")}
    if has(facts, name, "retries"):
        values["retries"] = v(name, "retries")
    values["log_level"] = "info" if environment == "production" else "debug"
    if called(name, facts):
        values["services"] = {snake(target): address(name, target) for target in called(name, facts)}
    return yaml(values, f"{name}, {environment}")


def elixir_settings(environment: str, facts: Facts) -> str:
    parts = ["import Config\n", f"config :logger, level: :{'info' if environment == 'production' else 'debug'}\n"]
    for name in REPOS["depot-ops"]:
        if environment == "staging" and not in_staging(name):
            continue
        rows = [f"port: {v(name, 'port')}", f"{v(name, 'config_key')}: :timer.seconds({v(name, f'timeout.{environment}')})",
                f"retries: {v(name, 'retries')}"]
        rows += [f'{snake(target)}_url: "{address(name, target)}"' for target in called(name, facts)]
        parts.append(f"config :{snake(name)},\n" + ",\n".join(f"  {row}" for row in rows) + "\n")
    return "\n".join(parts)


def ini_settings(name: str, environment: str, facts: Facts) -> str:
    rows = [f"[{name}]", f"port = {v(name, 'port')}", f"{v(name, 'config_key')} = {v(name, f'timeout.{environment}')}"]
    if has(facts, name, "retries"):
        rows.append(f"retries = {v(name, 'retries')}")
    if called(name, facts):
        rows += ["", "[upstreams]"] + [f"{target} = {address(name, target)}" for target in called(name, facts)]
    return "\n".join(rows + ["", "[logging]", f"level = {'INFO' if environment == 'production' else 'DEBUG'}"]) + "\n"


def node_settings(name: str, environment: str, facts: Facts) -> str:
    return json.dumps({
        "port": m(f"{name}.port", number=True),
        "backend": {"⟪key⟫": m(f"{name}.timeout.{environment}", number=True), "retries": m(f"{name}.retries", number=True)},
        "services": {camel(target)[0].lower() + camel(target)[1:]: address(name, target) for target in called(name, facts)},
    }, indent=2, ensure_ascii=False).replace("⟪key⟫", v(name, "config_key")) + "\n"


# ---------------------------------------------------------------- API descriptions

VERBS = {"create": "Create", "read": "Fetch", "cancel": "End"}


def openapi(name: str, facts: Facts) -> str:
    noun = SERVICES[name]["noun"]
    paths: dict[str, dict] = {}
    grouped: dict[str, list[tuple[str, str]]] = {}
    for role, method, path in operations(name, facts):
        grouped.setdefault(path, []).append((role, method))
    for path, entries in grouped.items():
        # Requests on one path share a line, and each is recorded as stated there.
        key = v(name, f"endpoint.{entries[0][0]}", "path") + "".join(
            v(name, f"endpoint.{role}", "noted", "path") for role, _ in entries[1:])
        item: dict[str, object] = {}
        if fields(path):
            item["parameters"] = [{"in": "path", "name": field, "required": "true", "schema": {"type": "string"}}
                                  for field in fields(path)]
        for role, method in entries:
            good = {"create": '"201"', "read": '"200"', "cancel": '"202"'}[role]
            item[method.lower()] = {
                "summary": f"{VERBS[role]} {article(noun)}", "operationId": f"{VERBS[role].lower()}{camel(noun)}",
                "responses": {good: {"description": "OK"},
                              '"504"': {"description": f"Gave up, the problem type is {v(name, 'error_code')}"}}}
        paths[key] = item
    return yaml({"openapi": "3.0.3",
                 "info": {"title": f"{SERVICES[name]['nickname'].capitalize()} API", "version": v(name, "version"),
                          "contact": {"name": team(name)}},
                 "servers": [{"url": f"http://{name}.service.consul:{v(name, 'port')}"}], "paths": paths})


def blueprint(name: str, facts: Facts) -> str:
    """API Blueprint, which the bookkeeping side has used since its first program."""
    noun = SERVICES[name]["noun"]
    parts = [f"FORMAT: 1A\nHOST: http://{name}.service.consul:{v(name, 'port')}\n\n# {name}\n\n{SERVICES[name]['about']}\n",
             f"# Group {noun.capitalize()}s\n"]
    for role, method, path in operations(name, facts):
        text = f"## {VERBS[role]} {article(noun)} [{v(name, f'endpoint.{role}')}]\n"
        if fields(path):
            text += "\n+ Parameters\n" + "".join(f"    + {field} (string, required)\n" for field in fields(path))
        if role == "create":
            text += '\n+ Request (application/json)\n\n        {"remark": "by hand"}\n'
        status = {"create": 201, "read": 200, "cancel": 202}[role]
        text += (f'\n+ Response {status} (application/json)\n\n        {{"state": "ok"}}\n'
                 f'\n+ Response 504 (application/problem+json)\n\n        {{"type": "{v(name, "error_code")}"}}\n')
        parts.append(text)
    return "\n".join(parts)


# ---------------------------------------------------------------- code

def ruby_version(name: str) -> str:
    return f'module {camel(name)}\n  VERSION = "{v(name, "version")}"\nend\n'


def ruby_app(name: str, facts: Facts) -> str:
    data = SERVICES[name]

    def problem(function: str, code: str, message: str) -> str:
        shown = re.sub(r"\{(\w+)\}", r"#{\1}", message)
        return (f'  def self.{function}({", ".join(f"{field}:" for field in fields(message))})\n'
                f'    Problem.new("{code}: {shown}")\n  end\n')

    handlers = "\n".join(f'    {method.lower()} "{v(name, f"endpoint.{role}", "colon_path")}" do\n      halt {status}\n    end\n'
                         for role, method, _ in operations(name, facts)
                         for status in [{"create": 201, "read": 200, "cancel": 202}[role]])
    unit = " / 1000.0" if data.get("timeout_unit") == "ms" else ""
    retries = '  RETRIES = SETTINGS.fetch("retries")\n' if has(facts, name, "retries") else ""
    return f'''require "sinatra/base"
require "yaml"
require_relative "version"

# {data["about"]}
module {camel(name)}
  SETTINGS = YAML.load_file("config/#{{ENV.fetch("APP_ENV")}}.yml")
  TIME_LIMIT = SETTINGS.fetch("{v(name, "config_key")}"){unit}
{retries}
  Problem = Class.new(StandardError)

{problem("too_late", v(name, "error_code"), data["timeout_error"])}
{problem("refused", data["second_error"][0], data["second_error"][1])}
  class App < Sinatra::Base
    set :port, SETTINGS.fetch("port")

{handlers}
    get "/up" do
      VERSION
    end
  end
end
'''


def mix_exs(name: str) -> str:
    return f'''defmodule {camel(name)}.MixProject do
  use Mix.Project

  def project do
    [
      app: :{snake(name)},
      version: "{v(name, "version")}",
      build_path: "../../_build",
      config_path: "../../config/config.exs",
      deps_path: "../../deps",
      lockfile: "../../mix.lock",
      elixir: "~> 1.17",
      deps: deps()
    ]
  end

  def application do
    [extra_applications: [:logger], mod: {{{camel(name)}.Application, []}}]
  end

  defp deps do
    [{{:bandit, "~> 1.5"}}, {{:plug, "~> 1.16"}}, {{:req, "~> 0.5"}}]
  end
end
'''


def elixir_module(name: str, facts: Facts) -> str:
    data = SERVICES[name]

    def problem(function: str, code: str, message: str) -> str:
        shown = re.sub(r"\{(\w+)\}", r"#{\1}", message)
        return f'  def {function}({", ".join(fields(message))}) do\n    {{:error, "{code}: {shown}"}}\n  end\n'

    if is_api(name):
        routes = "".join(f'  {method.lower()} "{v(name, f"endpoint.{role}", "colon_path")}", do: send_resp(conn, {status}, "")\n'
                         for role, method, _ in operations(name, facts)
                         for status in [{"create": 201, "read": 200, "cancel": 202}[role]])
        body = f'''  use Plug.Router

  plug :match
  plug :dispatch

{routes}  get "/up", do: send_resp(conn, 200, "")
'''
    else:
        body = '''  use GenServer

  def start_link(_), do: GenServer.start_link(__MODULE__, nil, name: __MODULE__)

  @impl true
  def init(state), do: {:ok, state, {:continue, :next_batch}}

  @impl true
  def handle_continue(:next_batch, state), do: {:noreply, state, time_limit()}

  @impl true
  def handle_info(:timeout, state), do: {:noreply, state, {:continue, :next_batch}}
'''
    return f'''defmodule {camel(name)} do
  @moduledoc """
  {data["about"]}
  """

{body}
  def time_limit, do: Application.fetch_env!(:{snake(name)}, :{v(name, "config_key")})
  def retries, do: Application.fetch_env!(:{snake(name)}, :retries)

{problem("too_late", v(name, "error_code"), data["timeout_error"])}
{problem("refused", data["second_error"][0], data["second_error"][1])}end
'''


def python_init(name: str) -> str:
    return f'"""{SERVICES[name]["about"]}"""\n\n__version__ = "{v(name, "version")}"\n'


def python_app(name: str, facts: Facts) -> str:
    data = SERVICES[name]

    def problem(function: str, code: str, message: str) -> str:
        return f'def {function}({", ".join(fields(message))}):\n    return Problem(f"{code}: {message}")\n'

    grouped: dict[str, list[tuple[str, str]]] = {}
    for role, method, path in operations(name, facts):
        grouped.setdefault(path, []).append((role, method))
    routes, handlers = "", []
    for entries in grouped.values():
        # Requests on one path share a line, and each is recorded as stated there.
        first = entries[0][0]
        noted = "".join(v(name, f"endpoint.{role}", "noted", "path") for role, _ in entries[1:])
        suffix = {"create": "collection", "read": "entry"}[first]
        routes += f'app.add_route("{v(name, f"endpoint.{first}", "path")}{noted}", Entry(), suffix="{suffix}")\n'
        handlers += [f"    def on_{method.lower()}_{suffix}(self, request, response, **names):\n"
                     f"        response.media = {{\"state\": \"ok\"}}\n" for _, method in entries]
    methods = "\n".join(handlers)
    web = f"\n\nclass Entry:\n{methods}\n\napp = falcon.App()\n{routes}" if is_api(name) else ""
    retries = f'RETRIES = settings.getint("{name}", "retries")\n' if has(facts, name, "retries") else ""
    return f'''import configparser
import os
{"" if not is_api(name) else chr(10) + "import falcon" + chr(10)}
settings = configparser.ConfigParser()
settings.read(f"settings/{{os.environ['APP_ENV']}}.ini")
TIME_LIMIT = settings.getint("{name}", "{v(name, "config_key")}")
{retries}

class Problem(Exception):
    pass


{problem("too_late", v(name, "error_code"), data["timeout_error"])}

{problem("refused", data["second_error"][0], data["second_error"][1])}{web}'''


def package_json(name: str) -> str:
    return json.dumps({"name": f"@{ORG}/{name}", "version": v(name, "version"), "private": True, "type": "module",
                       "scripts": {"start": "node src/server.js"},
                       "dependencies": {"config": "^3.3.12", "express": "^4.21.0"}}, indent=2, ensure_ascii=False) + "\n"


def node_server(name: str, facts: Facts) -> str:
    data = SERVICES[name]

    def problem(function: str, code: str, message: str) -> str:
        shown = re.sub(r"\{(\w+)\}", r"${\1}", message)
        return f"export const {function} = ({', '.join(fields(message))}) =>\n  new Error(`{code}: {shown}`);\n"

    routes = "".join(f"app.{method.lower()}('{v(name, f'endpoint.{role}', 'colon_path')}', (req, res) => res.sendStatus({status}));\n"
                     for role, method, _ in operations(name, facts)
                     for status in [{"create": 201, "read": 200, "cancel": 202}[role]])
    return f'''import config from 'config';
import express from 'express';

// {data["about"]}

export const timeLimit = config.get('backend.{v(name, "config_key")}') * 1000;
export const retries = config.get('backend.retries');

{problem("tooLate", v(name, "error_code"), data["timeout_error"])}
{problem("refused", data["second_error"][0], data["second_error"][1])}
const app = express();
{routes}app.get('/up', (req, res) => res.send('up'));
app.listen(config.get('port'));
'''


# ---------------------------------------------------------------- sentences

def calls_made(name: str, facts: Facts) -> str:
    """What a service calls, in the words of its repository."""
    if not called(name, facts):
        return f"{name} stands at the end of the line. It asks nothing of any other service."
    names = v(name, "dependencies", "list")
    return {"hire-core": f"To do its work {name} depends on {names}.", "depot-ops": f"{name} calls {names}.",
            "accounts": f"Upstreams of {name}: {names}.", "web-counter": f"To fill a page, {name} needs {names}."}[REPO_OF[name]]


def barred(name: str) -> str:
    caller = SERVICES[name]["forbidden_caller"]
    return f"{name} must never be called by {v(name, 'forbidden_caller')}." if caller else ""


def after_failure(name: str, facts: Facts) -> str:
    """What happens after a failed call, with the reason that fits the present number."""
    if not has(facts, name, "retries"):
        return ""
    if REPO_OF[name] == "accounts":
        text = f"Retries of {name} after a failed call: {v(name, 'retries')}."
    elif REPO_OF[name] == "depot-ops":
        text = f"If an answer does not come, {name} {v(name, 'retries', 'again_clause')}."
    else:
        text = f"When a call fails, {name} {v(name, 'retries', 'retry_clause')} and then reports the failure."
    return f"{text} {SERVICES[name]['no_retry']}" if facts[f"{name}.retries"].value == 0 else text


def patience(name: str, form: str = "long") -> str:
    if in_staging(name):
        return (f"The time limit of {name} is {v(name, 'timeout.production', form)} in production and "
                f"{v(name, 'timeout.staging', form)} in staging.")
    return f"The time limit of {name} is {v(name, 'timeout.production', form)} in production, and it does not run anywhere else."


# ---------------------------------------------------------------- READMEs

def hire_core_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    noun = data["noun"]
    purpose = {"create": f"make {article(noun)}", "read": f"get {article(noun)}", "cancel": "end the hire"}
    rows = "\n".join(f"* To {purpose[role]}, send `{v(name, f'endpoint.{role}')}`" for role, _, _ in operations(name, facts))
    return f"""# {name}

> {data["about"]}

{team(name)} owns {name}. Live version: {v(name, "version")}.

## Ask it something

It answers on port {v(name, "port")}.

{rows}

The description for machines is `openapi.yaml`.

## Who it leans on

{calls_made(name, facts)} {after_failure(name, facts)}

{barred(name)}

## Settings

`config/production.yml` and `config/staging.yml`. The one people look for is `{v(name, "config_key")}`. {patience(name)}

## Worth knowing

{data["note"]}
"""


def depot_ops_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    if is_api(name):
        words = {"create": "a new {}", "read": "a look at one {}", "cancel": "the end of a {}"}
        talk = f"It listens on port {v(name, 'port')}. JSON only, and no login inside the depot network.\n\n"
        talk += "\n".join(f"    {v(name, f'endpoint.{role}')}    # {words[role].format(data['noun'])}"
                          for role, _, _ in operations(name, facts))
    else:
        talk = f"Nobody talks to {name}. Port {v(name, 'port')} is open for the health check of Nomad and for nothing else."
    return f"""# {data["nickname"].capitalize()}

`{name}`, version {v(name, "version")}, maintained by {team(name)}

{data["about"]}

**Talking to it.** {talk}

**Its own calls.** {calls_made(name, facts)} {after_failure(name, facts)}

{f"**Closed door.** {barred(name)}" if barred(name) else ""}

**Time.** {patience(name)} The setting is `{v(name, "config_key")}`, in the umbrella's `config/` folder.

**From experience.** {data["note"]}
"""


def accounts_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    rows = [("Team", v(name, "owner")), ("Version", v(name, "version")), ("Port", v(name, "port"))]
    rows += [({"create": "New entry", "read": "One entry", "cancel": "Withdrawal"}[role], f"`{v(name, f'endpoint.{role}')}`")
             for role, _, _ in operations(name, facts)]
    rows += [("Time limit, production", v(name, "timeout.production", "short"))]
    if in_staging(name):
        rows.append(("Time limit, staging", v(name, "timeout.staging", "short")))
    rows.append(("Setting for the time limit", f"`{v(name, 'config_key')}`"))
    table = "\n".join(f"| {label} | {value} |" for label, value in rows)
    return f"""{name}
{"=" * len(name)}

{data["about"]}

| Data sheet | {name} |
|:--|:--|
{table}

Links to others
---------------

{calls_made(name, facts)} {barred(name)}

{after_failure(name, facts)}

Remarks
-------

{data["note"]}
"""


def web_readme(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    does = {"create": "is sent by the form \"I want this one\"", "read": "fills the page \"My enquiry\"",
            "cancel": "belongs to the button \"Never mind\""}
    rows = "\n".join(f"- `{v(name, f'endpoint.{role}')}` {does[role]}" for role, _, _ in operations(name, facts))
    return f"""# Web counter

{data["about"]}

This is version {v(name, "version")} of web-counter. {team(name)} looks after it, and depots who want a text changed write to the editors.

## Start it on your own machine

```sh
npm install
NODE_ENV=staging npm start
```

Then open port {v(name, "port")}. The settings of both environments are in `config/`.

## Behind the pages

{calls_made(name, facts)} {after_failure(name, facts)}

{patience(name)} After that the page is sent with the gaps left open. `{v(name, "config_key")}` holds the number.

## Requests of the browser

{rows}

## Where it runs

On Cloud Run, unlike all our other programs, so that a rush of visitors in spring stays outside the head office. The files are in `run/`.

{data["note"]}
"""


REPO_READMES = {
    "hire-core/README.md": """# hire-core

The three Ruby programs without which no machine leaves a yard.

- [hire-desk](services/hire-desk/README.md) for the contracts
- [machine-register](services/machine-register/README.md) for the machines
- [price-list](services/price-list/README.md) for the money

Each folder is complete: code, settings, API description and Nomad job. `nomad job run -var environment=staging hire-desk.nomad.hcl` puts one of them on staging.
""",
    "depot-ops/README.md": """# depot-ops

An Elixir umbrella with everything the depots use. The programs are in `apps/`, their settings are together in `config/`, one file for each environment.

`mix test` in this folder tests all of them. They are released one at a time.
""",
    "accounts/README.md": """accounts
========

Python programs for the bookkeeping side. They share a repository and nothing else. Do not add a common library, we have had one.

Requests are described in `api.apib` files, in API Blueprint.
""",
}


# ---------------------------------------------------------------- api-gateway

def gateway_readme(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'rate_limit') if has(facts, name, 'rate_limit') else 'unlimited'} | "
                     f"{v(name, 'payload_limit', 'short')} |" for name in SERVICES if is_api(name))
    return f"""# api-gateway

Kong, without a database. Everything from outside the head office passes through it: tablets, partners and the public pages. The services talk to each other directly.

## What a client may do

| Service | Requests per minute | Body at most |
|:--|--:|--:|
{rows}

A client is a key, not an address. Whoever goes over the limit gets a 429 and can go on in the next minute.

## Changing something

Edit `kong/kong.yml`, let a colleague read it, and merge. Kong is started anew with the new file, one machine after the other.
"""


GATEWAY_CHECK = """#!/bin/sh
# Run before every merge.
set -eu
docker run --rm -v "$PWD/kong:/kong" kong:3.8 kong config parse /kong/kong.yml
"""


# ---------------------------------------------------------------- tech-guide: how-to

STAMP = "\n<sub>Last read through on ⟪date⟫</sub>\n"


def alert_page(name: str) -> str:
    return SERVICES[name]["error_code"].replace("_", "-")


def alert(name: str, facts: Facts) -> str:
    data = SERVICES[name]
    where = {"hire-core": f"`{folder(name)}/config/production.yml`", "depot-ops": "`depot-ops/config/production.exs`",
             "accounts": f"`{folder(name)}/settings/production.ini`", "web-counter": "`web-counter/config/production.json`"}
    behind = (f"See whether the services that {name} asks are well. A slow one of them looks exactly like this." if called(name, facts)
              else f"{name} asks nobody, so the reason is at home.")
    return f"""# Alert: {v(name, "error_code")}

## In one sentence

{name} gave up on a piece of work because its time was over.

## Do this

1. {behind}
2. {data["remedy"]}
3. Still going after a quarter of the night? Wake the team. {name} belongs to {team(name)}.

## Do not do this

Do not raise `{v(name, "config_key")}` in {where[REPO_OF[name]]} to make the alert go away.

## Numbers for comparison

- {patience(name)}
- Instances of {name} in production: {v(name, "replicas.production")}
- Memory of {name}, for each instance: {v(name, "memory_limit", "short")}

## Not to be confused with

`{data["second_error"][0]}` comes from {name} too, but it only means no. Somebody asked for a thing that cannot be done.
""" + STAMP


def on_call(facts: Facts) -> str:
    return f"""# How to be on call

You carry the telephone from Wednesday to Wednesday.

**Before.** At the handover the old and the new person overlap by {v("platform", "handover_overlap", "long")}. Go through the open alerts together, not through the closed ones.

**During.** Every alert has a page in `alerts/`, named after its code. Follow it from the top. If it is wrong, correct it the next morning, while you are still cross.

**After.** Write down what woke you. Two lines are enough.
""" + STAMP


def release(facts: Facts) -> str:
    return f"""# How to release

1. Change the version where the program keeps it (`version.rb`, `mix.exs`, `__init__.py` or `package.json`) and in the deployment file.
2. Bring the README and this guide up to date in the same week.
3. Deploy to staging and ask a depot to try it. machine-pulse and credit-watch have no staging, so read the change twice.
4. Deploy to production in the morning, never after lunch.

Anyone may roll back a release within {v("platform", "rollback_window", "long")}. Later than that, ask the team first, because customers will have signed things.
""" + STAMP


def restore(facts: Facts) -> str:
    return f"""# How to restore a database

Backups are kept for {v("platform", "backup_retention", "long")}. What is older is gone, also for the tax office, which has its own copy.

- Restore into an empty database beside the live one.
- Compare the newest contract in both with the paper copy at a depot.
- Only then point the service to the restored one.

We practise this in January, when the building sites are frozen.
""" + STAMP


def tablet(facts: Facts) -> str:
    return f"""# How to set up a depot tablet

1. Charge it. They come out of the drawer empty.
2. Sign in with the account of the depot, not with your own.
3. Open the yard board and stick the paper label with the depot's name on the back.

A tablet session lasts {v("platform", "tablet_session", "long")}, a long summer shift. The next morning somebody has to sign in again.

Gloves work, wet gloves do not.
""" + STAMP


# ---------------------------------------------------------------- tech-guide: reference and explanation

def guide_index(facts: Facts) -> str:
    return f"""# Tech guide

What the software people of {COMPANY} ought to know, sorted by what you want from it.

- You want to **do** something: `how-to/`. The pages in `how-to/alerts/` are for the night.
- You want to **look up** something: `reference/`
- You want to **understand** something: `explanation/`
- You wonder **why it is like that**: `choices/`, and for the painful part `after-action/`
""" + STAMP


def teams_page(facts: Facts) -> str:
    parts = []
    for handle, remit in TEAMS.items():
        own = [name for name in SERVICES if facts[f"{name}.owner"].value == handle]
        parts.append(f"### {handle}\n\nCares for {remit}.\n\n" + "\n".join(f"- {name} (owner: {v(name, 'owner')})" for name in own) + "\n")
    return "# Teams\n\nWrite to a team at its handle, for example rental-eng, and not to a person. People have holidays.\n\n" + \
        "\n".join(parts) + STAMP


def inventory(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'port')} | {v(name, 'version')} | {REPO_OF[name]} | "
                     f"{'requests' if is_api(name) else 'works on its own'} |"
                     for name in sorted(SERVICES, key=lambda n: SERVICES[n]["port"]))
    return f"""# Services by port

| Service | Port | Version | Repository | Lives on |
|:--|:--|:--|:--|:--|
{rows}

Numbers below 4000 are for programs that the public can reach.
""" + STAMP


def time_limits(facts: Facts) -> str:
    def lines(environment: str) -> str:
        return "\n".join(f"- {name}: {v(name, f'timeout.{environment}', 'short')}" for name in SERVICES
                         if has(facts, name, f"timeout.{environment}"))
    return f"""# Time limits

After this time a program stops working on a request, or on a batch, and says so in its log.

## Time limits in production

{lines("production")}

## Time limits in staging

{lines("staging")}

Staging has old disks. Its limits are wider for that reason and for no other.
""" + STAMP


def sizing(facts: Facts) -> str:
    rows = "\n".join(f"| {name} | {v(name, 'replicas.production')} | {v(name, 'memory_limit')} |" for name in SERVICES)
    return f"""# Sizing

Production only. Staging runs one of each, except for the two workers, which it does not run.

| Service | Instances | Memory for each (MiB) |
|:--|--:|--:|
{rows}

Nomad kills a program that goes over its memory. Look for the reason before you give it more.
""" + STAMP


def path_of_a_hire(facts: Facts) -> str:
    lines = "\n".join(f"- {name} calls {v(name, 'dependencies', 'list')}." for name in SERVICES if called(name, facts))
    alone = [name for name in SERVICES if not called(name, facts)]
    return f"""# The path of a hire

A builder finds a digger on the public pages. The depot draws up a contract, a lorry brings the machine, and weeks later the machine comes home, is washed, looked at and perhaps repaired. At the end of the month there is an invoice.

Each step is a service of its own. A step may look back at an earlier one, and it should not have to know what comes next.

## Which service calls which

{lines}

{", ".join(alone[:-1])} and {alone[-1]} only answer.

The drawing is in `calls.puml`.
""" + STAMP


def drawing(facts: Facts) -> str:
    return "@startuml\nleft to right direction\n" + "".join(
        f"[{name}] --> [{v(name, 'dependencies', 'member', target)}]\n" for name in SERVICES for target in called(name, facts)) + "@enduml\n"


def closed_doors(facts: Facts) -> str:
    lines = "\n".join(f"- {barred(name)}" for name in SERVICES if SERVICES[name]["forbidden_caller"])
    return f"""# Closed doors

Most services may call each other if there is a reason. These may not:

{lines}

There is no lock on these doors. Reviewers look out for them, and so should you.
""" + STAMP


def choice(title: str, day: str, text: str) -> str:
    return f"# {title}\n\nChosen on {day}. Still valid.\n\n{text}" + STAMP


def choice_cards(facts: Facts) -> str:
    return choice("Only the hire desk touches deposits", "3 March 2025", f"""## What we were asked

The workshops wanted to take the price of a broken mirror straight out of the deposit.

## What we chose

They cannot. {barred("deposit-box")} The workshop writes the damage down, the depot talks to the customer, and the contract decides what is kept.

## What it costs us

A day, usually. deposit-box is given {v("deposit-box", "timeout.production", "long")} in production to hear from the bank, so it is not the software that is slow.
""")


def choice_public(facts: Facts) -> str:
    return choice("The public pages do not see the fleet", "19 June 2025", f"""## What we were asked

Show each visitor the very machine that will be delivered, with its fleet number.

## What we chose

Visitors see the model and not the machine. {barred("machine-register")} The register knows what we paid for each machine and what is wrong with it.

{barred("haulage-planner")} Trips contain the addresses of other customers.

## What it costs us

Somebody rings now and then to ask for "the yellow one from last time".
""")


def choice_blueprint(facts: Facts) -> str:
    return choice("The accounts programs keep API Blueprint", "8 January 2026", f"""## What we were asked

Describe all requests in OpenAPI, as the others do.

## What we chose

Leave them. The auditors have learnt to read the old files, and invoice-press and deposit-box rarely change.

## What it costs us

Two formats. The body limits are in the gateway for both kinds: invoice-press takes a body of up to {v("invoice-press", "payload_limit", "short")}.
""")


def after_action(facts: Facts) -> str:
    return f"""# The Monday without contracts

16 February 2026. Written the day after, by the two who were there.

**Seen from the depots.** From seven until almost ten, new contracts went through at the third attempt or not at all. The yards filled with waiting vans.

**Seen from us.** The log was full of `{v("machine-register", "error_code")}`. An insurer had asked for a list of the whole fleet, and somebody had left that report open over the weekend.

**How a single report could do this.** In production there are {v("machine-register", "replicas.production")} instances of machine-register, and all of them ask the same database. machine-register is given {v("machine-register", "timeout.production", "long")} in production, so each request held its place that long before it failed.

**What went well.** A depot manager wrote contracts by hand, with carbon paper.

**What we do differently.**

- Reports run on a copy of the database.
- The alert page now says who to look for.
""" + STAMP


# ---------------------------------------------------------------- putting it together

def templates(facts: Facts) -> dict[str, str]:
    """Path below ``repos/`` to template text, for the given state of the facts."""
    files: dict[str, str] = dict(REPO_READMES)

    for name in SERVICES:
        base = folder(name)
        files[f"{base}/service.datadog.yaml"] = datadog(name)
        if name != "web-counter":
            files[f"{base}/{name}.nomad.hcl"] = nomad_job(name)

    for name in REPOS["hire-core"]:
        base = folder(name)
        files[f"{base}/README.md"] = hire_core_readme(name, facts)
        files[f"{base}/openapi.yaml"] = openapi(name, facts)
        files[f"{base}/lib/app.rb"] = ruby_app(name, facts)
        files[f"{base}/lib/version.rb"] = ruby_version(name)
        for environment in ENVIRONMENTS:
            files[f"{base}/config/{environment}.yml"] = ruby_settings(name, environment, facts)

    files["depot-ops/mix.exs"] = '''defmodule DepotOps.MixProject do
  use Mix.Project

  def project do
    [apps_path: "apps", start_permanent: Mix.env() == :production, deps: []]
  end
end
'''
    files["depot-ops/config/config.exs"] = 'import Config\n\nimport_config "#{config_env()}.exs"\n'
    for environment in ENVIRONMENTS:
        files[f"depot-ops/config/{environment}.exs"] = elixir_settings(environment, facts)
    for name in REPOS["depot-ops"]:
        base = folder(name)
        files[f"{base}/README.md"] = depot_ops_readme(name, facts)
        files[f"{base}/mix.exs"] = mix_exs(name)
        files[f"{base}/lib/{snake(name)}.ex"] = elixir_module(name, facts)
        if is_api(name):
            files[f"{base}/openapi.yaml"] = openapi(name, facts)

    for name in REPOS["accounts"]:
        base = folder(name)
        files[f"{base}/README.md"] = accounts_readme(name, facts)
        files[f"{base}/requirements.txt"] = "falcon==4.0.2\nhttpx==0.27.2\n" if is_api(name) else "httpx==0.27.2\n"
        files[f"{base}/{snake(name)}/__init__.py"] = python_init(name)
        files[f"{base}/{snake(name)}/app.py"] = python_app(name, facts)
        if is_api(name):
            files[f"{base}/api.apib"] = blueprint(name, facts)
        for environment in ENVIRONMENTS:
            if environment == "production" or in_staging(name):
                files[f"{base}/settings/{environment}.ini"] = ini_settings(name, environment, facts)

    name = "web-counter"
    files[f"{name}/README.md"] = web_readme(name, facts)
    files[f"{name}/package.json"] = package_json(name)
    files[f"{name}/openapi.yaml"] = openapi(name, facts)
    files[f"{name}/src/server.js"] = node_server(name, facts)
    for environment in ENVIRONMENTS:
        files[f"{name}/config/{environment}.json"] = node_settings(name, environment, facts)
        files[f"{name}/run/{environment}.yaml"] = cloud_run(name, environment)

    files["api-gateway/README.md"] = gateway_readme(facts)
    files["api-gateway/kong/kong.yml"] = kong()
    files["api-gateway/check.sh"] = GATEWAY_CHECK

    for name in SERVICES:
        files[f"tech-guide/how-to/alerts/{alert_page(name)}.md"] = alert(name, facts)
    for path, page in {
        "README.md": guide_index, "how-to/be-on-call.md": on_call, "how-to/release.md": release,
        "how-to/restore-a-database.md": restore, "how-to/set-up-a-depot-tablet.md": tablet,
        "reference/teams.md": teams_page, "reference/services-by-port.md": inventory,
        "reference/time-limits.md": time_limits, "reference/sizing.md": sizing,
        "explanation/the-path-of-a-hire.md": path_of_a_hire, "explanation/calls.puml": drawing,
        "explanation/closed-doors.md": closed_doors,
        "choices/2025-03-only-the-hire-desk-touches-deposits.md": choice_cards,
        "choices/2025-06-the-public-pages-do-not-see-the-fleet.md": choice_public,
        "choices/2026-01-the-accounts-programs-keep-api-blueprint.md": choice_blueprint,
        "after-action/2026-02-16-the-monday-without-contracts.md": after_action,
    }.items():
        files[f"tech-guide/{path}"] = page(facts)
    # Sentences that do not apply to a service leave spaces at the end of a line or an empty paragraph.
    return {path: re.sub(r"\n{3,}", "\n\n", re.sub(r"[ ]+\n", "\n", text)) if path.endswith(".md") else text
            for path, text in files.items()}
