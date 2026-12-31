# shopfront

There is one program in here, chapati. The web pages where shopkeepers place their orders and read their statements.

Most shopkeepers use it standing up, on a telephone, with flour on their fingers. Buttons are large for a reason.

**Release** 18.3.0 · **Port** 17510 · **Squad** Nene

## Standing orders

Orders that come back each week are the only thing chapati stores itself: `POST /v1/standing-orders` · `GET /v1/standing-orders/{standing_order_no}` · `DELETE /v1/standing-orders/{standing_order_no}`

Shops send scanned lists now and then. Anything above 7 MiB is too large a body for chapati, and nginx turns it away.

## How a page is made

Behind the pages, chapati calls bannock and panettone. If a call fails, chapati makes 2 retries before it reports an error.

In production chapati gives up after 12 seconds, in staging after 31 seconds. A page is then sent without the missing part. `page-part-timeout` in `config/services.yaml` holds the time limit.

## Putting it online

The pages run at an outside host and not at Amazon. `cf push -f manifest.production.yml` puts them online, `manifest.staging.yml` does the same for the trial site.
