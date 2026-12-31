import configparser
import os

settings = configparser.ConfigParser()
settings.read(f"settings/{os.environ['APP_ENV']}.ini")
TIME_LIMIT = settings.getint("credit-watch", "score_fetch_timeout_sec")
RETRIES = settings.getint("credit-watch", "retries")


class Problem(Exception):
    pass


def too_late(customer, elapsed):
    return Problem(f"score_fetch_timed_out: score of customer {customer} did not arrive, stopped after {elapsed}")


def refused(customer, agency):
    return Problem(f"score_customer_unknown: customer {customer} is not known to agency {agency}")
