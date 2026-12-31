# Why the bidding engine never touches money

**Status:** in force

**The situation.** It was tempting to prepare the payout in the very moment the hammer falls. Then a sale was annulled, and the seller had already been told about the money.

**What we decided.** sellerpay may not be called by gavel. Payouts begin with a paid invoice and with nothing else.

**What we pay for it.** Money moves a day later than it could. The time budget of sellerpay is 48 seconds in production and 110 seconds in staging. The bank fills most of it.

---

*Page reviewed 2026-10-28*
