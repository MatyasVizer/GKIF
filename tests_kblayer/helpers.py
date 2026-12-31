"""Shared test helpers. Owned by the lead; do not edit from module teams."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from kblayer import store


class TempCase(unittest.TestCase):
    """Gives each test a scratch directory with separate ``roots`` and ``state`` folders.

    Connections opened through ``self.index()`` / ``self.trace()`` are closed
    automatically, which matters on Windows.
    """

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="kblayer-test-"))
        self.state = self.tmp / "state"
        self.roots = self.tmp / "roots"
        self.state.mkdir()
        self.roots.mkdir()
        self._conns = []

    def tearDown(self) -> None:
        for conn in self._conns:
            try:
                conn.close()
            except Exception:
                pass
        shutil.rmtree(self.tmp, ignore_errors=True)

    def index(self):
        conn = store.open_index(self.state)
        self._conns.append(conn)
        return conn

    def trace(self):
        conn = store.open_trace(self.state)
        self._conns.append(conn)
        return conn

    def make_root(self, name: str, files: dict[str, str | bytes]) -> Path:
        """Create a root folder under ``self.roots`` with the given relative files."""
        root = self.roots / name
        for rel, content in files.items():
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                target.write_bytes(content)
            else:
                target.write_bytes(content.encode("utf-8"))
        root.mkdir(parents=True, exist_ok=True)
        return root
