prusik:
  listenPort: 6410
  instances: 1
  memoryLimit: 1152Mi
  resendLimit: 7
  gunStartCutoff: 110s
  logLevel: debug
  upstreams:
    sheepshank: "http://sheepshank.staging.stavelund.internal:6630"
