"""Absolute-path launcher; no reliance on client working directory."""
from gkif.__main__ import main

if __name__ == '__main__':
    raise SystemExit(main())
