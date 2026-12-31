"""Infrastructure formats read without a model. All names are invented."""

from __future__ import annotations

import json
import unittest

from tests_kblayer.test_generic import GenericCase

PORTS = ("SELECT s.name, e.relation, p.name FROM map_edge e JOIN map_node s ON s.node_id = e.src"
         " JOIN map_node p ON p.node_id = e.dst WHERE e.relation IN ('listens_on', 'publishes_port', 'owned_by')")


class InfraCase(GenericCase):
    def run_scan(self, files: dict[str, str]) -> None:
        self.scan(files)

    def settings(self) -> list[tuple]:
        return sorted(tuple(row) for row in self.conn.execute(
            "SELECT n.name, s.setting, s.norm FROM sysmap_setting s JOIN map_node n ON n.node_id = s.service_id"))

    def edges(self) -> list[tuple]:
        return sorted({tuple(row) for row in self.conn.execute(PORTS)})

    def services(self) -> set[str]:
        return {row[0] for row in self.conn.execute("SELECT name FROM map_node WHERE type = 'service'")}

    def doubts(self) -> list[tuple]:
        return sorted(tuple(row) for row in self.conn.execute(
            "SELECT n.name, f.kind, f.norm FROM sysmap_fact f JOIN map_node n ON n.node_id = f.service_id"
            " WHERE f.doubt <> ''"))


class QuadletTest(InfraCase):
    def test_unit_and_drop_in(self):
        self.run_scan({
            "deploy/vexley.container": "[Container]\nImage=reg.test/vexley:2.4.1\nPublishPort=127.0.0.1:8080:7050\n"
                                       "Environment=LEDGER_URL=http://osmund:7040 MODE=on\nMemory=256m\n",
            "deploy/vexley.container.d/prod.conf": "[Service]\nMemoryMax=1G\n"})
        self.assertIn("vexley", self.services())
        self.assertEqual(self.settings(), [("vexley", "memory_limit", str(1024**3)),
                                           ("vexley", "memory_limit", str(256 * 1024**2)), ("vexley", "version", "2.4.1")])
        self.assertEqual(self.edges(), [("vexley", "listens_on", "7050"), ("vexley", "publishes_port", "8080")])
        self.assertIn(("vexley", "LEDGER_URL", "http://osmund:7040"), self.keys())

    def test_product_and_template_units_are_nothing(self):
        self.run_scan({"deploy/postgres.container": "[Container]\nImage=postgres:16\nPublishPort=5432:5432\n",
                       "deploy/job@.container": "[Container]\nPublishPort=80:80\n",
                       "deploy/quillfin.container": "[Container]\nImage=nginx:1.25.0\nMemory=lots\n"})
        self.assertEqual(self.services(), {"quillfin", "marblewick", "thornby", "osmund"})
        self.assertEqual((self.settings(), self.edges()), ([], []))


HAPROXY = """defaults
    mode http
frontend edge
    default_backend be_vexley
backend be_vexley
    stick-table type ip size 100k expire 30s store http_req_rate(10s)
    http-request track-sc0 src
    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 100 }
    http-request deny deny_status 413 if { req.hdr_val(content-length) gt 1048576 }
    server a 10.0.0.1:7050 check
"""


class HaproxyTest(InfraCase):
    def test_backend_limits(self):
        self.run_scan({"edge/haproxy.cfg": HAPROXY})
        self.assertEqual(self.settings(), [("vexley", "max_body", "1048576"), ("vexley", "requests_per_minute", "600")])
        self.assertEqual(self.edges(), [("vexley", "listens_on", "7050")])

    def test_further_condition_is_a_doubt_and_shared_front_end_is_nothing(self):
        self.run_scan({"edge/haproxy.cfg": "defaults\nfrontend edge\n    use_backend quillfin if a\n"
                       "    default_backend osmund\n    http-request deny if { req.body_size gt 10 }\n"
                       "backend quillfin\n    http-request deny if { path /x } { req.body_size gt 2000 }\n"
                       "    server a h:7010\nbackend osmund\n    server a h:7040\n"})
        self.assertEqual(self.settings(), [])
        self.assertEqual(self.doubts(), [("quillfin", "max_body", "2000")])


class GatewayTest(InfraCase):
    def test_kong(self):
        self.run_scan({"edge/kong.yaml": '_format_version: "3.0"\nservices:\n'
                       "  - name: quillfin-service\n    url: http://quillfin:7010\n    plugins:\n"
                       "      - name: rate-limiting\n        config:\n          minute: 90\n"
                       "      - name: request-size-limiting\n        config:\n"
                       "          allowed_payload_size: 2\n          size_unit: megabytes\n"})
        self.assertEqual(self.settings(), [("quillfin", "max_body", str(2 * 1024**2)),
                                           ("quillfin", "requests_per_minute", "90")])
        self.assertEqual(self.edges(), [("quillfin", "listens_on", "7010")])

    def test_kong_name_and_host_that_disagree(self):
        self.run_scan({"edge/kong.yaml": '_format_version: "3.0"\nservices:\n'
                       "  - name: quillfin\n    url: http://osmund:7040\n    plugins:\n"
                       "      - name: rate-limiting\n        config: {minute: 90}\n"})
        self.assertEqual((self.settings(), self.edges()), ([], []))

    def krakend(self, *endpoints) -> None:
        self.run_scan({"edge/krakend.json": json.dumps({"version": 3, "endpoints": [
            {"endpoint": path, "backend": [{"host": ["http://thornby:7030"], "url_pattern": path}],
             **({"extra_config": {"qos/ratelimit/router": limit}} if limit else {})}
            for path, limit in endpoints]}, indent=1)})

    def test_krakend(self):
        self.krakend(("/a", {"max_rate": 50, "every": "1m"}))
        self.assertEqual(self.settings(), [("thornby", "requests_per_minute", "50")])

    def test_krakend_limit_of_one_endpoint_is_a_doubt(self):
        self.krakend(("/a", {"max_rate": 50}), ("/b", None))
        self.assertEqual(self.settings(), [])
        self.assertEqual(self.doubts(), [("thornby", "requests_per_second", "50")])


POLICY = """<policies>
  <inbound>
    <base />
    <set-backend-service base-url="https://quillfin.internal:7010" />
    <rate-limit-by-key calls="30" renewal-period="60" counter-key="@(context.Request.IpAddress)" />
  </inbound>
</policies>
"""


class ApimTest(InfraCase):
    def test_policy(self):
        self.run_scan({"apim/front.xml": POLICY})
        self.assertEqual(self.settings(), [("quillfin", "requests_per_minute", "30")])
        self.assertEqual(self.edges(), [("quillfin", "listens_on", "7010")])

    def test_document_type_is_refused(self):
        self.run_scan({"apim/front.xml": '<!DOCTYPE policies [<!ENTITY a "b">]>\n' + POLICY})
        self.assertEqual((self.settings(), self.edges()), ([], []))


TEMPLATE = """AWSTemplateFormatVersion: "2010-09-09"
Resources:
  Task:
    Type: AWS::ECS::TaskDefinition
    Properties:
      Family: vexley-task
      Cpu: !Ref Cpu
      ContainerDefinitions:
        - Name: vexley
          Image: !Sub "${Registry}/vexley:1.0"
          Memory: 512
          PortMappings:
            - ContainerPort: 7050
          Environment:
            - Name: REGION
              Value: !Ref AWS::Region
            - Name: MODE
              Value: fast
      Tags:
        - Key: squad
          Value: ash
  Run:
    Type: AWS::ECS::Service
    Properties:
      TaskDefinition: !Ref Task
      DesiredCount: 3
"""


class CloudFormationTest(InfraCase):
    def test_task_definition(self):
        self.run_scan({"cloud/stack.yaml": TEMPLATE})
        self.assertEqual(self.settings(), [("vexley", "memory_limit", str(512 * 1024**2)),
                                           ("vexley", "replicas", "3")])
        self.assertEqual(self.edges(), [("vexley", "listens_on", "7050"), ("vexley", "owned_by", "ash")])
        self.assertEqual(self.keys(), [("vexley", "MODE", "fast")])

    def test_references_and_scaling_give_nothing(self):
        text = TEMPLATE.replace("Memory: 512", "Memory: !Ref Size").replace("Value: ash", "Value: !Ref Team")
        self.run_scan({"cloud/stack.yaml": text + "  Scale:\n    Type: AWS::ApplicationAutoScaling::ScalableTarget\n"
                       "    Properties:\n      MinCapacity: 1\n"})
        self.assertEqual(self.settings(), [])
        self.assertEqual(self.edges(), [("vexley", "listens_on", "7050")])


class BicepTest(InfraCase):
    def test_parameters(self):
        self.run_scan({"cloud/main.prod.bicepparam": "using './main.bicep'\nparam serviceName = 'quillfin'\n"
                       "param replicas = 4\nparam memory = '512Mi'\nparam tags = {\n  squad: 'ash'\n}\n"})
        self.assertIn(("quillfin", "replicas", "4", "prod"), self.facts("doubt = ''"))

    def test_reference_is_no_value(self):
        self.run_scan({"cloud/quillfin.bicepparam": "using './main.bicep'\nparam replicas = sharedReplicas\n"
                       "param timeoutSeconds = readEnvironmentVariable('T')\n"})
        self.assertEqual(self.facts("1"), [])


class TerraformTest(InfraCase):
    def test_owner_map(self):
        self.run_scan({"cloud/locals.tf": 'locals {\n  on_call = {\n    quillfin = "ash"\n    osmund   = "birch"\n'
                       "  }\n}\n"})
        self.assertEqual(self.edges(), [("osmund", "owned_by", "birch"), ("quillfin", "owned_by", "ash")])

    def test_map_that_is_not_about_services(self):
        self.run_scan({"cloud/locals.tf": 'locals {\n  on_call = {\n    quillfin = "ash"\n    primary = "birch"\n'
                       '    secondary = "cedar"\n  }\n  regions = {\n    osmund = "west"\n  }\n}\n'})
        self.assertEqual(self.edges(), [])


PROGRAM = "package main\n\nfunc main() {}\n"


class LayoutTest(InfraCase):
    def test_programs_and_docker_folders(self):
        self.run_scan({"cmd/vexley/main.go": PROGRAM, "cmd/tarnbrook/main.go": PROGRAM,
                       "cmd/migrate/main.go": PROGRAM,
                       "lanternby/Dockerfile": 'FROM alpine\nENTRYPOINT ["/run"]\n'})
        self.assertEqual(self.services() - {"quillfin", "marblewick", "thornby", "osmund"},
                         {"vexley", "tarnbrook", "lanternby"})

    def test_single_program_base_image_and_tool_folder_are_nothing(self):
        self.run_scan({"cmd/vexley/main.go": PROGRAM, "docker/Dockerfile": 'FROM alpine\nCMD ["x"]\n',
                       "lanternby/Dockerfile": "FROM alpine\nRUN true\n", "Dockerfile": 'FROM alpine\nCMD ["x"]\n'})
        self.assertEqual(self.services() & {"vexley", "docker", "lanternby"}, set())


if __name__ == "__main__":
    unittest.main()
