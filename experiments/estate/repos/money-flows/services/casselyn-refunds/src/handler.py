"""Request handling for casselyn-refunds."""

import os

WRITE_ROUTE = "/v2/refund-requests"
READ_ROUTE = "/v2/refund-claims/{claimId}"


class RequestFailed(Exception):
    """Raised with a message that starts with an error code."""


def deadline_ms() -> int:
    """How long one request may take. Set per environment in the deployment files."""
    return int(os.environ["CSR_SETTLEMENT_DEADLINE_MS"])


def fail_on_deadline(claim_id, elapsed_ms):
    if elapsed_ms >= deadline_ms():
        raise RequestFailed(f"CSR-4107: settlement of claim {claim_id} not acknowledged after {elapsed_ms} ms")


def refuse(claim_id, booking_no):
    raise RequestFailed(f"CSR-4131: claim {claim_id} already released under booking {booking_no}")
