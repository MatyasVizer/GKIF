"""Request handling for wexel-returns."""

import os

WRITE_ROUTE = "/v1/return-slips"
READ_ROUTE = "/v1/return-slips/{slipId}/status"


class RequestFailed(Exception):
    """Raised with a message that starts with an error code."""


def deadline_ms() -> int:
    """How long one request may take. Set per environment in the deployment files."""
    return int(os.environ["WXL_INTAKE_DEADLINE_MS"])


def fail_on_deadline(slip_id, elapsed_ms):
    if elapsed_ms >= deadline_ms():
        raise RequestFailed(f"WXL-9018: slip {slip_id} graded but claim not opened, waited {elapsed_ms} ms")


def refuse(slip_id, dock):
    raise RequestFailed(f"WXL-9040: slip {slip_id} scanned at dock {dock} without a parcel")
