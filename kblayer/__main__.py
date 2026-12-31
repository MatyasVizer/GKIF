"""Entry point for ``python -m kblayer`` and for ``python <path>/kblayer/__main__.py``.

The installed hook and server use the second form. ``-m`` puts the current directory first on the
import path, and for a hook that is the customer's repository, where a file named ``json.py``
would then be executed.
"""

import sys
from pathlib import Path

if not __package__:
    _here = Path(__file__).resolve().parent
    # The package folder itself must not be importable from: it holds a trace.py, which would
    # hide the standard library module of that name.
    sys.path[:] = [entry for entry in sys.path if Path(entry or ".").resolve() != _here]
    sys.path.append(str(_here.parent))

from kblayer.cli import main  # noqa: E402 - the import path is set above

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
