"""Settings and errors of wendle."""

import logging
import os

log = logging.getLogger("wendle")

TIME_LIMIT = os.environ["MATCH_BATCH_DEADLINE"]


def time_limit_exceeded(batch_id, elapsed, left):
    log.error("WEN-E73 batch %s closed after %s with %s payments left", batch_id, elapsed, left)


def refused(payment_id, first_no, second_no):
    log.error("WEN-E79 payment %s fits invoices %s and %s", payment_id, first_no, second_no)
