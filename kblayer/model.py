"""Small shared data shapes used across modules. Owned by the lead."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PassageSpan:
    """One passage produced by the splitter. Spans tile the document text."""

    start_char: int   # offset in the document text
    end_char: int     # exclusive
    start_line: int   # 1-based
    end_line: int     # inclusive
    kind: str         # heading, para, list, table, code, blank, frontmatter, data, block
    heading_path: str
    text: str         # exactly document_text[start_char:end_char]


@dataclass(frozen=True)
class Atom:
    """One typed value found in a passage body."""

    type: str    # one of kblayer.atoms.ATOM_TYPES
    raw: str     # exactly body[start:end]
    norm: str    # canonical comparable form, always a string (no floats)
    unit: str    # canonical unit, '' if none
    start: int   # offset within the body text
    end: int     # exclusive
