"""Request handling for marrow-ledger."""

import os

WRITE_ROUTE = "/v6/bookings"
READ_ROUTE = "/v6/bookings/{bookingNo}"


class RequestFailed(Exception):
    """Raised with a message that starts with an error code."""


def deadline_ms() -> int:
    """How long one request may take. Set per environment in the deployment files."""
    return int(os.environ["MRW_BOOKING_DEADLINE_MS"])


def fail_on_deadline(booking_no, elapsed_ms):
    if elapsed_ms >= deadline_ms():
        raise RequestFailed(f"MRW-8015: booking {booking_no} left open, journal write took {elapsed_ms} ms")


def refuse(booking_no, close_date):
    raise RequestFailed(f"MRW-8042: booking {booking_no} refused, dated before day-close {close_date}")
