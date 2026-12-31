# Findings to judge

50 items. Each gives two passages from one collection of files and says that they state different things about the same matter. The files are on this machine, in the folder named for each item, so you can read around the lines.

## R01

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/container-images-tag/README.md:3`:

```text
By default, the Online Boutique apps are targeting the latest release version (see the list of versions [here](https://github.com/GoogleCloudPlatform/microservices-demo/releases)). You may need to change this image tag to target a specific version, this Kustomize variation will help you setting this up.
```

Second passage, `src/checkoutservice/money/money.go:20`:

```text
	pb "github.com/GoogleCloudPlatform/microservices-demo/src/checkoutservice/genproto"
)
```

## R02

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `src/quote/README.md:3`:

```text
The Quote Service calculates the shipping costs,
based on the number of items to be shipped.
```

Second passage, `telemetry-schema/metrics/shipping.yaml:6`:

```text
  - name: demo.shipping.items_shipped
    brief: Shipping items counter
    instrument: counter
    unit: "{item}"
    stability: stable
    requirement_level: recommended
    note: Counts the number of items being shipped
    annotations:
      service: shipping
```

## R03

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `CONTRIBUTING.md:30`:

```text
1. **Open an issue first** to discuss the change you want to make.
2. Fork the repository and create a branch: `git checkout -b bugfix/my-bug-fix`
3. Make your changes and add tests if applicable.
4. Run the test suite: `./mvnw test`
   - If you change frontend scripts under `spring-petclinic-api-gateway/src/main/resources/static/scripts/`, also run the JS utility tests (Node 22.12+ / 24): `node --test spring-petclinic-api-gateway/src/test/js/*.test.mjs`. Note that `node:test` is intentionally scoped to pure JS utilities (no `package.json` or bundler); full Vue 3 UI/DOM tests should use Playwright or a dedicated frontend toolchain.
5. Open a Pull Request using the provided template and fill it out completely.
```

Second passage, `.github/workflows/js-tests.yml:25`:

```text
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          # Node >= 22.12 is required for automatic ESM syntax detection on .js files without a package.json.
          node-version: '24'
      - name: Run JS tests
        run: node --test spring-petclinic-api-gateway/src/test/js/*.test.mjs
```

## R04

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/spanner/README.md:55`:

```text
'''bash
PROJECT_ID=‹your-project-id›
SPANNER_DB_USER_GSA_NAME=spanner-db-user-sa
SPANNER_DB_USER_GSA_ID=${SPANNER_DB_USER_GSA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com
ONLINEBOUTIQUE_NAMESPACE=default
CARTSERVICE_KSA_NAME=cartservice

gcloud iam service-accounts create ${SPANNER_DB_USER_GSA_NAME} \
    --display-name=${SPANNER_DB_USER_GSA_NAME}

gcloud spanner databases add-iam-policy-binding ${SPANNER_DATABASE_NAME} \
    --member "serviceAccount:${SPANNER_DB_USER_GSA_ID}" \
    --role roles/spanner.databaseUser

gcloud iam service-accounts add-iam-policy-binding ${SPANNER_DB_USER_GSA_ID} \
    --member "serviceAccount:${PROJECT_ID}.svc.id.goog[${ONLINEBOUTIQUE_NAMESPACE}/${CARTSERVICE_KSA_NAME}]" \
    --role roles/iam.workloadIdentityUser
'''
```

Second passage, `kustomize/components/shopping-assistant/scripts/1_deploy_alloydb_infra.sh:133`:

```text
gcloud iam service-accounts add-iam-policy-binding ${ALLOYDB_USER_GSA_ID} \
    --member "serviceAccount:${PROJECT_ID}.svc.id.goog[default/productcatalogservice]" \
    --role roles/iam.workloadIdentityUser
```

## R05

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `README.md:126`:

```text
Containers startup order is coordinated with the `service_healthy` condition of the Docker Compose [depends-on](https://github.com/compose-spec/compose-spec/blob/main/spec.md#depends_on) expression 
and the [healthcheck](https://github.com/compose-spec/compose-spec/blob/main/spec.md#healthcheck) of the service containers. 
After starting services, it takes a while for API Gateway to be in sync with service registry,
so don't be scared of initial Spring Cloud Gateway timeouts. You can track services availability using Eureka dashboard
available by default at http://localhost:8761.
```

Second passage, `docker-compose.yml:67`:

```text
  vets-service:
    image: springcommunity/spring-petclinic-vets-service
    container_name: vets-service
    deploy:
      resources:
        limits:
          memory: 512M
    depends_on:
      config-server:
        condition: service_healthy
      discovery-server:
        condition: service_healthy
    ports:
     - 8083:8083
```

## R06

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `test/telemetry/README.md:106`:

```text
- Check service presence:
  `GET /api/v1/query?query=target_info{service_name="{name}"}`
```

Second passage, `test/telemetry/conftest.py:122`:

```text
def _prometheus_service_count():
    """Number of distinct service.name labels Prometheus has received via OTLP push."""
    resp = requests.get(
        f"{PROMETHEUS_URL}/api/v1/query",
        params={"query": "count(group(target_info) by (service_name))"},
        timeout=5,
    )
    if resp.status_code != 200:
        return 0
    result = resp.json().get("data", {}).get("result") or []
    if not result:
        return 0
    return int(float(result[0]["value"][1]))
```

## R07

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:145`:

```text
With genai-service, its OpenAI key in a Secret created from `$OPENAI_API_KEY`:
```

Second passage, `charts/petclinic/tests/validate_test.yaml:116`:

```text
  - it: does not store the OpenAI key while genai-service is disabled
    template: templates/genai-secret.yaml
    set:
      genai.openaiApiKey: ‹redacted›
    asserts:
      - hasDocuments: { count: 0 }
```

## R08

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/templates/NOTES.txt:18`:

```text
  kubectl port-forward -n {{ .Release.Namespace }} svc/api-gateway {{ include "petclinic.port" (dict "root" . "key" "apiGateway") }}:{{ include "petclinic.port" (dict "root" . "key" "apiGateway") }}
{{- end }}
{{- end }}
{{- if not .Values.mysql.enabled }}
```

Second passage, `charts/petclinic/templates/tests/smoke-pod.yaml:1`:

```text
{{- if include "petclinic.enabled" (dict "root" . "key" "apiGateway") }}
```

## R09

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/without-loadgenerator/README.md:19`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/without-loadgenerator
'''
```

Second passage, `kustomize/components/single-shared-session/README.md:19`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/single-shared-session
'''
```

## R10

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/cymbal-branding/README.md:39`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/cymbal-branding
'''
```

Second passage, `kustomize/components/container-images-tag-suffix/README.md:22`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/container-images-tag-suffix
'''
```

## R11

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `src/accounting/README.md:26`:

```text
- `KAFKA_SECURITY_PROTOCOL`: `PLAINTEXT` (default when unset), `SSL`,
  `SASL_PLAINTEXT` or `SASL_SSL`.
- `KAFKA_SASL_MECHANISM`: `PLAIN` (default), `SCRAM-SHA-256` or
  `SCRAM-SHA-512`. Only valid with `SASL_PLAINTEXT` or `SASL_SSL`.
- `KAFKA_SASL_USERNAME` / `KAFKA_SASL_PASSWORD`: credentials, required when a
  SASL security protocol is selected.
- `KAFKA_SSL_CA_LOCATION`: optional path to a CA bundle for `SSL` and
  `SASL_SSL` connections (for example, a private CA). When unset, the system
  trust store is used.
```

Second passage, `src/checkout/kafka/producer_test.go:28`:

```text
func TestConfigureSecurity(t *testing.T) {
	tests := []struct {
		name            string
		env             map[string]string
		wantErr         bool
		wantErrContains string
		wantTLS         bool
		wantSASL        bool
		wantMechanism   sarama.SASLMechanism
		wantSCRAM       bool
	}{
		{name: "unset keeps plaintext", env: map[string]string{}},
		{name: "plaintext", env: map[string]string{"KAFKA_SECURITY_PROTOCOL": "PLAINTEXT"}},
		{name: "ssl", env: map[string]string{"KAFKA_SECURITY_PROTOCOL": "SSL"}, wantTLS: true},
		{
			name: "sasl_ssl defaults to plain",
			env: map[string]string{"KAFKA_SECURITY_PROTOCOL": "SASL_SSL",
				"KAFKA_SASL_USERNAME": "user", "KAFKA_SASL_PASSWORD": "secret"},
			wantTLS:       true,
			wantSASL:      true,
			wantMechanism: sarama.SASLTypePlaintext,
		},
		{
			name: "sasl_plaintext scram-sha-256",
			env: map[string]string{"KAFKA_SECURITY_PROTOCOL": "sasl
```

## R12

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `src/chatbot/README.md:33`:

```text
'''json
{
    "message": "List available products",
    "session_id": "‹gradio-session-id›",
    "history": [‹Past interactions with agent in the same session. Empty list for the first request›]
}
'''
```

Second passage, `src/chatbot/src/chat_interface/chat_interface.py:41`:

```text
    def chat_with_agent(self, message, history, request: gr.Request):
        if chatbot_requests_counter is not None:
            chatbot_requests_counter.add(1)
        try:
            # session_id = request.session_hash or self.config.sessionId
            payload = {
                # "session_id": session_id,
                "message": message,
                "history": history,
            }
            logging.info(f"Sending request {payload} to Agent")
            response = requests.post(
                self.config.agentBaseUrl, json=payload, timeout=self.config.timeout
            )
            response.raise_for_status()
```

## R13

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `terraform/README.md:3`:

```text
Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at
```

Second passage, `kustomize/components/custom-base-url/kustomization.yaml:1`:

```text
# Copyright 2024 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
```

## R14

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:242`:

```text
| Key | Type | Default | Description |
|-----|------|---------|-------------|
| configRepository.label | string | `""` | Branch, tag or commit of the repository, in the `spring-cloud` mode only. Defaults to `main`. |
| configRepository.uri | string | `""` | Git repository read by config-server, in the `spring-cloud` mode only. Defaults to the one set in its image (spring-petclinic-microservices-config, on GitHub). |
| defaults | object | `{"enabled":true,"env":[],"javaOptions":"-XX:MaxRAMPercentage=50","replicas":1,"resources":{"limits":{"memory":"768Mi"},"requests":{"cpu":"100m","memory":"768Mi"}}}` | Settings of every service. Each of them can be overridden in `services.‹name›`. |
| defaults.enabled | bool | `true` | Whether the service is deployed. config-server and discovery-server are never deployed in the `kubernetes-native` mode. |
| defaults.env | list | `[]` | Extra environment 
```

Second passage, `charts/petclinic/values.yaml:134`:

```text
zipkin:
  # zipkin.enabled -- Whether Zipkin (tracing-server) is deployed. Otherwise, tracing is
  # disabled.
  enabled: false
  # zipkin.image -- Image of Zipkin.
  image: docker.io/openzipkin/zipkin:3.6.1
  # zipkin.javaOptions -- Options of the JVM, in `JAVA_OPTS`. They replace those of the
  # image, whose heap of 160m is filled by the traces in a few minutes under load.
  javaOptions: -XX:MaxRAMPercentage=60 -XX:+ExitOnOutOfMemoryError
  # zipkin.maxSpans -- Number of spans kept in memory. The oldest traces are dropped beyond
  # it. Raise it with the memory limit.
  maxSpans: 100000
```

## R15

Folder: `D:/Development/kbwork/td-g/wiki and D:/Development/GKIF/experiments/estate_d/repos`

The claim as worded by the program: 'position listener production': 150 s here; 90 in wiki/configuration.md:58; possible conflict, scope not established

First passage, `handbook/operations/environments.md:11`:

```text
| Service | Production | Staging |
|---|---|---|
| timetable-api | 3 s | 9 s |
| berth-planner | 40 s | 100 s |
| position-listener | 150 s | not installed |
| reservation-api | 7 s | 30 s |
| fare-api | 800 ms | 2200 ms |
| booking-site | 9 s | 20 s |
| checkin-api | 6 s | 11 s |
| lane-allocator | 45 s | 60 s |
| weighbridge-reader | 35 s | not installed |
| crew-roster | 20 s | 55 s |
| notice-sender | 10 s | 24 s |
```

Second passage, `wiki/configuration.md:58`:

```text
| Service | Setting | Production | Staging |
|---|---|---|---|
| [timetable-api](services/timetable-api.md) | `SAILING_LOOKUP_TIMEOUT_SECONDS` | 3 | 9 |
| [berth-planner](services/berth-planner.md) | `BERTH_PLAN_TIMEOUT_SECONDS` | 40 | 100 |
| [position-listener](services/position-listener.md) | `POSITION_FEED_TIMEOUT_SECONDS` | 90 | not installed |
| [reservation-api](services/reservation-api.md) | `RESERVATION_HOLD_TIMEOUT_SECONDS` | 12 | 30 |
| [fare-api](services/fare-api.md) | `FARE_QUOTE_TIMEOUT_MS` | 800 | 2200 |
| [booking-site](services/booking-site.md) | `SITE_BACKEND_TIMEOUT_SECONDS` | 9 | 20 |
| [checkin-api](services/checkin-api.md) | `GATE_SCAN_TIMEOUT_SECONDS` | 6 | 16 |
| [lane-allocator](services/lane-allocator.md) | `LANE_PLAN_TIMEOUT_SECONDS` | 25 | 60 |
| [weighbridge-reader](services/weighbridge-reader.md) | `SCALE_READ_TIMEOUT_SECONDS` | 35 | not installed |
| [crew
```

## R16

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `test/telemetry/README.md:64`:

```text
| Service          | Traces | Metrics | Logs  | Scope   |
| ---------------- | ------ | ------- | ----- | ------- |
| ad               | yes    | yes     | yes   | minimal |
| cart             | yes    | yes     | yes   | minimal |
| checkout         | yes    | yes     | yes   | minimal |
| currency         | yes    | yes     | yes   | minimal |
| email            | yes    | yes     | yes   | minimal |
| frontend         | yes    | yes     | yes   | minimal |
| frontend-proxy   | yes    | yes     | yes   | minimal |
| frontend-web     | yes    | yes     | yes   | full    |
| image-provider   | yes    | yes     | no    | minimal |
| kafka            | no     | yes     | yes   | full    |
| payment          | yes    | yes     | yes   | minimal |
| product-catalog  | yes    | yes     | yes   | minimal |
| quote            | yes    | yes     | yes   | minimal |
| recommendation   | yes    | 
```

Second passage, `test/telemetry/services.py:38`:

```text
# Services excluded from minimal scope:
# - accounting, fraud-detection, kafka: require Kafka (not in minimal compose)
# - frontend-web: LOCUST_BROWSER_TRAFFIC_ENABLED is on in every scope, but
#   LOCUST_BROWSER_USER_WEIGHT (1) is low relative to LOCUST_HTTP_USER_WEIGHT
#   (9), so browser-driven telemetry is too infrequent to reliably land within
#   the test timeout
FULL_ONLY_SERVICES = {"accounting", "fraud-detection", "frontend-web", "kafka"}
```

## R17

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:128`:

```text
'''yaml
mysql:
  enabled: true
  existingSecret: my-mysql
services:
  vetsService:
    replicas: 2
'''
```

Second passage, `charts/petclinic/values.schema.json:99`:

```text
    "services": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "configServer": {
          "$ref": "#/definitions/service"
        },
        "discoveryServer": {
          "$ref": "#/definitions/service"
        },
        "customersService": {
          "$ref": "#/definitions/service"
        },
        "visitsService": {
          "$ref": "#/definitions/service"
        },
        "vetsService": {
          "$ref": "#/definitions/service"
        },
        "genaiService": {
          "$ref": "#/definitions/service"
        },
        "apiGateway": {
          "$ref": "#/definitions/service"
        },
        "adminServer": {
          "$ref": "#/definitions/service"
        }
      },
      "required": [
        "configServer",
        "discoveryServer",
        "customersService",
        "visitsService",
        "vetsService",
        
```

## R18

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `README.md:141`:

```text
By default the applications are started without the `chaos-monkey` profile. Pass the optional `--chaos-monkey` flag to enable it and interact with Spring Boot Chaos Monkey:
```

Second passage, `scripts/run_all.sh:13`:

```text
CHAOS_MONKEY="no"
for arg in "$@"; do
  case "${arg}" in
    --chaos-monkey) CHAOS_MONKEY="yes" ;;
    -h|--help) usage; exit 0 ;;
    *)
      echo "Unknown option: ${arg}" >&2
      usage
      exit 1
      ;;
  esac
done
```

## R19

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/alloydb/README.md:14`:

```text
'''bash
# PROJECT_ID should be set to the project ID that was created to hold the demo
PROJECT_ID=‹project_id›

#Pick a region near you that also has AlloyDB available. See available regions: https://cloud.google.com/alloydb/docs/locations
REGION=‹region›
USE_GKE_GCLOUD_AUTH_PLUGIN=True
ALLOYDB_NETWORK=default
ALLOYDB_SERVICE_NAME=onlineboutique-network-range
ALLOYDB_CLUSTER_NAME=onlineboutique-cluster
ALLOYDB_INSTANCE_NAME=onlineboutique-instance

# **Note:** Primary and Read IP will need to be set after you create the instance. The command to set this in the shell is included below, but it would also be a good idea to run the command, and manually set the IP address in the .bashrc
ALLOYDB_PRIMARY_IP=‹ip set below after instance created›
ALLOYDB_READ_IP=‹ip set below after instance created›

ALLOYDB_DATABASE_NAME=carts
ALLOYDB_TABLE_NAME=cart_items
ALLOYDB_USER_GSA_NAME=alloydb-user-sa
```

Second passage, `kustomize/components/alloydb/kustomization.yaml:52`:

```text
# productcatalogservice - replace ALLOYDB environments
- patch: |-
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: productcatalogservice
    spec:
      template:
        spec:
          containers:
            - name: server
              env:
              - name: ALLOYDB_CLUSTER_NAME
                value: ALLOYDB_CLUSTER_NAME_VAL
              - name: ALLOYDB_INSTANCE_NAME
                value: ALLOYDB_INSTANCE_NAME_VAL
              - name: ALLOYDB_DATABASE_NAME
                value: ALLOYDB_PRODUCTS_DATABASE_NAME_VAL
              - name: ALLOYDB_TABLE_NAME
                value: ALLOYDB_PRODUCTS_TABLE_NAME_VAL
              - name: ALLOYDB_SECRET_NAME
                value: ALLOYDB_SECRET_NAME_VAL
              - name: PROJECT_ID
                value: PROJECT_ID_VAL
              - name: REGION
                value: REGION_VAL
```

## R20

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `CHANGELOG.md:1190`:

```text
* update PHP quoteservice to use 1.0.0
  ([#1236](https://github.com/open-telemetry/opentelemetry-demo/pull/1236))
* Add ability to do probabilistic A/B testing with feature flags
  ([#1237](https://github.com/open-telemetry/opentelemetry-demo/pull/1237))
* add env var for pinning trace-based test tool version
  ([#1239](https://github.com/open-telemetry/opentelemetry-demo/pull/1239))
* [cartservice] Add .NET memory, CPU, and thread metrics
  ([#1265](https://github.com/open-telemetry/opentelemetry-demo/pull/1265))
* [cartservice] update .NET to .NET 8.0
  ([#1272](https://github.com/open-telemetry/opentelemetry-demo/pull/1272))
* update loadgenerator dependencies and the base image
  ([#1274](https://github.com/open-telemetry/opentelemetry-demo/pull/1274))
* [currencyservice]: update opentelemetry-cpp to 1.12.0
  ([#1275](https://github.com/open-telemetry/opentelemetry-demo/pull/1275))
```

Second passage, `CHANGELOG.md:1090`:

```text
(https://github.com/open-telemetry/opentelemetry-demo/pull/1400))
* [chore] increase memory for Collector and Jaeger
  ([#1396](https://github.com/open-telemetry/opentelemetry-demo/pull/1396))
* [chore] fix Make targets for restart and redeploy
  ([#1397](https://github.com/open-telemetry/opentelemetry-demo/pull/1397))
* [chore] add nightly releases
  ([#1398](https://github.com/open-telemetry/opentelemetry-demo/pull/1398))
* [checkoutservice] add producer interceptor for tracing
  ([#1400](https://github.com/open-telemetry/opentelemetry-demo/pull/1400))
* [productcatalogservice] fix graceful shutdown issues
  ([#1402](https://github.com/open-telemetry/opentelemetry-demo/pull/1402))
* [chore] remove unused integration test
  ([#1406](https://github.com/open-telemetry/opentelemetry-demo/pull/1406))
* [CartService] - Add Host Detector
  ([#1415](https://github.com/open-telemetry/openteleme
```

## R21

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `src/telemetry-docs/README.md:58`:

```text
- `/attributes/*.html` -> `GET /attributes/{business_domain}`
- `/services/*.html` -> `GET /services/{service_name}`
- `/index.html` -> `GET /index`
- `/` -> `GET /`
```

Second passage, `telemetry-schema/manifest.yaml:11`:

```text
description: |
  Semantic conventions and telemetry schema for the OpenTelemetry Demo application.
  This schema defines all custom attributes and metrics used across the demo services.

  This registry was generated by analyzing actual attribute usage across the codebase,
  not copied from an external source. It reflects the real telemetry instrumentation
  in the demo application.

  Attributes are organized by business domain in the attributes/ directory.
  Metrics are organized by service in the metrics/ directory.
```

## R22

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/container-images-tag/README.md:34`:

```text
- should be placed before `components/container-images-registry`
```

Second passage, `kustomize/kustomization.yaml:19`:

```text
components:
# - components/cymbal-branding
# - components/google-cloud-operations
# - components/memorystore
# - components/network-policies
# - components/non-public-frontend
# - components/alloydb
# - components/single-shared-session
# - components/spanner
# - components/service-mesh-istio
# - components/without-loadgenerator
# These must be run last and in this order
# - components/container-images-tag
# - components/container-images-tag-suffix
# - components/container-images-registry
```

## R23

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `src/mcp/README.md:125`:

```text
The MCP endpoint will be available at `http://localhost:8011/mcp`.
```

Second passage, `test/telemetry/conftest.py:65`:

```text
MCP_HOST = os.environ.get("MCP_ENDPOINT", "mcp")
MCP_PORT = os.environ.get("MCP_PORT", "8011")
MCP_URL = f"http://{MCP_HOST}:{MCP_PORT}"
```

## R24

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:149`:

```text
'''sh
kubectl create namespace petclinic
kubectl create secret generic my-openai -n petclinic --from-literal=OPENAI_API_KEY="$OPENAI_API_KEY"
helm install petclinic ./charts/petclinic -n petclinic \
  --set services.genaiService.enabled=true --set genai.existingSecret=my-openai
'''
```

Second passage, `charts/petclinic/tests/optional_test.yaml:119`:

```text
  - it: takes the key of genai-service from an existing Secret
    template: templates/services-deployment.yaml
    set:
      services.genaiService.enabled: true
      genai.existingSecret: openai
    documentSelector: { path: metadata.name, value: genai-service }
    asserts:
      - contains: { path: "spec.template.spec.containers[0].env", content: { name: OPENAI_API_KEY, valueFrom: { secretKeyRef: { name: openai, key: OPENAI_API_KEY } } } }
```

## R25

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `CHANGELOG.md:249`:

```text
* [react-native-app] Fix `ProductCard` price calculation where `nanos` was
  divided by `100_000_000` (1e8) instead of `1_000_000_000` (1e9), inflating
  the displayed price
  ([#3751](https://github.com/open-telemetry/opentelemetry-demo/issues/3751))
* [agentic] Move agent, chatbot and mcp to OTLP http exporter
  ([#3745](https://github.com/open-telemetry/opentelemetry-demo/pull/3745))
* [payment] Fix `demo.payment.amount` telemetry attribute throwing a TypeError
  at runtime. `Money.units` is an `int64` proto field decoded by
  `@grpc/proto-loader` as a `Long` object, not a JS number. Adding a `Long` to
  a float still returns a `Long`, which has no `.toFixed()` method. Wrap
  `amount.units` in `Number()` before the arithmetic so `.toFixed(2)` works
  correctly
  ([#3747](https://github.com/open-telemetry/opentelemetry-demo/issues/3747))
* [currency] Guard the `VERSION` environment var
```

Second passage, `src/recommendation/src/test/java/oteldemo/recommendation/RecommendationServiceTests.java:145`:

```text
    SpanData productList = spanNamed("get_product_list", SpanKind.INTERNAL);
    assertThat(productList.getParentSpanId()).isEqualTo(serverSpan.getSpanId());
    assertThat(productList.getAttributes().get(AttributeKey.booleanKey("demo.feature_flag.recommendation_cache")))
        .isFalse();
    assertThat(productList.getAttributes().get(AttributeKey.longKey("demo.product.count"))).isEqualTo(7L);
    assertThat(productList.getAttributes().get(AttributeKey.longKey("demo.product.filtered.count")))
        .isEqualTo(6L);
    assertThat(productList.getAttributes().get(AttributeKey.stringArrayKey("demo.product.filtered.list")))
        .hasSize(5)
        .isSubsetOf(CATALOG);
```

## R26

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `README.md:126`:

```text
Containers startup order is coordinated with the `service_healthy` condition of the Docker Compose [depends-on](https://github.com/compose-spec/compose-spec/blob/main/spec.md#depends_on) expression 
and the [healthcheck](https://github.com/compose-spec/compose-spec/blob/main/spec.md#healthcheck) of the service containers. 
After starting services, it takes a while for API Gateway to be in sync with service registry,
so don't be scared of initial Spring Cloud Gateway timeouts. You can track services availability using Eureka dashboard
available by default at http://localhost:8761.
```

Second passage, `docker-compose.yml:102`:

```text
  api-gateway:
    image: springcommunity/spring-petclinic-api-gateway
    container_name: api-gateway
    deploy:
      resources:
        limits:
          memory: 512M
    depends_on:
      config-server:
        condition: service_healthy
      discovery-server:
        condition: service_healthy
    ports:
     - 8080:8080
```

## R27

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/spanner/README.md:74`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/spanner
'''
```

Second passage, `kustomize/components/container-images-registry/README.md:21`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/container-images-registry
'''
```

## R28

Folder: `D:/Development/kbwork/td-g/wiki and D:/Development/GKIF/experiments/estate_d/repos`

The claim as worded by the program: 'reservation api production': 7 s here; 12 in wiki/configuration.md:59; possible conflict, scope not established

First passage, `handbook/operations/environments.md:12`:

```text
| Service | Production | Staging |
|---|---|---|
| timetable-api | 3 s | 9 s |
| berth-planner | 40 s | 100 s |
| position-listener | 150 s | not installed |
| reservation-api | 7 s | 30 s |
| fare-api | 800 ms | 2200 ms |
| booking-site | 9 s | 20 s |
| checkin-api | 6 s | 11 s |
| lane-allocator | 45 s | 60 s |
| weighbridge-reader | 35 s | not installed |
| crew-roster | 20 s | 55 s |
| notice-sender | 10 s | 24 s |
```

Second passage, `wiki/configuration.md:59`:

```text
| Service | Setting | Production | Staging |
|---|---|---|---|
| [timetable-api](services/timetable-api.md) | `SAILING_LOOKUP_TIMEOUT_SECONDS` | 3 | 9 |
| [berth-planner](services/berth-planner.md) | `BERTH_PLAN_TIMEOUT_SECONDS` | 40 | 100 |
| [position-listener](services/position-listener.md) | `POSITION_FEED_TIMEOUT_SECONDS` | 90 | not installed |
| [reservation-api](services/reservation-api.md) | `RESERVATION_HOLD_TIMEOUT_SECONDS` | 12 | 30 |
| [fare-api](services/fare-api.md) | `FARE_QUOTE_TIMEOUT_MS` | 800 | 2200 |
| [booking-site](services/booking-site.md) | `SITE_BACKEND_TIMEOUT_SECONDS` | 9 | 20 |
| [checkin-api](services/checkin-api.md) | `GATE_SCAN_TIMEOUT_SECONDS` | 6 | 16 |
| [lane-allocator](services/lane-allocator.md) | `LANE_PLAN_TIMEOUT_SECONDS` | 25 | 60 |
| [weighbridge-reader](services/weighbridge-reader.md) | `SCALE_READ_TIMEOUT_SECONDS` | 35 | not installed |
| [crew
```

## R29

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `test/telemetry/README.md:138`:

```text
| Variable                 | Default      | Description                                     |
| ------------------------ | ------------ | ----------------------------------------------- |
| `JAEGER_HOST`            | `jaeger`     | Jaeger hostname                                 |
| `JAEGER_UI_PORT`         | `16686`      | Jaeger query port                               |
| `PROMETHEUS_HOST`        | `prometheus` | Prometheus hostname                             |
| `PROMETHEUS_PORT`        | `9090`       | Prometheus query port                           |
| `OPENSEARCH_HOST`        | `opensearch` | OpenSearch hostname                             |
| `OPENSEARCH_PORT`        | `9200`       | OpenSearch port                                 |
| `TEST_SCOPE`             | `minimal`    | `minimal`, `full`, or `agentic`                 |
| `WARMUP_SECONDS`         | `240`        | Max second
```

Second passage, `.github/workflows/run-telemetry-tests.yml:222`:

```text
      - name: Run telemetry tests
        timeout-minutes: 15
        env:
          # Give backends more headroom on slow shared runners before the
          # per-test polls begin; the warmup gate waits for all three backends.
          WARMUP_SECONDS: "300"
          POLL_TIMEOUT: "240"
          WARMUP_PROBE_TIMEOUT: "180"
          PYTEST_ADDOPTS: "--capture=tee-sys --maxfail=1"
        run: make run-telemetry-tests

      - name: Print service logs on failure
        if: failure()
        run: docker compose logs --tail=50

      - name: Stop demo
        if: always()
        run: make stop
```

## R30

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:83`:

```text
Nothing else is required: no CRD, no operator, no storage, no right on the API of
Kubernetes. In the `spring-cloud` mode, config-server needs to reach GitHub, or the
repository set in `configRepository.uri`.
```

Second passage, `charts/petclinic/tests/validate_test.yaml:56`:

```text
  - it: accepts a configuration repository in the spring-cloud mode
    template: templates/validate.yaml
    set:
      mode: spring-cloud
      configRepository.uri: https://example.com/config.git
      configRepository.label: abc
    asserts:
      - notFailedTemplate: {}
```

## R31

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `test/telemetry/README.md:22`:

```text
A session-scoped warmup fixture runs before the per-test checks. It
first drives a few real checkouts through the frontend proxy (the same
endpoints the load generator uses), then waits until Jaeger, Prometheus,
and OpenSearch have all ingested telemetry. The checkouts make
low-frequency services that only emit on the checkout path (e.g. `email`,
`quote`) produce telemetry deterministically instead of depending on the
load generator's task mix landing inside the test window. The probe is
best-effort and controlled by `WARMUP_PROBE_ENABLED` /
`WARMUP_PROBE_CHECKOUTS` (see Environment Variables).
```

Second passage, `test/telemetry/conftest.py:401`:

```text
    Before polling, drive a few real checkouts through the frontend so the
    low-frequency services (email, quote) that only emit on the checkout path
    reliably produce telemetry rather than relying on the load generator's ~6%
    checkout task weight landing inside the test window.
    """
    if WARMUP_PROBE_ENABLED and TEST_SCOPE != "agentic":
        _run_warmup_probe()
    print(f"\nWaiting for backends to be ready (up to {WARMUP_SECONDS}s)...")
    required_probe_log_services = (
        WARMUP_PROBE_LOG_SERVICES
        if WARMUP_PROBE_ENABLED and WARMUP_PROBE_CHECKOUTS > 0
        else ()
    )
    if required_probe_log_services:
        print(
            "Waiting for checkout-path logs in OpenSearch: "
            + ", ".join(required_probe_log_services)
        )
    deadline = time.time() + WARMUP_SECONDS
    backends_ready = False
    last_state = None
    last_error = 
```

## R32

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:83`:

```text
Nothing else is required: no CRD, no operator, no storage, no right on the API of
Kubernetes. In the `spring-cloud` mode, config-server needs to reach GitHub, or the
repository set in `configRepository.uri`.
```

Second passage, `charts/petclinic/values.yaml:42`:

```text
configRepository:
  # configRepository.uri -- Git repository read by config-server, in the `spring-cloud` mode
  # only. Defaults to the one set in its image (spring-petclinic-microservices-config, on
  # GitHub).
  uri: ""
  # configRepository.label -- Branch, tag or commit of the repository, in the `spring-cloud`
  # mode only. Defaults to `main`.
  label: ""
```

## R33

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `test/telemetry/README.md:148`:

```text
- **`.github/workflows/run-telemetry-tests.yml`** - two parallel jobs (full
  and minimal). Triggered on every PR touching `src/`, `test/telemetry/`, or
  core compose files.
- **`.github/workflows/run-agentic-telemetry-tests.yml`** - agentic scope.
  Runs on dependabot PRs automatically; for human PRs it runs after reviewer
  approval. Only fires when `src/agent/`, `src/mcp/`, `src/chatbot/`,
  `src/shared/`, any `compose*.yaml`, `Makefile`, `test/telemetry/`, or
  `.github/workflows/` are modified.
```

Second passage, `.github/workflows/run-agentic-telemetry-tests.yml:6`:

```text
  # Dependency bot PRs (Dependabot, Renovate) only. GitHub Actions does not
  # support actor filters in the on: block, so the gate job below enforces the
  # bot-only rule.
  # Human PRs that touch these paths must be approved first — see
  # pull_request_review below.
  pull_request:
    branches: [main]
    paths:
      - 'src/agent/**'
      - 'src/mcp/**'
      - 'src/chatbot/**'
      - 'src/shared/**'
      - 'compose*.yaml'
      - 'Makefile'
      - 'test/telemetry/**'
      - '.env'
      - '.github/workflows/**'
```

## R34

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/shopping-assistant/README.md:111`:

```text
1. Replace the Google API key placeholder in the shoppingassistant service.
    '''sh
    export GOOGLE_API_KEY=‹google_api_key›
    sed -i "s/GOOGLE_API_KEY_VAL/${GOOGLE_API_KEY}/g" kustomize/components/shopping-assistant/shoppingassistantservice.yaml
    '''
```

Second passage, `helm-chart/values.yaml:232`:

```text
# @TODO: This service is not currently available in Helm.
# https://github.com/GoogleCloudPlatform/microservices-demo/tree/main/kustomize/components/shopping-assistant
shoppingAssistantService:
  create: false
  name: shoppingassistantservice
```

## R35

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/cymbal-branding/README.md:39`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/cymbal-branding
'''
```

Second passage, `kustomize/components/without-loadgenerator/README.md:19`:

```text
'''yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- base
components:
- components/without-loadgenerator
'''
```

## R36

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:39`:

```text
The architecture of `docker-compose.yml`, without replacing its components by features of
Kubernetes: Eureka does the discovery, and Config Server serves the configuration of the
repository.
```

Second passage, `charts/petclinic/values.yaml:4`:

```text
# mode -- Architecture deployed. `kubernetes-native`: Kubernetes replaces config-server and
# discovery-server, which are not deployed. The configuration is in ConfigMaps generated by
# the chart, and the services find each other through the Services of Kubernetes.
# `spring-cloud`: the architecture of docker-compose.yml, with config-server, which reads the
# configuration repository, and Eureka. Both use the same images.
mode: kubernetes-native
```

## R37

Folder: `D:/Development/kbwork/td-g/wiki and D:/Development/GKIF/experiments/estate_d/repos`

The claim as worded by the program: 'lane allocator production': 45 s here; 25 in wiki/configuration.md:63; possible conflict, scope not established

First passage, `handbook/operations/environments.md:16`:

```text
| Service | Production | Staging |
|---|---|---|
| timetable-api | 3 s | 9 s |
| berth-planner | 40 s | 100 s |
| position-listener | 150 s | not installed |
| reservation-api | 7 s | 30 s |
| fare-api | 800 ms | 2200 ms |
| booking-site | 9 s | 20 s |
| checkin-api | 6 s | 11 s |
| lane-allocator | 45 s | 60 s |
| weighbridge-reader | 35 s | not installed |
| crew-roster | 20 s | 55 s |
| notice-sender | 10 s | 24 s |
```

Second passage, `wiki/configuration.md:63`:

```text
| Service | Setting | Production | Staging |
|---|---|---|---|
| [timetable-api](services/timetable-api.md) | `SAILING_LOOKUP_TIMEOUT_SECONDS` | 3 | 9 |
| [berth-planner](services/berth-planner.md) | `BERTH_PLAN_TIMEOUT_SECONDS` | 40 | 100 |
| [position-listener](services/position-listener.md) | `POSITION_FEED_TIMEOUT_SECONDS` | 90 | not installed |
| [reservation-api](services/reservation-api.md) | `RESERVATION_HOLD_TIMEOUT_SECONDS` | 12 | 30 |
| [fare-api](services/fare-api.md) | `FARE_QUOTE_TIMEOUT_MS` | 800 | 2200 |
| [booking-site](services/booking-site.md) | `SITE_BACKEND_TIMEOUT_SECONDS` | 9 | 20 |
| [checkin-api](services/checkin-api.md) | `GATE_SCAN_TIMEOUT_SECONDS` | 6 | 16 |
| [lane-allocator](services/lane-allocator.md) | `LANE_PLAN_TIMEOUT_SECONDS` | 25 | 60 |
| [weighbridge-reader](services/weighbridge-reader.md) | `SCALE_READ_TIMEOUT_SECONDS` | 35 | not installed |
| [crew
```

## R38

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `charts/petclinic/README.md:305`:

```text
'''sh
cd ../.. && docker run --rm -v "$PWD":/repo -w /repo quay.io/helmpack/chart-testing:v3.12.0 ct lint --target-branch main --chart-dirs charts --check-version-increment=false --validate-maintainers=false
'''
```

Second passage, `.github/workflows/helm-lint-test.yml:16`:

```text
  lint-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          # chart-testing compares the charts with the target branch
          fetch-depth: 0
      - uses: azure/setup-helm@v4.3.0
        with:
          # helm plugin install --verify=false, below, only exists since Helm 4
          version: v4.3.2
      - uses: actions/setup-python@v5
        with:
          # yamale, installed by chart-testing-action, still uses ast.Num, removed in Python 3.14
          python-version: "3.13"
      - uses: helm/chart-testing-action@v2.7.0
      - name: Lint (Chart.yaml, YAML, helm lint)
        run: ct lint --target-branch main --chart-dirs charts --check-version-increment=false --validate-maintainers=false
      - name: Grafana files identical to docker/grafana
        # Copies, not symlinks: they work on Windows and in the packaged chart
        run:
```

## R39

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `docs/releasing/README.md:163`:

```text
'''sh
export TAG=vX.Y.Z
export MAJOR_TAG=v0 # Update as needed (v0/v1/v2/...)
git checkout main
git pull --ff-only origin main
git tag -fa "${MAJOR_TAG}" -m "Updating ${MAJOR_TAG} to its most recent release: ${TAG}"
git push --force origin "refs/tags/${MAJOR_TAG}"
'''
```

Second passage, `.github/workflows/tag-release.yaml:70`:

```text
  tag-release:
    runs-on: ubuntu-26.04
    permissions:
      contents: write
    steps:
      - name: Checkout main
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
        with:
          fetch-depth: 2

      - name: Create and push release and major tags if appVersion bumped
        run: |
          set -euo pipefail
          version=$(git diff HEAD~1 HEAD -- helm-chart/Chart.yaml \
            | sed -n 's/^+appVersion:[[:space:]]*"\(v[0-9]\+\.[0-9]\+\.[0-9]\+\)".*/\1/p' \
            | tail -n 1)

          if [[ -z "${version}" ]]; then
            echo "No release vX.Y.Z appVersion update in this commit; skipping tag."
            exit 0
          fi

          git config --global user.name "github-actions[bot]"
          git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"

          if git ls-remote --exit-code --t
```

## R40

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `test/telemetry/README.md:159`:

```text
- **New service**: Add one entry to `SIGNAL_MATRIX` in `services.py`
- **New service edge**: Add one tuple to `SERVICE_EDGES` in `services.py`
- **New backend**: Add a new `test_*.py` file
- **Adjust timeouts**: Set `WARMUP_SECONDS`, `POLL_TIMEOUT`,
  or `WARMUP_PROBE_TIMEOUT` env vars
- **Run single test**: `pytest test_traces.py -k "checkout" -v`
- **Run single edge**: `pytest test_traces_edges.py -k "frontend->cart" -v`
```

Second passage, `test/telemetry/services.py:113`:

```text
def edges_for_scope(scope: str) -> list[tuple[str, str]]:
    """Return the inter-service edges applicable to the given scope."""
    if scope == "full":
        return SERVICE_EDGES
    if scope == "agentic":
        return AGENTIC_EDGES
    return [
        (p, c) for p, c in SERVICE_EDGES
        if p not in FULL_ONLY_SERVICES and c not in FULL_ONLY_SERVICES
    ]
```

## R41

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `src/ad/README.md:65`:

```text
1. **OpenTelemetry SDK** (recommended): `adRequestsCounter`
   (`demo.ad.requests`) is created via `GlobalOpenTelemetry.getMeter(...)`
   and exported to the OTel Collector over OTLP.
2. **Prometheus client library**: `adsServedCounter`
   (`demo_ad_served_total{category}`) is created with the
   `io.prometheus:prometheus-metrics-core` library and exposed on a separate
   HTTP endpoint (`AD_PROMETHEUS_PORT`, default `9465`). The OTel Collector's
   `prometheus/ad` receiver scrapes this endpoint and forwards the metric
   into the same metrics pipeline.
```

Second passage, `src/ad/src/main/java/oteldemo/AdService.java:87`:

```text
  private static final LongCounter adRequestsCounter =
      meter
          .counterBuilder("demo.ad.requests")
          .setDescription("Counts ad requests by request and response type")
          .build();
```

## R42

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/spanner/README.md:98`:

```text
- `SPANNER_INSTANCE`: defaults to `onlineboutique`, unless specified.
- `SPANNER_DATABASE`: defaults to `carts`, unless specified.
- `SPANNER_CONNECTION_STRING`: defaults to `projects/${SPANNER_PROJECT}/instances/${SPANNER_INSTANCE}/databases/${SPANNER_DATABASE}`. If this variable is defined explicitly, all other environment variables will be ignored.
```

Second passage, `src/cartservice/src/cartstore/SpannerCartStore.cs:30`:

```text
        public SpannerCartStore(IConfiguration configuration)
        {
            string spannerProjectId = configuration["SPANNER_PROJECT"];
            string spannerInstanceId = configuration["SPANNER_INSTANCE"];
            string spannerDatabaseId = configuration["SPANNER_DATABASE"];
            string spannerConnectionString = configuration["SPANNER_CONNECTION_STRING"];
            SpannerConnectionStringBuilder builder = new();
            if (!string.IsNullOrEmpty(spannerConnectionString)) {
                builder.DataSource = spannerConnectionString;
                databaseString = builder.ToString();
                Console.WriteLine($"Spanner connection string: ${databaseString}");
                return;
            }
            if (string.IsNullOrEmpty(spannerInstanceId))
                spannerInstanceId = DefaultInstanceName;
            if (string.IsNullOrEmpty(spann
```

## R43

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `README.md:310`:

```text
| Kubernetes-native mode          | Resources  |
|---------------------------------|------------|
| Helm chart                      | [Chart README](charts/petclinic/README.md) and [values](charts/petclinic/values.yaml) |
| Configuration in ConfigMaps     | [`kubernetes` Spring profile](spring-petclinic-api-gateway/src/main/resources/application.yml) and [configuration generated by the chart](charts/petclinic/templates/_config.tpl) |
| Service discovery without Eureka | [`SimpleDiscoveryClient` instances](charts/petclinic/templates/_config.tpl) pointing to the Kubernetes Services |
```

Second passage, `charts/petclinic/values.yaml:4`:

```text
# mode -- Architecture deployed. `kubernetes-native`: Kubernetes replaces config-server and
# discovery-server, which are not deployed. The configuration is in ConfigMaps generated by
# the chart, and the services find each other through the Services of Kubernetes.
# `spring-cloud`: the architecture of docker-compose.yml, with config-server, which reads the
# configuration repository, and Eureka. Both use the same images.
mode: kubernetes-native
```

## R44

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `docs/releasing/README.md:64`:

```text
3. Run `make-release.sh` from the repository root:

   '''sh
   export TAG=vX.Y.Z # New version (e.g. v0.10.8)
   export REPO_PREFIX=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo
   export PROJECT_ID=online-boutique-ci
   ./docs/releasing/make-release.sh
   '''
```

Second passage, `docs/releasing/make-release.sh:31`:

```text
TAG="${TAG:?TAG env variable must be specified}"
REPO_PREFIX="${REPO_PREFIX:?REPO_PREFIX env variable must be specified e.g. us-central1-docker.pkg.dev\/online-boutique-ci\/microservices-demo}"
PROJECT_ID="${PROJECT_ID:?PROJECT_ID env variable must be specified e.g. online-boutique-ci}"
```

## R45

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

The claim as worded by the program: petclinic, version: '0.2.0 !' here; 4.2.0 in probable source charts/petclinic/Chart.yaml:7. The source's line, quoted: "appVersion: '4.2.0'"

First passage, `spring-petclinic-microservices/charts/petclinic/README.md:5`:

```text
![Version: 0.2.0](https://img.shields.io/badge/Version-0.2.0-informational?style=flat-square) ![AppVersion: 4.2.0](https://img.shields.io/badge/AppVersion-4.2.0-informational?style=flat-square)
```

Second passage, `spring-petclinic-microservices/charts/petclinic/Chart.yaml:7`:

```text
apiVersion: v2
name: petclinic
description: Spring PetClinic Microservices on Kubernetes, in kubernetes-native or spring-cloud mode
type: application
version: 0.2.0
# Release of PetClinic the chart is tested with. The images default to latest (image.tag).
appVersion: "4.2.0"
home: https://github.com/spring-petclinic/spring-petclinic-microservices
icon: https://raw.githubusercontent.com/spring-petclinic/spring-petclinic-microservices/main/spring-petclinic-api-gateway/src/main/resources/static/images/pets.png
```

## R46

Folder: `D:/Development/kbwork/td-g/wiki and D:/Development/GKIF/experiments/estate_d/repos`

The claim as worded by the program: port: 10117 here; 10110 in wiki/services/timetable-api.md:26; possible conflict, scope not established

First passage, `sailing-platform/timetable-api/README.md:11`:

```text
timetable-api listens on port 10117. A client that sends more than 6,000 requests per minute is turned away with status 429, and a body of more than 2 MiB with status 413.
```

Second passage, `wiki/services/timetable-api.md:26`:

```text
| | |
|---|---|
| Owner | Wheelhouse, `#wheelhouse` |
| Code | `sailing-platform/timetable-api` (Kotlin) |
| Version | 3.12.0 |
| Port | 10110 |
| Inside the cluster | `http://timetable-api.sailing-platform:10110` |
| Through the proxy | `timetable-api.tolvanes.example` |
| Production | 5 replicas, 768 MiB each |
```

## R47

Folder: `D:/Development/GKIF/bench/data/real/opentelemetry-demo`

First passage, `test/telemetry/README.md:140`:

```text
| Variable                 | Default      | Description                                     |
| ------------------------ | ------------ | ----------------------------------------------- |
| `JAEGER_HOST`            | `jaeger`     | Jaeger hostname                                 |
| `JAEGER_UI_PORT`         | `16686`      | Jaeger query port                               |
| `PROMETHEUS_HOST`        | `prometheus` | Prometheus hostname                             |
| `PROMETHEUS_PORT`        | `9090`       | Prometheus query port                           |
| `OPENSEARCH_HOST`        | `opensearch` | OpenSearch hostname                             |
| `OPENSEARCH_PORT`        | `9200`       | OpenSearch port                                 |
| `TEST_SCOPE`             | `minimal`    | `minimal`, `full`, or `agentic`                 |
| `WARMUP_SECONDS`         | `240`        | Max second
```

Second passage, `test/telemetry/conftest.py:406`:

```text
    Before polling, drive a few real checkouts through the frontend so the
    low-frequency services (email, quote) that only emit on the checkout path
    reliably produce telemetry rather than relying on the load generator's ~6%
    checkout task weight landing inside the test window.
    """
    if WARMUP_PROBE_ENABLED and TEST_SCOPE != "agentic":
        _run_warmup_probe()
    print(f"\nWaiting for backends to be ready (up to {WARMUP_SECONDS}s)...")
    required_probe_log_services = (
        WARMUP_PROBE_LOG_SERVICES
        if WARMUP_PROBE_ENABLED and WARMUP_PROBE_CHECKOUTS > 0
        else ()
    )
    if required_probe_log_services:
        print(
            "Waiting for checkout-path logs in OpenSearch: "
            + ", ".join(required_probe_log_services)
        )
    deadline = time.time() + WARMUP_SECONDS
    backends_ready = False
    last_state = None
    last_error = 
```

## R48

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `.github/release-cluster/README.md:12`:

```text
'''
STATIC_IP_NAME=online-boutique-ip # name hard-coded in: frontend-ingress.yaml
gcloud compute addresses create $STATIC_IP_NAME --global
'''
```

Second passage, `kustomize/components/shopping-assistant/scripts/1_deploy_alloydb_infra.sh:51`:

```text
# Set up needed service connection
gcloud compute addresses create ${ALLOYDB_SERVICE_NAME} \
    --global \
    --purpose=VPC_PEERING \
    --prefix-length=16 \
    --description="Online Boutique Private Services" \
    --network=${ALLOYDB_NETWORK}
```

## R49

Folder: `D:/Development/GKIF/bench/data/real/spring-petclinic-microservices`

First passage, `README.md:141`:

```text
By default the applications are started without the `chaos-monkey` profile. Pass the optional `--chaos-monkey` flag to enable it and interact with Spring Boot Chaos Monkey:
```

Second passage, `scripts/run_all.sh:8`:

```text
usage() {
  echo "Usage: $0 [--chaos-monkey]"
  echo "  --chaos-monkey  Start all apps with the chaos-monkey Spring profile enabled (default: disabled)"
}
```

## R50

Folder: `D:/Development/GKIF/bench/data/real/microservices-demo`

First passage, `kustomize/components/alloydb/README.md:139`:

```text
'''bash
sed -i "s/PROJECT_ID_VAL/${PROJECT_ID}/g" components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_PRIMARY_IP_VAL/${ALLOYDB_PRIMARY_IP}/g" components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_USER_GSA_ID/${ALLOYDB_USER_GSA_ID}/g" components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_DATABASE_NAME_VAL/${ALLOYDB_DATABASE_NAME}/g" components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_TABLE_NAME_VAL/${ALLOYDB_TABLE_NAME}/g" components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_SECRET_NAME_VAL/${ALLOYDB_SECRET_NAME}/g" components/alloydb/kustomization.yaml
'''
```

Second passage, `kustomize/components/shopping-assistant/scripts/1_deploy_alloydb_infra.sh:100`:

```text
# Substitute environment values (alloydb/kustomization.yaml)
sed -i "s/PROJECT_ID_VAL/${PROJECT_ID}/g" kustomize/components/alloydb/kustomization.yaml
sed -i "s/REGION_VAL/${REGION}/g" kustomize/components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_PRIMARY_IP_VAL/${ALLOYDB_PRIMARY_IP}/g" kustomize/components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_USER_GSA_ID/${ALLOYDB_USER_GSA_ID}/g" kustomize/components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_CLUSTER_NAME_VAL/${ALLOYDB_CLUSTER_NAME}/g" kustomize/components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_INSTANCE_NAME_VAL/${ALLOYDB_INSTANCE_NAME}/g" kustomize/components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_CARTS_DATABASE_NAME_VAL/${ALLOYDB_CARTS_DATABASE_NAME}/g" kustomize/components/alloydb/kustomization.yaml
sed -i "s/ALLOYDB_CARTS_TABLE_NAME_VAL/${ALLOYDB_CARTS_TABLE_NAME}/g" kustomize/components/alloydb/kustomizatio
```
