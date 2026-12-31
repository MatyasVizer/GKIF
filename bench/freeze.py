"""The freeze digest: one SHA-256 over the layer, the harness and the brief templates.

    .venv-bench/Scripts/python.exe -m bench.freeze

Covers ``kblayer/*.py``, ``bench/*.py``, ``bench/*.sh`` and ``bench/templates/*``. For each file in path order the digest
takes "<path> <sha256 of its bytes>" and a newline.
"""

from __future__ import annotations

import hashlib
import json

from bench.common import REPOSITORY, file_digest


def frozen_files() -> dict[str, str]:
    paths = [p for pattern in ("kblayer/*.py", "bench/*.py", "bench/*.sh", "bench/templates/*") for p in REPOSITORY.glob(pattern)]
    return {name: file_digest(REPOSITORY / name) for name in sorted(p.relative_to(REPOSITORY).as_posix() for p in paths)}


def freeze_digest(files: dict[str, str]) -> str:
    return hashlib.sha256("".join(f"{name} {digest}\n" for name, digest in files.items()).encode("utf-8")).hexdigest()


if __name__ == "__main__":
    files = frozen_files()
    print(json.dumps({"digest": freeze_digest(files), "files": files}, indent=1))
