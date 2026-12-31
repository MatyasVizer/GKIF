clovehitch:
  listenPort: 6430
  instances: 1
  memoryLimit: 3584Mi
  resendLimit: 2
  routePlanCutoff: 780s
  logLevel: debug
  upstreams:
    prusik: "http://prusik.staging.stavelund.internal:6410"
    klemheist: "http://klemheist.staging.stavelund.internal:6420"
