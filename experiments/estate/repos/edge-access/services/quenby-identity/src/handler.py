"""Request handling for quenby-identity."""

import os

WRITE_ROUTE = "/v3/merchant-sessions"
READ_ROUTE = "/v3/merchant-sessions/{sessionId}"


class RequestFailed(Exception):
    """Raised with a message that starts with an error code."""


def deadline_ms() -> int:
    """How long one request may take. Set per environment in the deployment files."""
    return int(os.environ["QBY_LOOKUP_DEADLINE_MS"])


def fail_on_deadline(merchant_id, elapsed_ms):
    if elapsed_ms >= deadline_ms():
        raise RequestFailed(f"QBY-3012: session lookup for merchant {merchant_id} abandoned after {elapsed_ms} ms")


def refuse(entry_no):
    raise RequestFailed(f"QBY-3055: journal replay stopped at entry {entry_no}: checksum differs")
