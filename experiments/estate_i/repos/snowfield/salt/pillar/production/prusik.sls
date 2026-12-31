prusik:
  listenPort: 6410
  instances: 2
  memoryLimit: 1152Mi
  resendLimit: 7
  gunStartCutoff: 45s
  logLevel: info
  upstreams:
    sheepshank: "http://sheepshank.stavelund.internal:6630"
