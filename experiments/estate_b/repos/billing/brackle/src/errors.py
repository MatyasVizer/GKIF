"""Settings and errors of brackle."""

import logging
import os

log = logging.getLogger("brackle")

TIME_LIMIT = os.environ["TARIFF_PRICE_TIMEOUT"]
ROUTES = [
    ("POST", "/api/v2/tariff-tables"),
    ("GET", "/api/v2/tariff-tables/{table_id}"),
]



def time_limit_exceeded(household_class, elapsed):
    log.error("BRK-E44 no tariff for class %s within %s", household_class, elapsed)


def refused(first_table, second_table):
    log.error("BRK-E52 tables %s and %s begin on the same day", first_table, second_table)
