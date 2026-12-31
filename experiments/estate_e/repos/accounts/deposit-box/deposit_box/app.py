import configparser
import os

import falcon

settings = configparser.ConfigParser()
settings.read(f"settings/{os.environ['APP_ENV']}.ini")
TIME_LIMIT = settings.getint("deposit-box", "card_hold_timeout_sec")


class Problem(Exception):
    pass


def too_late(hold, elapsed):
    return Problem(f"card_hold_timed_out: hold {hold} was not confirmed, stopped after {elapsed}")


def refused(hold, bank):
    return Problem(f"card_hold_refused: hold {hold} was turned down by bank {bank}")


class Entry:
    def on_post_collection(self, request, response, **names):
        response.media = {"state": "ok"}

    def on_get_entry(self, request, response, **names):
        response.media = {"state": "ok"}

    def on_delete_entry(self, request, response, **names):
        response.media = {"state": "ok"}


app = falcon.App()
app.add_route("/v4/card-holds", Entry(), suffix="collection")
app.add_route("/v4/deposit-holds/{holdRef}", Entry(), suffix="entry")
