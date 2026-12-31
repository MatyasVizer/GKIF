"""Settings and errors of corvane."""

import logging
import os

log = logging.getLogger("corvane")

TIME_LIMIT = os.environ["INVOICE_RUN_DEADLINE"]
ROUTES = [
    ("POST", "/api/v4/invoice-runs"),
    ("GET", "/api/v4/invoices/{invoice_no}"),
]



def time_limit_exceeded(run_id, household, upstream, elapsed):
    log.error("CRV-E60 run %s stuck at household %s, %s silent for %s", run_id, household, upstream, elapsed)


def refused(household, day):
    log.error("CRV-E67 household %s has no class on %s", household, day)
