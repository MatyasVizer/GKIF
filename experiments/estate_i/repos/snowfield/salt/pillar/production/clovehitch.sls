clovehitch:
  listenPort: 6430
  instances: 1
  memoryLimit: 3584Mi
  resendLimit: 2
  routePlanCutoff: 420s
  logLevel: info
  upstreams:
    prusik: "http://prusik.stavelund.internal:6410"
    klemheist: "http://klemheist.stavelund.internal:6420"
