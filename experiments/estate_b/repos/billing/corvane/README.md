# corvane

### What is it?

Four times a year corvane turns readings and tariffs into invoices. In between it handles members who move, complain or pay by instalment.

### Whom do I ask?

Ask the Bramble crew. Their channel is open to everybody.

### How do I call it?

`POST /api/v4/invoice-runs` creates, `GET /api/v4/invoices/{invoice_no}` fetches. It answers on port 8242.

### What does it call?

corvane calls brackle, ostwick and fenwright. When a call fails, corvane tries again, up to five times, before it reports an error.

### Who may not call it?

yarrick must never call corvane.

### What surprises people?

Invoice numbers have no gaps, because the auditors insist on it. A run that stops halfway keeps the numbers it has taken and goes on from there.
