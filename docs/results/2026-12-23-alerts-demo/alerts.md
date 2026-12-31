## Knowledge base alerts

**30 alerts: 5 high, 17 medium, 8 low.** Files without an alert are unverified, not approved.

Scan 1, finished 2026-12-23T12:03:13Z: 126 of 126 entries captured.

1269 doubtful findings are recorded but not listed.

### 1. High: Differs from its declared source

- Where: `wiki/configuration.md:56`
- Reason: `tambrel, production: 30s here; 40s in declared source telemetry/apps/tambrel/k8s/production/configmap.yaml:7`
- Other side: `telemetry/apps/tambrel/k8s/production/configmap.yaml:7`
- Finding: `d9a8873e56d60325`

<details><summary>Both passages</summary>

Here, `wiki/configuration.md:56`:

```text
| Service | Setting | Production | Staging |
|---|---|---|---|
| [tambrel](services/tambrel.md) | `INTAKE_REQUEST_DEADLINE` | 30s | 90s |
| [skerrow](services/skerrow.md) | `CHECK_STEP_DEADLINE` | 45s | – |
| [ostwick](services/ostwick.md) | `ARCHIVE_QUERY_DEADLINE` | 2s | 6s |
| [brackle](services/brackle.md) | `TARIFF_LOOKUP_TIMEOUT` | 750ms | 2000ms |
| [corvane](services/corvane.md) | `INVOICE_RUN_DEADLINE` | 25s | 75s |
| [wendle](services/wendle.md) | `MATCH_BATCH_DEADLINE` | 90s | – |
| [dunmere](services/dunmere.md) | `PORTAL_UPSTREAM_DEADLINE` | 10s | 28s |
| [yarrick](services/yarrick.md) | `VISIT_PLAN_DEADLINE` | 18s | 55s |
| [lathby](services/lathby.md) | `VALVE_ACK_DEADLINE` | 60s | 20s |
| [mossop](services/mossop.md) | `ALARM_SEND_DEADLINE` | 5s | 12s |
| [fenwright](services/fenwright.md) | `LETTER_RENDER_DEADLINE` | 35s | 120s |
```

Other side, `telemetry/apps/tambrel/k8s/production/configmap.yaml:7`:

```text
data:
  INTAKE_REQUEST_DEADLINE: 40s
  RETRY_LIMIT: "0"
  MAX_BODY_SIZE: 10Mi
  RATE_LIMIT_PER_MINUTE: "7200"
  LOG_LEVEL: warn
  OSTWICK_ADDR: http://ostwick.telemetry.svc.cluster.local:8131
```

</details>

### 2. High: Differs from its declared source

- Where: `wiki/configuration.md:57`
- Reason: `skerrow, production: 45s here; 70s in declared source telemetry/apps/skerrow/k8s/production/configmap.yaml:7`
- Other side: `telemetry/apps/skerrow/k8s/production/configmap.yaml:7`
- Finding: `3956d52175a43765`

<details><summary>Both passages</summary>

Here, `wiki/configuration.md:57`:

```text
| Service | Setting | Production | Staging |
|---|---|---|---|
| [tambrel](services/tambrel.md) | `INTAKE_REQUEST_DEADLINE` | 30s | 90s |
| [skerrow](services/skerrow.md) | `CHECK_STEP_DEADLINE` | 45s | – |
| [ostwick](services/ostwick.md) | `ARCHIVE_QUERY_DEADLINE` | 2s | 6s |
| [brackle](services/brackle.md) | `TARIFF_LOOKUP_TIMEOUT` | 750ms | 2000ms |
| [corvane](services/corvane.md) | `INVOICE_RUN_DEADLINE` | 25s | 75s |
| [wendle](services/wendle.md) | `MATCH_BATCH_DEADLINE` | 90s | – |
| [dunmere](services/dunmere.md) | `PORTAL_UPSTREAM_DEADLINE` | 10s | 28s |
| [yarrick](services/yarrick.md) | `VISIT_PLAN_DEADLINE` | 18s | 55s |
| [lathby](services/lathby.md) | `VALVE_ACK_DEADLINE` | 60s | 20s |
| [mossop](services/mossop.md) | `ALARM_SEND_DEADLINE` | 5s | 12s |
| [fenwright](services/fenwright.md) | `LETTER_RENDER_DEADLINE` | 35s | 120s |
```

Other side, `telemetry/apps/skerrow/k8s/production/configmap.yaml:7`:

```text
data:
  CHECK_STEP_DEADLINE: 70s
  RETRY_LIMIT: "6"
  LOG_LEVEL: warn
  OSTWICK_ADDR: http://ostwick.telemetry.svc.cluster.local:8131
  MOSSOP_ADDR: http://mossop.field-work.svc.cluster.local:9337
```

</details>

### 3. High: Differs from its declared source

- Where: `wiki/configuration.md:60`
- Reason: `corvane, staging: 75s here; 50s in declared source billing/deploy/staging/corvane-settings.yaml:7`
- Other side: `billing/deploy/staging/corvane-settings.yaml:7`
- Finding: `869bbee37ac85c16`

<details><summary>Both passages</summary>

Here, `wiki/configuration.md:60`:

```text
| Service | Setting | Production | Staging |
|---|---|---|---|
| [tambrel](services/tambrel.md) | `INTAKE_REQUEST_DEADLINE` | 30s | 90s |
| [skerrow](services/skerrow.md) | `CHECK_STEP_DEADLINE` | 45s | – |
| [ostwick](services/ostwick.md) | `ARCHIVE_QUERY_DEADLINE` | 2s | 6s |
| [brackle](services/brackle.md) | `TARIFF_LOOKUP_TIMEOUT` | 750ms | 2000ms |
| [corvane](services/corvane.md) | `INVOICE_RUN_DEADLINE` | 25s | 75s |
| [wendle](services/wendle.md) | `MATCH_BATCH_DEADLINE` | 90s | – |
| [dunmere](services/dunmere.md) | `PORTAL_UPSTREAM_DEADLINE` | 10s | 28s |
| [yarrick](services/yarrick.md) | `VISIT_PLAN_DEADLINE` | 18s | 55s |
| [lathby](services/lathby.md) | `VALVE_ACK_DEADLINE` | 60s | 20s |
| [mossop](services/mossop.md) | `ALARM_SEND_DEADLINE` | 5s | 12s |
| [fenwright](services/fenwright.md) | `LETTER_RENDER_DEADLINE` | 35s | 120s |
```

Other side, `billing/deploy/staging/corvane-settings.yaml:7`:

```text
data:
  INVOICE_RUN_DEADLINE: 50s
  RETRY_LIMIT: "5"
  MAX_BODY_SIZE: 4Mi
  LOG_LEVEL: debug
  BRACKLE_ADDR: http://brackle.billing.svc.cluster.local:8236
  OSTWICK_ADDR: http://ostwick.telemetry.svc.cluster.local:8131
  FENWRIGHT_ADDR: http://fenwright.fenwright.svc.cluster.local:8460
```

</details>

### 4. High: Differs from its declared source

- Where: `wiki/services/lathby.md:33`
- Reason: `lathby, memory limit: 256Mi here; 320 MiB in declared source field-work/services/lathby/manifests/production.yaml:46`
- Other side: `field-work/services/lathby/manifests/production.yaml:46`
- Finding: `fb8b41a3cd7cc19b`

<details><summary>Both passages</summary>

Here, `wiki/services/lathby.md:33`:

```text
| | |
|---|---|
| Owner | crew-thimble |
| Port | 9322 |
| Release | 5.2.6 |
| Time limit (`VALVE_ACK_DEADLINE`) | 60s production, 20s staging |
| Retries | none, on purpose |
| Largest body | 2 MiB |
| Rate limit | none configured |
| Copies | 3 production, 1 staging |
| Memory limit | 256Mi per copy |
```

Other side, `field-work/services/lathby/manifests/production.yaml:46`:

```text
  template:
    metadata:
      labels:
        app.kubernetes.io/name: lathby
        app.kubernetes.io/version: 5.2.6
    spec:
      containers:
        - name: main
          image: images.orlebeck.example/field-work/lathby:5.2.6
          envFrom:
            - configMapRef:
                name: lathby-settings
          ports:
            - name: http
              containerPort: 9322
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              memory: 320Mi
```

</details>

### 5. High: Differs from its declared source

- Where: `wiki/services/yarrick.md:43`
- Reason: `yarrick, dependencies: no mossop here; mossop in declared source field-work/services/yarrick/manifests/production.yaml:13`
- Other side: `field-work/services/yarrick/manifests/production.yaml:13`
- Finding: `8f7f5f1a833f1495`

<details><summary>Both passages</summary>

Here, `wiki/services/yarrick.md:43`:

```text
- Calls: [fenwright](fenwright.md).
- Called by: [dunmere](dunmere.md).
- **Must never call [corvane](corvane.md).** See [forbidden calls](../service-dependencies.md#forbidden-calls).
```

Other side, `field-work/services/yarrick/manifests/production.yaml:13`:

```text
data:
  VISIT_PLAN_DEADLINE: 18s
  RETRY_LIMIT: "3"
  MAX_BODY_SIZE: 5Mi
  RATE_LIMIT_PER_MINUTE: "360"
  LOG_LEVEL: warn
  FENWRIGHT_ADDR: http://fenwright.fenwright.svc.cluster.local:8460
  MOSSOP_ADDR: http://mossop.field-work.svc.cluster.local:9337
```

</details>

### 6. Medium: Differs from its probable source

- Where: `wiki/api-reference.md:40`
- Reason: `brackle, port: 8230 here; 8236 in probable source billing/deploy/prod/brackle-service.yaml:11`
- Other side: `billing/deploy/prod/brackle-service.yaml:11`
- Finding: `5841a650a37dd0ba`

<details><summary>Both passages</summary>

Here, `wiki/api-reference.md:40`:

```text
| Service | Port | Method and path | Success | 503 code |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | 8110 | `POST /api/v1/meter-readings` | 201 | TAM-E17 |
| | | `GET /api/v1/meter-readings/{reading_id}` | 200 | |
| [ostwick](services/ostwick.md) | 8131 | `POST /api/v3/archive-entries` | 201 | OST-E09 |
| | | `GET /api/v3/archive-entries/{entry_id}` | 200 | |
| [brackle](services/brackle.md) | 8230 | `POST /api/v2/tariff-tables` | 201 | BRK-E44 |
| | | `GET /api/v2/tariff-tables/{table_id}` | 200 | |
| [corvane](services/corvane.md) | 8242 | `POST /api/v4/invoices` | 201 | CRV-E60 |
| | | `GET /api/v4/invoices/{invoice_no}` | 200 | |
| | | `DELETE /api/v4/invoices/{invoice_no}/draft` | 204 | |
| [dunmere](services/dunmere.md) | 3070 | `POST /api/v6/portal-logins` | 201 | DUN-E05 |
| | | `GET /api/v6/portal-logins/{login_id}` | 200 | |
| | | `DELETE /api/v6/portal-logins/{login_id}` | 204 | |
| [yarrick](services/yarrick.md) | 9310 | `POST /api/v2/field-visits` | 201 | YAR-E81 |
| | | `GET /api/v2/field-visits/{visit_id}` | 200 | |
| | | `DELETE /api/v2/field-visits/{visit_id}` | 204 | |
| [lathby](services/lathby.md) | 9322 | `POST /api/v5/valve-orders` | 201 | LAT-E92 |
| | | `GET /api/v5/valve-orders/{order_id}` | 200 | |
| [fenwright](services/fenwright.md) | 8460 | `POST /api/v3/letters` | 201 | FEN-E33 |
| | | `GET /api/v3/letters/{letter_id}` | 200 | |
```

Other side, `billing/deploy/prod/brackle-service.yaml:11`:

```text
  ports:
    - name: http
      port: 8236
      targetPort: http
```

</details>

### 7. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:52`
- Reason: `tambrel production: 30s here; 40s in probable source platform/handbook/patience.md:13`
- Other side: `platform/handbook/patience.md:13`
- Finding: `fb81c8695bfcb8dd`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:52`:

```text
| Service | Production | Staging | Retries after a failed call | Code when exceeded |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | 30s | 90s | none | TAM-E17 |
| [skerrow](services/skerrow.md) | 45s | not run there | up to 6 | SKR-E21 |
| [ostwick](services/ostwick.md) | 2s | 6s | not configured | OST-E09 |
| [brackle](services/brackle.md) | 750ms | 2000ms | up to 2 | BRK-E44 |
| [corvane](services/corvane.md) | 25s | 75s | up to 5 | CRV-E60 |
| [wendle](services/wendle.md) | 90s | not run there | none | WEN-E73 |
| [dunmere](services/dunmere.md) | 10s | 28s | up to 2 | DUN-E05 |
| [yarrick](services/yarrick.md) | 18s | 55s | up to 3 | YAR-E81 |
| [lathby](services/lathby.md) | 60s | **20s** | none | LAT-E92 |
| [mossop](services/mossop.md) | 5s | 12s | up to 8 | MOS-E26 |
| [fenwright](services/fenwright.md) | 35s | 120s | up to 4 | FEN-E33 |
```

Other side, `platform/handbook/patience.md:13`:

```text
| Program | Time limit in production | Time limit in staging |
|---|---|---|
| tambrel | 40s | 90s |
| skerrow | 70s | not run there |
| ostwick | 2s | 6s |
| brackle | 750ms | 2000ms |
| corvane | 25s | 50s |
| wendle | 90s | not run there |
| dunmere | 6s | 28s |
| yarrick | 18s | 55s |
| lathby | 60s | 20s |
| mossop | 5s | 12s |
| fenwright | 35s | 120s |
```

</details>

### 8. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:53`
- Reason: `skerrow production: 45s here; 70s in probable source platform/handbook/patience.md:14`
- Other side: `platform/handbook/patience.md:14`
- Finding: `bb098a7c577985de`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:53`:

```text
| Service | Production | Staging | Retries after a failed call | Code when exceeded |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | 30s | 90s | none | TAM-E17 |
| [skerrow](services/skerrow.md) | 45s | not run there | up to 6 | SKR-E21 |
| [ostwick](services/ostwick.md) | 2s | 6s | not configured | OST-E09 |
| [brackle](services/brackle.md) | 750ms | 2000ms | up to 2 | BRK-E44 |
| [corvane](services/corvane.md) | 25s | 75s | up to 5 | CRV-E60 |
| [wendle](services/wendle.md) | 90s | not run there | none | WEN-E73 |
| [dunmere](services/dunmere.md) | 10s | 28s | up to 2 | DUN-E05 |
| [yarrick](services/yarrick.md) | 18s | 55s | up to 3 | YAR-E81 |
| [lathby](services/lathby.md) | 60s | **20s** | none | LAT-E92 |
| [mossop](services/mossop.md) | 5s | 12s | up to 8 | MOS-E26 |
| [fenwright](services/fenwright.md) | 35s | 120s | up to 4 | FEN-E33 |
```

Other side, `platform/handbook/patience.md:14`:

```text
| Program | Time limit in production | Time limit in staging |
|---|---|---|
| tambrel | 40s | 90s |
| skerrow | 70s | not run there |
| ostwick | 2s | 6s |
| brackle | 750ms | 2000ms |
| corvane | 25s | 50s |
| wendle | 90s | not run there |
| dunmere | 6s | 28s |
| yarrick | 18s | 55s |
| lathby | 60s | 20s |
| mossop | 5s | 12s |
| fenwright | 35s | 120s |
```

</details>

### 9. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:56`
- Reason: `corvane staging: 75s here; 50s in probable source platform/handbook/patience.md:17`
- Other side: `platform/handbook/patience.md:17`
- Finding: `62a5f42f9ec57a8d`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:56`:

```text
| Service | Production | Staging | Retries after a failed call | Code when exceeded |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | 30s | 90s | none | TAM-E17 |
| [skerrow](services/skerrow.md) | 45s | not run there | up to 6 | SKR-E21 |
| [ostwick](services/ostwick.md) | 2s | 6s | not configured | OST-E09 |
| [brackle](services/brackle.md) | 750ms | 2000ms | up to 2 | BRK-E44 |
| [corvane](services/corvane.md) | 25s | 75s | up to 5 | CRV-E60 |
| [wendle](services/wendle.md) | 90s | not run there | none | WEN-E73 |
| [dunmere](services/dunmere.md) | 10s | 28s | up to 2 | DUN-E05 |
| [yarrick](services/yarrick.md) | 18s | 55s | up to 3 | YAR-E81 |
| [lathby](services/lathby.md) | 60s | **20s** | none | LAT-E92 |
| [mossop](services/mossop.md) | 5s | 12s | up to 8 | MOS-E26 |
| [fenwright](services/fenwright.md) | 35s | 120s | up to 4 | FEN-E33 |
```

Other side, `platform/handbook/patience.md:17`:

```text
| Program | Time limit in production | Time limit in staging |
|---|---|---|
| tambrel | 40s | 90s |
| skerrow | 70s | not run there |
| ostwick | 2s | 6s |
| brackle | 750ms | 2000ms |
| corvane | 25s | 50s |
| wendle | 90s | not run there |
| dunmere | 6s | 28s |
| yarrick | 18s | 55s |
| lathby | 60s | 20s |
| mossop | 5s | 12s |
| fenwright | 35s | 120s |
```

</details>

### 10. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:58`
- Reason: `dunmere production: 10s here; 6s in probable source platform/handbook/patience.md:19`
- Other side: `platform/handbook/patience.md:19`
- Finding: `02cb6db519d767bb`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:58`:

```text
| Service | Production | Staging | Retries after a failed call | Code when exceeded |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | 30s | 90s | none | TAM-E17 |
| [skerrow](services/skerrow.md) | 45s | not run there | up to 6 | SKR-E21 |
| [ostwick](services/ostwick.md) | 2s | 6s | not configured | OST-E09 |
| [brackle](services/brackle.md) | 750ms | 2000ms | up to 2 | BRK-E44 |
| [corvane](services/corvane.md) | 25s | 75s | up to 5 | CRV-E60 |
| [wendle](services/wendle.md) | 90s | not run there | none | WEN-E73 |
| [dunmere](services/dunmere.md) | 10s | 28s | up to 2 | DUN-E05 |
| [yarrick](services/yarrick.md) | 18s | 55s | up to 3 | YAR-E81 |
| [lathby](services/lathby.md) | 60s | **20s** | none | LAT-E92 |
| [mossop](services/mossop.md) | 5s | 12s | up to 8 | MOS-E26 |
| [fenwright](services/fenwright.md) | 35s | 120s | up to 4 | FEN-E33 |
```

Other side, `platform/handbook/patience.md:19`:

```text
| Program | Time limit in production | Time limit in staging |
|---|---|---|
| tambrel | 40s | 90s |
| skerrow | 70s | not run there |
| ostwick | 2s | 6s |
| brackle | 750ms | 2000ms |
| corvane | 25s | 50s |
| wendle | 90s | not run there |
| dunmere | 6s | 28s |
| yarrick | 18s | 55s |
| lathby | 60s | 20s |
| mossop | 5s | 12s |
| fenwright | 35s | 120s |
```

</details>

### 11. Medium: Differs from its probable source

- Where: `wiki/platform-overview.md:33`
- Reason: `brackle, port: 8230 here; 8236 in probable source billing/deploy/prod/brackle-service.yaml:11`
- Other side: `billing/deploy/prod/brackle-service.yaml:11`
- Finding: `66bb92eae5340e77`

<details><summary>Both passages</summary>

Here, `wiki/platform-overview.md:33`:

```text
| Service | What it does | Crew | Repository | Port |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | Takes in meter readings | lantern | `telemetry` | 8110 |
| [skerrow](services/skerrow.md) | Checks readings for the impossible | lantern | `telemetry` | 8124 |
| [ostwick](services/ostwick.md) | Archive of all readings | lantern | `telemetry` | 8131 |
| [brackle](services/brackle.md) | Tariffs | bramble | `billing` | 8230 |
| [corvane](services/corvane.md) | Invoices | bramble | `billing` | 8242 |
| [wendle](services/wendle.md) | Matches bank payments to invoices | bramble | `billing` | 8255 |
| [dunmere](services/dunmere.md) | Customer portal | cobalt | `dunmere` | 3070 |
| [yarrick](services/yarrick.md) | Plans fitters' visits | thimble | `field-work` | 9310 |
| [lathby](services/lathby.md) | Opens and closes street valves | thimble | `field-work` | 9322 |
| [mossop](services/mossop.md) | Raises alarms | gannet | `field-work` | 9337 |
| [fenwright](services/fenwright.md) | Makes letters | gannet | `fenwright` | 8460 |
```

Other side, `billing/deploy/prod/brackle-service.yaml:11`:

```text
  ports:
    - name: http
      port: 8236
      targetPort: http
```

</details>

### 12. Medium: Differs from its probable source

- Where: `wiki/service-dependencies.md:34`
- Reason: `yarrick, dependencies: no mossop here; mossop in probable source field-work/services/yarrick/manifests/production.yaml:13`
- Other side: `field-work/services/yarrick/manifests/production.yaml:13`
- Finding: `9b89b1f74845671e`

<details><summary>Both passages</summary>

Here, `wiki/service-dependencies.md:34`:

```text
| Service | Calls | Is called by |
|---|---|---|
| [tambrel](services/tambrel.md) | ostwick | dunmere |
| [skerrow](services/skerrow.md) | ostwick, mossop | – |
| [ostwick](services/ostwick.md) | – | tambrel, skerrow, corvane |
| [brackle](services/brackle.md) | – | corvane |
| [corvane](services/corvane.md) | brackle, ostwick, fenwright | wendle, dunmere |
| [wendle](services/wendle.md) | corvane | – |
| [dunmere](services/dunmere.md) | corvane, tambrel, yarrick | – |
| [yarrick](services/yarrick.md) | fenwright | dunmere |
| [lathby](services/lathby.md) | mossop | – |
| [mossop](services/mossop.md) | fenwright | skerrow, lathby |
| [fenwright](services/fenwright.md) | – | corvane, yarrick, mossop |
```

Other side, `field-work/services/yarrick/manifests/production.yaml:13`:

```text
data:
  VISIT_PLAN_DEADLINE: 18s
  RETRY_LIMIT: "3"
  MAX_BODY_SIZE: 5Mi
  RATE_LIMIT_PER_MINUTE: "360"
  LOG_LEVEL: warn
  FENWRIGHT_ADDR: http://fenwright.fenwright.svc.cluster.local:8460
  MOSSOP_ADDR: http://mossop.field-work.svc.cluster.local:9337
```

</details>

### 13. Medium: Differs from its probable source

- Where: `wiki/services/brackle.md:24`
- Reason: `port: 8230 here; 8236 in probable source billing/brackle/README.md:13`
- Other side: `billing/brackle/README.md:13`
- Finding: `0d9d212e1c37b189`

<details><summary>Both passages</summary>

Here, `wiki/services/brackle.md:24`:

```text
| | |
|---|---|
| Owner | crew-bramble |
| Port | 8230 |
| Release | 2.0.8 |
| Time limit (`TARIFF_LOOKUP_TIMEOUT`) | 750ms production, 2000ms staging |
| Retries | up to 2 |
| Largest body | 1 MiB |
| Rate limit | 2700 requests a minute |
| Copies | 2 production, 1 staging |
| Memory limit | 384Mi per copy |
```

Other side, `billing/brackle/README.md:13`:

```text
`POST /api/v2/tariff-tables` creates, `GET /api/v2/tariff-tables/{table_id}` fetches. It answers on port 8236. Please stay below 2,700 requests a minute.
```

</details>

### 14. Medium: Differs from its probable source

- Where: `wiki/services/fenwright.md:30`
- Reason: `retries: 4 here; 0 in probable source fenwright/chart/production/settings.yaml:8`
- Other side: `fenwright/chart/production/settings.yaml:8`
- Finding: `0e3bea17401a76a2`

<details><summary>Both passages</summary>

Here, `wiki/services/fenwright.md:30`:

```text
| | |
|---|---|
| Owner | crew-gannet |
| Port | 8460 |
| Release | 3.0.5 |
| Time limit (`LETTER_RENDER_DEADLINE`) | 35s production, 120s staging |
| Retries | up to 4 |
| Largest body | 20 MiB |
| Rate limit | 240 requests a minute |
| Copies | 2 production, 1 staging |
| Memory limit | 2304Mi per copy |
```

Other side, `fenwright/chart/production/settings.yaml:8`:

```text
data:
  LETTER_RENDER_DEADLINE: 35s
  RETRY_LIMIT: "0"
  MAX_BODY_SIZE: 20Mi
  RATE_LIMIT_PER_MINUTE: "240"
  LOG_LEVEL: warn
```

</details>

### 15. Medium: Differs from its probable source

- Where: `wiki/services/fenwright.md:30`
- Reason: `retries: 4 here; 0 in probable source fenwright/chart/staging/settings.yaml:8`
- Other side: `fenwright/chart/staging/settings.yaml:8`
- Finding: `f0b7f2cd5943b9f9`

<details><summary>Both passages</summary>

Here, `wiki/services/fenwright.md:30`:

```text
| | |
|---|---|
| Owner | crew-gannet |
| Port | 8460 |
| Release | 3.0.5 |
| Time limit (`LETTER_RENDER_DEADLINE`) | 35s production, 120s staging |
| Retries | up to 4 |
| Largest body | 20 MiB |
| Rate limit | 240 requests a minute |
| Copies | 2 production, 1 staging |
| Memory limit | 2304Mi per copy |
```

Other side, `fenwright/chart/staging/settings.yaml:8`:

```text
data:
  LETTER_RENDER_DEADLINE: 120s
  RETRY_LIMIT: "0"
  MAX_BODY_SIZE: 20Mi
  RATE_LIMIT_PER_MINUTE: "240"
  LOG_LEVEL: debug
```

</details>

### 16. Medium: Differs from its probable source

- Where: `wiki/services/mossop.md:23`
- Reason: `release: 0.9.12 here; 0.10.1 in probable source field-work/services/mossop/README.md:8`
- Other side: `field-work/services/mossop/README.md:8`
- Finding: `d2e384e55a12de03`

<details><summary>Both passages</summary>

Here, `wiki/services/mossop.md:23`:

```text
| | |
|---|---|
| Owner | crew-gannet (although the code is in the `field-work` repository) |
| Port | 9337 |
| Release | 0.9.12 |
| Time limit (`ALARM_SEND_DEADLINE`) | 5s production, 12s staging |
| Retries | up to 8 |
| Body and rate limits | none configured |
| Copies | 5 production, 1 staging |
| Memory limit | 448Mi per copy |
```

Other side, `field-work/services/mossop/README.md:8`:

```text
| Port | Release | Crew |
|---|---|---|
| 9337 | 0.10.1 | crew-gannet |
```

</details>

### 17. Medium: Differs from its probable source

- Where: `wiki/services/ostwick.md:30`
- Reason: `rate limit: 150 here; 9000 in probable source telemetry/apps/ostwick/k8s/production/configmap.yaml:9`
- Other side: `telemetry/apps/ostwick/k8s/production/configmap.yaml:9`
- Finding: `10bdd4675a723302`

<details><summary>Both passages</summary>

Here, `wiki/services/ostwick.md:30`:

```text
| | |
|---|---|
| Owner | crew-lantern |
| Port | 8131 |
| Release | 3.5.1 |
| Time limit (`ARCHIVE_QUERY_DEADLINE`) | 2s production, 6s staging |
| Retries | none configured (it calls no other service) |
| Largest body | 16 MiB |
| Rate limit | 9000 requests a minute per sender (150 a second, counted over a minute) |
| Copies | 4 production, 1 staging |
| Memory limit | 4096Mi per copy |
```

Other side, `telemetry/apps/ostwick/k8s/production/configmap.yaml:9`:

```text
data:
  ARCHIVE_QUERY_DEADLINE: 2s
  MAX_BODY_SIZE: 16Mi
  RATE_LIMIT_PER_MINUTE: "9000"
  LOG_LEVEL: warn
```

</details>

### 18. Medium: Differs from its probable source

- Where: `wiki/services/ostwick.md:30`
- Reason: `rate limit: 150 here; 9000 in probable source telemetry/apps/ostwick/k8s/staging/configmap.yaml:9`
- Other side: `telemetry/apps/ostwick/k8s/staging/configmap.yaml:9`
- Finding: `e87f6c0a3bd92746`

<details><summary>Both passages</summary>

Here, `wiki/services/ostwick.md:30`:

```text
| | |
|---|---|
| Owner | crew-lantern |
| Port | 8131 |
| Release | 3.5.1 |
| Time limit (`ARCHIVE_QUERY_DEADLINE`) | 2s production, 6s staging |
| Retries | none configured (it calls no other service) |
| Largest body | 16 MiB |
| Rate limit | 9000 requests a minute per sender (150 a second, counted over a minute) |
| Copies | 4 production, 1 staging |
| Memory limit | 4096Mi per copy |
```

Other side, `telemetry/apps/ostwick/k8s/staging/configmap.yaml:9`:

```text
data:
  ARCHIVE_QUERY_DEADLINE: 6s
  MAX_BODY_SIZE: 16Mi
  RATE_LIMIT_PER_MINUTE: "9000"
  LOG_LEVEL: debug
```

</details>

### 19. Medium: Differs from its probable source

- Where: `wiki/services/skerrow.md:23`
- Reason: `time limit check step: 45s here; 70s in probable source telemetry/apps/skerrow/OPERATIONS.md:5; the only duration in both passages`
- Other side: `telemetry/apps/skerrow/OPERATIONS.md:5`
- Finding: `3dd7aa69286c5404`

<details><summary>Both passages</summary>

Here, `wiki/services/skerrow.md:23`:

```text
| | |
|---|---|
| Owner | crew-lantern |
| Port | 8124 |
| Release | 0.23.0 |
| Time limit (`CHECK_STEP_DEADLINE`) | 45s per step in production |
| Retries | up to 6 |
| Body and rate limits | none configured |
| Copies | 3 in production |
| Memory limit | 1792Mi per copy |
| Staging | not run there: staging has no readings worth checking |
```

Other side, `telemetry/apps/skerrow/OPERATIONS.md:5`:

```text
One step may take 70s in production. We do not run skerrow in staging; there are no readings there worth checking. The setting is `CHECK_STEP_DEADLINE` in the ConfigMap.
```

</details>

### 20. Medium: Differs from its probable source

- Where: `wiki/services/tambrel.md:26`
- Reason: `release: 1.14.2 here; 1.15.0 in probable source telemetry/apps/tambrel/README.md:5`
- Other side: `telemetry/apps/tambrel/README.md:5`
- Finding: `270250014f4c1092`

<details><summary>Both passages</summary>

Here, `wiki/services/tambrel.md:26`:

```text
| | |
|---|---|
| Owner | crew-lantern |
| Port | 8110 |
| Release | 1.14.2 |
| Time limit (`INTAKE_REQUEST_DEADLINE`) | 30s production, 90s staging |
| Retries | none |
| Largest body | 10 MiB |
| Rate limit | 7200 requests a minute per sender (120 a second, counted over a minute) |
| Copies | 9 production, 1 staging |
| Memory limit | 640Mi per copy |
```

Other side, `telemetry/apps/tambrel/README.md:5`:

```text
Crew: Lantern · Port: 8110 · Release: 1.15.0
```

</details>

### 21. Medium: Differs from its probable source

- Where: `wiki/services/tambrel.md:30`
- Reason: `rate limit: 120 here; 7200 in probable source telemetry/apps/tambrel/k8s/production/configmap.yaml:10`
- Other side: `telemetry/apps/tambrel/k8s/production/configmap.yaml:10`
- Finding: `e3dba1dc66107747`

<details><summary>Both passages</summary>

Here, `wiki/services/tambrel.md:30`:

```text
| | |
|---|---|
| Owner | crew-lantern |
| Port | 8110 |
| Release | 1.14.2 |
| Time limit (`INTAKE_REQUEST_DEADLINE`) | 30s production, 90s staging |
| Retries | none |
| Largest body | 10 MiB |
| Rate limit | 7200 requests a minute per sender (120 a second, counted over a minute) |
| Copies | 9 production, 1 staging |
| Memory limit | 640Mi per copy |
```

Other side, `telemetry/apps/tambrel/k8s/production/configmap.yaml:10`:

```text
data:
  INTAKE_REQUEST_DEADLINE: 40s
  RETRY_LIMIT: "0"
  MAX_BODY_SIZE: 10Mi
  RATE_LIMIT_PER_MINUTE: "7200"
  LOG_LEVEL: warn
  OSTWICK_ADDR: http://ostwick.telemetry.svc.cluster.local:8131
```

</details>

### 22. Medium: Differs from its probable source

- Where: `wiki/services/tambrel.md:30`
- Reason: `rate limit: 120 here; 7200 in probable source telemetry/apps/tambrel/k8s/staging/configmap.yaml:10`
- Other side: `telemetry/apps/tambrel/k8s/staging/configmap.yaml:10`
- Finding: `ea0bdb88edfc8444`

<details><summary>Both passages</summary>

Here, `wiki/services/tambrel.md:30`:

```text
| | |
|---|---|
| Owner | crew-lantern |
| Port | 8110 |
| Release | 1.14.2 |
| Time limit (`INTAKE_REQUEST_DEADLINE`) | 30s production, 90s staging |
| Retries | none |
| Largest body | 10 MiB |
| Rate limit | 7200 requests a minute per sender (120 a second, counted over a minute) |
| Copies | 9 production, 1 staging |
| Memory limit | 640Mi per copy |
```

Other side, `telemetry/apps/tambrel/k8s/staging/configmap.yaml:10`:

```text
data:
  INTAKE_REQUEST_DEADLINE: 90s
  RETRY_LIMIT: "0"
  MAX_BODY_SIZE: 10Mi
  RATE_LIMIT_PER_MINUTE: "7200"
  LOG_LEVEL: debug
  OSTWICK_ADDR: http://ostwick.telemetry.svc.cluster.local:8131
```

</details>

### 23. Low: Two passages disagree (probable link)

- Where: `fenwright/docs/operations.md:13`
- Reason: `'2 copies' here; '7 copies' in a near copy of this passage, dunmere/docs/operations.md:13; which is right is not known; 1 more difference`
- Other side: `dunmere/docs/operations.md:13`
- Differs: `2 copies` here; `7 copies` there
- Differs: `limit is 2304Mi` here; `limit is 576Mi` there
- Finding: `d7d183fd93b60931`

<details><summary>Both passages</summary>

Here, `fenwright/docs/operations.md:13`:

```text
2 copies run in production. The memory limit is 2304Mi per copy, and it has been reached twice, both times because of a leak and not because of traffic.
```

Other side, `dunmere/docs/operations.md:13`:

```text
7 copies run in production. The memory limit is 576Mi per copy, and it has been reached twice, both times because of a leak and not because of traffic.
```

</details>

### 24. Low: Two passages disagree (probable link)

- Where: `field-work/services/lathby/doc/when-it-breaks.md:11`
- Reason: `'up the Thimble crew' here; 'up the Gannet crew' in a near copy of this passage, field-work/services/mossop/doc/when-it-breaks.md:11; which is right is not known`
- Other side: `field-work/services/mossop/doc/when-it-breaks.md:11`
- Differs: `up the Thimble crew` here; `up the Gannet crew` there
- Finding: `e16a7f83b35b8749`

<details><summary>Both passages</summary>

Here, `field-work/services/lathby/doc/when-it-breaks.md:11`:

```text
If you are stuck, wake up the Thimble crew.
```

Other side, `field-work/services/mossop/doc/when-it-breaks.md:11`:

```text
If you are stuck, wake up the Gannet crew.
```

</details>

### 25. Low: Two passages disagree (probable link)

- Where: `platform/handbook/releases.md:9`
- Reason: `'three in the afternoon' here; '15:00' in a near copy of this passage, wiki/releases.md:49; which is right is not known`
- Other side: `wiki/releases.md:49`
- Differs: `three in the afternoon` here; `15:00` there
- Finding: `7b25745b02e47673`

<details><summary>Both passages</summary>

Here, `platform/handbook/releases.md:9`:

```text
Anyone may release on any working day before three in the afternoon.
```

Other side, `wiki/releases.md:49`:

```text
Anyone may release, on any working day, **before 15:00**.
```

</details>

### 26. Low: Two passages disagree (probable link)

- Where: `telemetry/apps/ostwick/OPERATIONS.md:7`
- Reason: `'Production has 4 copies' here; 'Production has 9 copies' in a near copy of this passage, telemetry/apps/tambrel/OPERATIONS.md:9; which is right is not known; 1 more difference`
- Other side: `telemetry/apps/tambrel/OPERATIONS.md:9`
- Differs: `Production has 4 copies` here; `Production has 9 copies` there
- Differs: `limit of 6144Mi` here; `limit of 640Mi` there
- Finding: `b34b9623cde145fb`

<details><summary>Both passages</summary>

Here, `telemetry/apps/ostwick/OPERATIONS.md:7`:

```text
Production has 4 copies with a memory limit of 6144Mi each.
```

Other side, `telemetry/apps/tambrel/OPERATIONS.md:9`:

```text
Production has 9 copies with a memory limit of 640Mi each.
```

</details>

### 27. Low: Two passages disagree (probable link)

- Where: `telemetry/apps/ostwick/OPERATIONS.md:7`
- Reason: `'Production has 4 copies' here; 'Production has 3 copies' in a near copy of this passage, telemetry/apps/skerrow/OPERATIONS.md:9; which is right is not known; 1 more difference`
- Other side: `telemetry/apps/skerrow/OPERATIONS.md:9`
- Differs: `Production has 4 copies` here; `Production has 3 copies` there
- Differs: `limit of 6144Mi` here; `limit of 1792Mi` there
- Finding: `cb6f48759466f51b`

<details><summary>Both passages</summary>

Here, `telemetry/apps/ostwick/OPERATIONS.md:7`:

```text
Production has 4 copies with a memory limit of 6144Mi each.
```

Other side, `telemetry/apps/skerrow/OPERATIONS.md:9`:

```text
Production has 3 copies with a memory limit of 1792Mi each.
```

</details>

### 28. Low: Two passages disagree (probable link)

- Where: `telemetry/apps/tambrel/OPERATIONS.md:5`
- Reason: `'40s' here; '2s' in a near copy of this passage, telemetry/apps/ostwick/OPERATIONS.md:5; which is right is not known; 2 more differences`
- Other side: `telemetry/apps/ostwick/OPERATIONS.md:5`
- Differs: `40s` here; `2s` there
- Differs: `90s` here; `6s` there
- Differs: `` setting is `INTAKE_REQUEST_DEADLINE` in `` here; `` setting is `ARCHIVE_QUERY_DEADLINE` in `` there
- Finding: `7e203ed67ad64f84`

<details><summary>Both passages</summary>

Here, `telemetry/apps/tambrel/OPERATIONS.md:5`:

```text
A request may take 40s in production. In staging it may take 90s. The setting is `INTAKE_REQUEST_DEADLINE` in the ConfigMap.
```

Other side, `telemetry/apps/ostwick/OPERATIONS.md:5`:

```text
A request may take 2s in production. In staging it may take 6s. The setting is `ARCHIVE_QUERY_DEADLINE` in the ConfigMap.
```

</details>

### 29. Low: Two passages disagree (probable link)

- Where: `telemetry/apps/tambrel/OPERATIONS.md:9`
- Reason: `'Production has 9 copies' here; 'Production has 3 copies' in a near copy of this passage, telemetry/apps/skerrow/OPERATIONS.md:9; which is right is not known; 1 more difference`
- Other side: `telemetry/apps/skerrow/OPERATIONS.md:9`
- Differs: `Production has 9 copies` here; `Production has 3 copies` there
- Differs: `limit of 640Mi` here; `limit of 1792Mi` there
- Finding: `80882e072e5c3888`

<details><summary>Both passages</summary>

Here, `telemetry/apps/tambrel/OPERATIONS.md:9`:

```text
Production has 9 copies with a memory limit of 640Mi each.
```

Other side, `telemetry/apps/skerrow/OPERATIONS.md:9`:

```text
Production has 3 copies with a memory limit of 1792Mi each.
```

</details>

### 30. Low: Two passages disagree (probable link)

- Where: `wiki/releases.md:55`
- Reason: `'1. No invoice run in the...' here; 'A release changes' in a near copy of this passage, platform/handbook/releases.md:13; which is right is not known; 4 more differences`
- Other side: `platform/handbook/releases.md:13`
- Differs: `1. No invoice run in the next 5 days, a working day, before 15:00. 2. Change` here; `A release changes` there
- Differs: `all` here; `(nothing)` there
- Differs: `(nothing)` here; `and` there
- Differs: `3` here; `(nothing)` there
- Differs: `` In `billing`, two reviewers are required `` here; `(nothing)` there
- Finding: `be9ee738cfbf9e9f`

<details><summary>Both passages</summary>

Here, `wiki/releases.md:55`:

```text
1. No invoice run in the next 5 days, a working day, before 15:00.
2. Change the version in all three places:
   - the package or image,
   - the API description,
   - the README.
3. The reviewer checks all three. In `billing`, two reviewers are required.
```

Other side, `platform/handbook/releases.md:13`:

```text
A release changes the version in three places: the package or image, the API description and the README. The reviewer checks all three.
```

</details>

