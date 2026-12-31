"""Writes down what is said in an episode, so that it can be searched and read."""

import http.server
import threading
import time

from django.conf import settings
from django.core.management.base import BaseCommand

HEALTH_PORT = 22240


class Command(BaseCommand):
    def handle(self, **options) -> None:
        health = http.server.HTTPServer(("", HEALTH_PORT), http.server.SimpleHTTPRequestHandler)
        threading.Thread(target=health.serve_forever, daemon=True).start()
        while True:
            deadline = time.monotonic() + settings.TRANSCRIPT_RUN_MAX_WAIT.total_seconds()
            self.take_next(deadline)
            time.sleep(5)

    def take_next(self, deadline: float) -> None:
        """Works on the episode at the head of the queue until it is done or the deadline has come."""
