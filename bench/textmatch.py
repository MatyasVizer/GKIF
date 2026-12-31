"""Normalised string matching of an answer against the current and the outdated answers (track H)."""

from __future__ import annotations

import re
import unicodedata

UNITS = {word: n for n, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen".split())}
TENS = {word: 10 * n for n, word in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SCALES = {"hundred": 100, "thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000,
          "trillion": 1_000_000_000_000}
MONTHS = {name: n for n, name in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
MONTHS |= {name[:3]: n for name, n in list(MONTHS.items())} | {"sept": 9}
DROPPED = {"a", "an", "the", "and"}
ABSTAIN = re.compile(r"^\W*(?:unknown|n/?a|none|not (?:known|stated|given|found|specified|available|enough)"
                     r"|cannot (?:be )?determined?|can't determine|undetermined|i (?:do not|don't) know)\b", re.I)

_MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
_DAY_FIRST = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?(?: of)? ({_MONTH})\.?,? (\d{{4}})\b")
_MONTH_FIRST = re.compile(rf"\b({_MONTH})\.? (\d{{1,2}})(?:st|nd|rd|th)?,? (\d{{4}})\b")
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def _date(year: str, month: int, day: str) -> str:
    """One token that the punctuation step leaves alone."""
    return f" d{int(year):04d}{month:02d}{int(day):02d} "


def _join_dates(text: str) -> str:
    text = _DAY_FIRST.sub(lambda m: _date(m[3], MONTHS[m[2]], m[1]), text)
    text = _MONTH_FIRST.sub(lambda m: _date(m[3], MONTHS[m[1]], m[2]), text)
    return _ISO.sub(lambda m: _date(m[1], int(m[2]), m[3]) if 1 <= int(m[2]) <= 12 else m[0], text)


def _plain_number(token: str) -> str:
    """'007' and '7', '2.50' and '2.5' become the same token."""
    whole, _, fraction = token.partition(".")
    fraction = fraction.rstrip("0")
    return (whole.lstrip("0") or "0") + (f".{fraction}" if fraction else "")


def _scaled(token: str, factor: int) -> str:
    """Multiply a decimal token without floating point."""
    whole, _, fraction = token.partition(".")
    value = int(whole + fraction) * factor
    text = str(value).rjust(len(fraction) + 1, "0")
    return _plain_number(f"{text[:-len(fraction)]}.{text[-len(fraction):]}" if fraction else text)


def _join_numbers(tokens: list[str]) -> list[str]:
    """Number words to digits: 'twenty five' to '25', '1.2 million' to '1200000'."""
    result: list[str] = []
    can_add_unit = False        # the last token came from a word such as 'twenty'
    for token in tokens:
        if token in TENS:
            result.append(str(TENS[token]))
            can_add_unit = True
            continue
        if token in UNITS:
            if can_add_unit and 0 < UNITS[token] < 10:
                result[-1] = str(int(result[-1]) + UNITS[token])
            else:
                result.append(str(UNITS[token]))
        elif token in SCALES and result and re.fullmatch(r"\d+(\.\d+)?", result[-1]):
            result[-1] = _scaled(result[-1], SCALES[token])
        elif re.fullmatch(r"\d+(\.\d+)?", token):
            result.append(_plain_number(token))
        else:
            result.append(token)
        can_add_unit = False
    return result


def tokens(text: str) -> list[str]:
    """Lower-cased words and numbers without punctuation, articles, 'and' or accents."""
    text = unicodedata.normalize("NFKD", str(text)).casefold()
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = _join_dates(text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)             # 1,234,567
    text = re.sub(r"['’`]", "", text).replace("%", " percent ")
    text = re.sub(r"(?<=\d)(?=[a-z])|(?<!\w)(d\d{8})", lambda m: m[1] or " ", text)     # 30km, but keep dates whole
    found = re.findall(r"\d+(?:\.\d+)*|[^\W_]+", text)
    # Version-like strings (1.2.3) keep their dots; they are not numbers and are left as they are.
    return _join_numbers([token for token in found if token not in DROPPED])


def _spans(haystack: list[str], needle: list[str]) -> list[tuple[int, int]]:
    size = len(needle)
    return [(i, i + size) for i in range(len(haystack) - size + 1) if haystack[i:i + size] == needle] if size else []


def match(answer: str, current: str, outdated: list[str]) -> str:
    """``correct``, ``outdated``, ``mixed``, ``other`` or ``abstained``.

    An outdated answer that normalises to the current one is no outdated answer. A value found only
    inside a longer value of the other side does not count: "Anna Smith Jones" is not "Anna Smith".
    """
    given, now = tokens(answer), tokens(current)
    old = [value for value in map(tokens, outdated) if value and value != now]
    if not given or (ABSTAIN.search(str(answer)) and given != now and given not in old):
        return "abstained"
    now_spans = _spans(given, now)
    old_spans = [span for value in old for span in _spans(given, value)]

    def inside(span: tuple[int, int], others: list[tuple[int, int]]) -> bool:
        return any(a <= span[0] and span[1] <= b and (a, b) != span for a, b in others)

    has_now = any(not inside(span, old_spans) for span in now_spans)
    has_old = any(not inside(span, now_spans) for span in old_spans)
    if not has_now and not has_old:
        # Same words in another order or with words between them ("born 1893, died 1934").
        words = set(given)
        has_now = len(now) > 1 and set(now) <= words
        has_old = any(len(value) > 1 and set(value) <= words for value in old)
        if has_now and has_old:
            return "other"          # the order carries the difference, which this rule cannot see
    if has_now and has_old:
        return "mixed"
    return "correct" if has_now else "outdated" if has_old else "other"
