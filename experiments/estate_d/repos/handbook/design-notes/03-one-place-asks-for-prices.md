# 3. One place asks for prices

*Question:* may the gate look up a price itself?

*Answer:* no. checkin-api may not call fare-api.

The gate once charged a lorry the price of the day, although it had been reserved at last week's price. The driver was right to complain. The price is fixed when the reservation is made, and the gate reads it there.

Speed was put forward as a reason for the direct way. It is not one: fare-api may take 800 milliseconds in production, and it seldom needs half of that.

---

*Last edited: 2026-10-05*
