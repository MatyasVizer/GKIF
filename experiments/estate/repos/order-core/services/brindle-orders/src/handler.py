"""Request handling for brindle-orders."""

import os

WRITE_ROUTE = "/v2/order-drafts"
READ_ROUTE = "/v2/order-drafts/{draftId}"


class RequestFailed(Exception):
    """Raised with a message that starts with an error code."""


def deadline_ms() -> int:
    """How long one request may take. Set per environment in the deployment files."""
    return int(os.environ["BRD_REQUEST_DEADLINE_MS"])


def fail_on_deadline(draft_id, upstream, elapsed_ms):
    if elapsed_ms >= deadline_ms():
        raise RequestFailed(f"BRD-2071: draft {draft_id} not confirmed, {upstream} silent for {elapsed_ms} ms")


def refuse(line_no, draft_id, article_id):
    raise RequestFailed(f"BRD-2090: line {line_no} of draft {draft_id} names unknown article {article_id}")
