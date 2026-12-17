import hashlib
import json
from datetime import date
from pathlib import Path


class Invalid(ValueError):
    """Invalid request or configuration; safe diagnostic for the operator."""


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def iso(value):
    if not isinstance(value, str):
        raise Invalid('Date must be YYYY-MM-DD')
    try:
        d = date.fromisoformat(value)
        if d.isoformat() != value:
            raise ValueError()
    except ValueError:
        raise Invalid('Date must be YYYY-MM-DD') from None
    return value


def bounded(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise Invalid(f'{name} must be an integer in [{low}, {high}]')
    return value


def text(value, name, limit=500):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise Invalid(f'{name} must be a nonempty string, at most {limit} characters')
    return value


def atomic_json(path, value):
    import os
    import tempfile
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.tmp-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(canonical(value) + '\n')
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)
