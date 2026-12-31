import configparser
import os

import falcon

settings = configparser.ConfigParser()
settings.read(f"settings/{os.environ['APP_ENV']}.ini")
TIME_LIMIT = settings.getint("invoice-press", "invoice_post_timeout_sec")
RETRIES = settings.getint("invoice-press", "retries")


class Problem(Exception):
    pass


def too_late(invoice, elapsed):
    return Problem(f"invoice_post_timed_out: invoice {invoice} was not posted, stopped after {elapsed}")


def refused(invoice, period):
    return Problem(f"invoice_period_closed: invoice {invoice} belongs to the closed period {period}")


class Entry:
    def on_post_collection(self, request, response, **names):
        response.media = {"state": "ok"}

    def on_get_entry(self, request, response, **names):
        response.media = {"state": "ok"}


app = falcon.App()
app.add_route("/v1/hire-invoices", Entry(), suffix="collection")
app.add_route("/v1/hire-invoices/{invoiceNo}", Entry(), suffix="entry")
