# Findings to judge

3 items. Each gives two passages and says that they state different things about the same matter. The files are on this machine: the first passage is in `D:/Development/kbwork/te-g/wiki`, the second under `D:/Development/GKIF/experiments/estate_e/repos`. Read around the lines.

## R01

The claim as worded by the program: invoice-press, retries: no retries here; 3 retries in declared source accounts/invoice-press/settings/production.ini:4

First passage, `wiki/services/invoice-press.md:43`:

```text
- Time limit: 35 s in production, 95 s in staging (`invoice_post_timeout_sec`).
- Through the gateway: no rate limit, bodies up to 9 MiB.
- **No retries.** The bookkeeping package treats every post as a new invoice, so repeating one risks a duplicate. A person decides whether to send it again.
```

Second passage, `accounts/invoice-press/settings/production.ini:4`:

```text
[invoice-press]
port = 4810
invoice_post_timeout_sec = 35
retries = 3
```

## R02

The claim as worded by the program: web-counter, dependencies: yard_board here; no yard_board in declared source web-counter/config/production.json

First passage, `wiki/services/web-counter.md:54`:

```text
It calls [hire-desk](hire-desk.md), [price-list](price-list.md) and [yard-board](yard-board.md).
```

Second passage, `web-counter/config/production.json:0`:

```text
{
  "port": 3905,
```

## R03

The claim as worded by the program: 504 here; 3 in probable source accounts/invoice-press/README.md:22; the only number in both passages. The source's line, quoted: "Retries of invoice-press after a failed call: 3."

First passage, `wiki/api-reference.md:68`:

```text
Be careful when repeating a `POST` to invoice-press after a 504: the bookkeeping package behind it treats each post as a new invoice.
```

Second passage, `accounts/invoice-press/README.md:22`:

```text
Retries of invoice-press after a failed call: 3.
```
