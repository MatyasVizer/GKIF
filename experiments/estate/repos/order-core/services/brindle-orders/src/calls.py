"""Calls from brindle-orders to other services."""

import os


def call_with_repeats(send, request):
    """Send a request, repeating it as often as the deployment allows."""
    repeats = int(os.environ["BRD_MAX_RETRIES"])
    for attempt in range(repeats + 1):
        reply = send(request)
        if reply is not None:
            return reply
    raise TimeoutError(f"BRD call gave up after {repeats} repeats")
