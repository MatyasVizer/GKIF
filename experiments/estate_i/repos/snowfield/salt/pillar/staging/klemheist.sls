klemheist:
  listenPort: 6420
  instances: 1
  memoryLimit: 1408Mi
  hazardEntryCutoff: 55s
  logLevel: debug
  maxMessageBytes: 31457280
  upstreams:
    sheepshank: "http://sheepshank.staging.stavelund.internal:6630"
