# sheepshank, the guest messenger

Last looked at: 2026-12-18

Sends text messages and electronic mail: storm warnings, receipts and the odd lost glove. It is looked after by the Auriga group, and the build now running is 2.15.0.

The things it deals in are messages. `POST /v1/outbound-messages` adds one. `GET /v1/outbound-messages/{message_id}` reads one back. Everything is served on port 6630, and a message larger than 24 MiB is turned back. At the edge, each key is admitted 1950 req/min and no more.

For its own work it leans on nothing else of ours.  sheepshank must not be called from bowline.

Foreign telephone numbers without a country code are treated as local, which is wrong about one time in five.
