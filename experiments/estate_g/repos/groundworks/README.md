# groundworks

The gateway that stands between our programs and the rest of the world, and a few things that no squad wanted.

## The gateway

It is KrakenD, and `gateway/krakend.json` is all of it. A client says who it is in the header `X-Client-Id`: a shop, a handheld or a printer. The gateway counts the requests of each client on its own.

### Rate limit for one client

- bannock: 5200 req/min
- focaccia: 310 req/min
- lavash: 4700 req/min
- stollen: 450 req/min
- challah: 1350 req/min
- injera: 240 req/min
- farinata: 1800 req/min
- chapati: 3600 req/min

Whoever sends more gets a 429 and should wait for the next minute. panettone is missing here on purpose, it is only used from the inside.

## Changing it

`krakend check -c gateway/krakend.json` before you commit. After the merge the gateway restarts one half at a time.
