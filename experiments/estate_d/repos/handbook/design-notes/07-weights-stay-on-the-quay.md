# 7. Weights stay on the quay

*Question:* where does the weight of a lorry go?

*Answer:* to the lanes and no further. weighbridge-reader may not call reservation-api.

A weight is true for the moment at which it was taken. Written into a reservation it looks like a promise, and the next crossing is planned with it.

For the same reason the weights come in one parcel per ship: lane-allocator takes a body of up to 6 MiB, which is a full deck with room to spare.

---

*Last edited: 2026-10-05*
