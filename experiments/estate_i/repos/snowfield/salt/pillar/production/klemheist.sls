klemheist:
  listenPort: 6420
  instances: 2
  memoryLimit: 1408Mi
  hazardEntryCutoff: 23s
  logLevel: info
  maxMessageBytes: 31457280
  upstreams:
    sheepshank: "http://sheepshank.stavelund.internal:6630"
