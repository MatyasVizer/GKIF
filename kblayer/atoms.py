"""Typed values ("atoms") in a passage, and how to compare them.

An atom is a fact that must survive paraphrasing: a duration, a size, a version,
an endpoint, a "must not". A later module compares the atoms of a derived
passage with those of its probable source, so a wrong atom becomes a false
alarm. **Precision comes before recall**: a doubtful value is left out, and a
doubtful comparison is refused.

How extraction works
--------------------
``extract`` runs detectors in a fixed order over one text. Each detector claims
the characters it recognises; later detectors cannot use claimed characters.
That is why a version is never split into numbers and a URL never yields a
port. Detectors may also *block* characters (list numbering, "Section 3")
without producing an atom. Only ``negation`` and ``modal`` markers are found in
a separate last step, and they too stay out of claimed characters.

Deliberately ambiguous or skipped
---------------------------------
* ``03/04/2026``: emitted with norm ``ambiguous:03/04/2026``; comparable only
  with an identical text.
* ``1.500`` (decimal or thousands?), and ``1,500`` in Hungarian text: skipped.
  ``1,500`` in other text is one thousand five hundred. A percentage such as
  ``99.999%`` is always read as a decimal.
* ``3.12`` without a version word, product name or ``v``: a number.
* ``5m`` (minutes, metres, millions?): minutes only in code spans, after ``=``
  or ``:`` and in compounds such as ``1h30m``; otherwise skipped.
* ``Mb``/``Gb`` (bits or bytes?), ``512M``, ``8B``, clock times, fractions, cron
  expressions, decades (``1990s``), dates without a year: skipped.
* ``KB``/``MB``/``GB`` are decimal, ``KiB``/``Mi`` are binary, as written.
"""

from __future__ import annotations

import re
import sqlite3
from bisect import bisect_right
from calendar import monthrange
from decimal import Decimal
from functools import lru_cache
from typing import Iterator

from kblayer.model import Atom

#: Change this whenever extraction or normalisation changes; ``extract_all`` then re-reads every body.
EXTRACTOR_VERSION = "atoms-2"

ATOM_TYPES: tuple[str, ...] = (
    "duration",     # norm: milliseconds, unit 'ms'
    "size",         # norm: bytes, unit 'byte' or 'byte/second'
    "percent",      # norm: decimal, unit '%'
    "number",       # norm: decimal, unit: canonical counted thing ('retry', 'request/second') or ''
    "version",      # norm: without a leading 'v'
    "date",         # norm: ISO 8601
    "port",         # norm: digits
    "http_status",  # norm: three digits, or '5xx'
    "endpoint",     # norm: 'GET /v1/payments/{}' or a bare path
    "url",
    "identifier",
    "negation",     # norm: not, never, no_longer, must_not
    "modal",        # norm: must, should, may, optional, deprecated, planned, will
)

MARKER_TYPES = ("negation", "modal")
AMBIGUOUS = "ambiguous:"

# --------------------------------------------------------------------------- units

#: Exact spelling -> milliseconds. Short symbols are case-sensitive.
DURATION_SYMBOLS = {
    "ns": Decimal("0.000001"), "µs": Decimal("0.001"), "μs": Decimal("0.001"),
    "ms": Decimal(1), "s": Decimal(1000), "h": Decimal(3_600_000),
}
#: Lower-cased word -> milliseconds.
DURATION_WORDS = {
    word: Decimal(factor)
    for factor, words in (
        ("0.000001", "nanosecond nanoseconds"),
        ("0.001", "microsecond microseconds"),
        ("1", "msec msecs millis millisecond milliseconds"),
        ("1000", "sec secs second seconds"),
        ("60000", "min mins minute minutes"),
        ("3600000", "hr hrs hour hours"),
        ("86400000", "day days"),
        ("604800000", "week weeks"),
    )
    for word in words.split()
}
#: Hungarian stems, matched as prefixes because Hungarian nouns are inflected. Longest first.
HUNGARIAN_DURATION_STEMS = (
    ("ezredmásodperc", Decimal(1)), ("milliszekundum", Decimal(1)),
    ("másodperc", Decimal(1000)), ("szekundum", Decimal(1000)),
    ("óra", Decimal(3_600_000)), ("órá", Decimal(3_600_000)),
)
MINUTE = Decimal(60_000)
#: Forms of "perc" (minute) are listed, not matched by prefix: "percentage" and "percentile" start the same way.
HUNGARIAN_MINUTES = {"perc", "percig", "perces", "percen", "percet", "percre", "perccel", "percenként", "percnél"}
DAY = Decimal(86_400_000)

SIZE_SYMBOLS = {
    "B": 1, "kB": 1000, "KB": 1000, "kb": 1000, "MB": 1000**2, "mb": 1000**2,
    "GB": 1000**3, "gb": 1000**3, "TB": 1000**4, "tb": 1000**4, "PB": 1000**5,
    "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4, "PiB": 1024**5,
    "Ki": 1024, "Mi": 1024**2, "Gi": 1024**3, "Ti": 1024**4,
}
SIZE_WORDS = {
    "byte": 1, "bytes": 1, "bajt": 1,
    "kilobyte": 1000, "kilobytes": 1000, "megabyte": 1000**2, "megabytes": 1000**2,
    "gigabyte": 1000**3, "gigabytes": 1000**3, "terabyte": 1000**4, "terabytes": 1000**4,
    "kibibyte": 1024, "kibibytes": 1024, "mebibyte": 1024**2, "mebibytes": 1024**2,
    "gibibyte": 1024**3, "gibibytes": 1024**3, "tebibyte": 1024**4, "tebibytes": 1024**4,
}
BIT_OR_BYTE = {"Kb", "Mb", "Gb", "Tb"}
#: Written without a blank these have several readings ("8B" is often eight billion). The number is dropped.
UNCLEAR_SUFFIXES = {"B", "M", "G", "T", "w"}

PERCENT_WORDS = {"percent", "pct", "százalék", "százaléka", "százalékos"}

#: Things that are commonly counted. "3 retries" -> unit 'retry'. Singulars; plurals are derived.
COUNT_NOUNS = (
    "retry attempt replica instance request response connection worker thread process pod node "
    "container server broker partition shard consumer producer user customer tenant account client "
    "message event item record row column entry file document page line character char token "
    "transaction query operation call job task batch step iteration step cpu core region zone "
    "cluster replica-set service endpoint environment version release result error failure digit "
    "session slot member approval reviewer month year copy backup key field parameter argument"
).split()
#: Other exact spellings of counted things.
COUNT_ALIASES = {
    "times": "time", "req": "request", "reqs": "request", "alkalommal": "time", "alkalom": "time",
    "month": "month", "hónap": "month", "év": "year",
}
#: Hungarian stems, matched as prefixes. Longest first.
HUNGARIAN_COUNT_STEMS = (
    ("újrapróbálkozás", "retry"), ("próbálkozás", "attempt"), ("példány", "instance"),
    ("replika", "replica"), ("kapcsolat", "connection"), ("felhasználó", "user"),
    ("üzenet", "message"), ("kérés", "request"),
)
CURRENCY_CODES = {"EUR": "EUR", "USD": "USD", "GBP": "GBP", "HUF": "HUF", "Ft": "HUF", "forint": "HUF"}
CURRENCY_SIGNS = {"€": "EUR", "£": "GBP", "$": "$"}
RATE_ABBREVIATIONS = {
    "rps": "request/second", "RPS": "request/second", "rpm": "request/minute",
    "RPM": "request/minute", "qps": "query/second", "QPS": "query/second",
    "tps": "transaction/second", "TPS": "transaction/second",
    "kbps": "kbps", "Kbps": "kbps", "Mbps": "Mbps", "Gbps": "Gbps",
}
MAGNITUDES = {"k": 1000, "thousand": 1000, "million": 10**6, "billion": 10**9}
PERIODS = {
    name: period
    for period, names in {
        "ms": "ms millisecond", "second": "s sec second másodperc",
        "minute": "min minute perc", "hour": "h hr hour óra", "day": "day nap",
        "week": "week", "month": "month",
    }.items()
    for name in names.split()
}


def _plural(noun: str) -> str:
    """Regular English plural of a singular noun."""
    if noun.endswith("y") and noun[-2] not in "aeiou":
        return noun[:-1] + "ies"
    if noun.endswith(("s", "x", "ch", "sh")):
        return noun + "es"
    return noun + "s"


COUNT_UNITS = dict(COUNT_ALIASES)
for _noun in COUNT_NOUNS:
    COUNT_UNITS[_noun] = _noun
    COUNT_UNITS[_plural(_noun)] = _noun

#: Words ending in 's' that follow a number but are not what is being counted.
NOT_A_PLURAL = set(
    "is was has does this thus plus versus always perhaps across towards besides sometimes means uses "
    "handles returns needs requires allows applies becomes exists includes starts stops runs takes gives "
    "makes gets sets works fails occurs remains contains provides supports describes defines covers "
    "matches exceeds equals indicates represents causes triggers comes goes shows adds keeps lets "
    "less unless yes its his hers theirs ours yours whereas".split()
)
#: Words that may not stand between a number and the thing it counts.
STOP_WORDS = set(
    "a an the this that these those it its is are was were be been being am do does did has have had of "
    "in on at to for from by with within without into onto over under after before until till than then "
    "as if when while where which who whose because so and or but nor not no per each every all any "
    "about around approximately roughly up out off only just also currently exactly must should shall "
    "may might can could will would we you they he she i our your their there here "
    "set sets use uses used using configured equal equals defined specified given "
    # Hungarian
    "az egy és vagy de hogy ha van volt lesz ez ezek azok csak legfeljebb legalább pedig is "
    "nem kell lehet értéke értékű".split()
)

# --------------------------------------------------------------------------- patterns

HUNGARIAN_TEXT = re.compile(
    r"[őűŐŰ]|\b(?:az|és|hogy|nem|egy|kell|lehet|csak|vagy|tilos|másodperc\w*|óra)\b", re.I
)

# Regions that never hold values. Open-ended repeats that could restart at every character are
# bounded, so that a large generated file cannot make extraction quadratic.
LIST_NUMBER = re.compile(r"^[ \t>]*(?:[-*+][ \t]+)?[0-9]{1,4}[.)](?=[ \t]|$)", re.M)
HEADING_NUMBER = re.compile(r"^[ \t>]*#{1,6}[ \t]+[0-9]+(?:\.[0-9]+)*[.)]?(?=[ \t])", re.M)
#: "3.1 Scope", but not "1.5 GB": the word after the number must not look like a unit symbol.
SECTION_LINE = re.compile(r"^[0-9]+(?:\.[0-9]+)+\.?[ \t]+(?=[^\W\d_a-z]\w*[^\W\d_A-Z]{2})", re.M)
FOOTNOTE = re.compile(r"\[\^?[0-9]+\]")
LINK_TARGET = re.compile(r"(?<=\]\()(?![a-zA-Z][\w+.-]*://)[^)\s]+")
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
ARXIV_ID = re.compile(r"(?<![\w.])[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{5}(?:v[0-9]+)?(?![\w]|\.[0-9])")
CRON = re.compile(r"(?<!\S)(?=[0-9*/,\- ]{0,60}\*)(?:[0-9*/,\-]+[ ]){4}[0-9*/,\-]+(?!\S)")
REFERENCE = re.compile(
    r"(?:\b(?:adrs?|rfcs?|peps?|jeps?|keps?|prs?|mrs?|bugs?|pull requests?|merge requests?|clauses?|"
    r"paragraphs?|sections?|sec\.|chapters?|steps?|figures?|fig\.|tables?|phases?|pages?|lines?|items?|appendix|"
    r"parts?|rules?|tier|level|stages?|issues?|tickets?|options?|notes?|examples?|milestone|sprint|"
    r"questions?|priority|iso|no\.|fejezet|lépés|oldal)|§)[ \t\u00a0]+#?"
    r"[0-9]+(?:\.[0-9]+)*(?:[ ]?(?:of|and|to|or|,|-|–)[ ]?[0-9]+(?:\.[0-9]+)*)*(?![\w%])",
    re.I,
)

#: Names of numbered records. A table column with such a header holds references, not values.
REFERENCE_WORDS = frozenset(
    "adr rfc pep jep kep pr mr issue issues ticket tickets bug bugs section step figure chapter clause".split()
)
#: Record codes such as ADR-14 and PAY-123.
REFERENCE_CODE = re.compile(r"[A-Z][A-Z0-9]*-[0-9]+")

URL = re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]{0,20}://[^\s<>\"'`|\]]+")

MONTHS = {
    name: number
    for number, names in enumerate(
        (
            "January Jan január", "February Feb február", "March Mar március", "April Apr április",
            "May május", "June Jun június", "July Jul július", "August Aug augusztus",
            "September Sept Sep szeptember", "October Oct október", "November Nov november",
            "December Dec december",
        ),
        start=1,
    )
    for name in names.split()
}
_MONTH = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\b"
_ORDINAL = r"(?:st|nd|rd|th)?"
ISO_DATE = re.compile(
    r"(?<![\w./-])([0-9]{4})(?:-([0-9]{2})-([0-9]{2})|/([0-9]{2})/([0-9]{2})|\.([0-9]{2})\.([0-9]{2}))"
    r"(?:(?<=-[0-9]{2})[T ]([0-9]{2}:[0-9]{2})(:[0-9]{2}(?:\.[0-9]+)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?)?"
    r"(?![\w/]|[.:][0-9]|-[0-9])"
)
NUMERIC_DATE = re.compile(
    r"(?<![\w./-])([0-9]{1,2})([./-])([0-9]{1,2})\2([0-9]{4})(?![\w/]|[.:-][0-9])"
)
DAY_MONTH_YEAR = re.compile(
    rf"(?<![\w.-])([0-9]{{1,2}}){_ORDINAL}(?: of)?[ \u00a0]({_MONTH})\.?,?[ \u00a0]([0-9]{{4}})(?!\w)"
)
MONTH_DAY_YEAR = re.compile(
    rf"\b({_MONTH})\.?[ \u00a0]([0-9]{{1,2}}){_ORDINAL},?[ \u00a0]([0-9]{{4}})(?!\w)"
)
HUNGARIAN_DATE = re.compile(
    rf"(?<![\w.-])([0-9]{{4}})\.[ \u00a0]({_MONTH})[ \u00a0]([0-9]{{1,2}})(?!\w)"
)
MONTH_YEAR = re.compile(rf"\b({_MONTH})\.?,?[ \u00a0]([12][0-9]{{3}})(?!\w)")
DATE_WITHOUT_YEAR = re.compile(
    rf"(?<![\w.-])[0-9]{{1,2}}{_ORDINAL}(?: of)?[ \u00a0]{_MONTH}|\b{_MONTH}\.?[ \u00a0][0-9]{{1,2}}{_ORDINAL}(?!\w)"
)

_SEGMENT = r"(?:[\w.~%:@$+*=-]|\{[^{}\s|]*\}|<\w+>)+"
_PATH = rf"/(?:{_SEGMENT}(?:/{_SEGMENT})*/?)?(?:\?[\w=&%.{{}}+-]+)?"
METHOD_ENDPOINT = re.compile(
    rf"\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)[ \t]+(`?)({_PATH})(`?)"
)
BARE_PATH = re.compile(rf"(?<![\w/.~:<>\\)\]}}$*?&=-])(?=/[A-Za-z{{_:<]){_PATH}")
WELL_KNOWN_PATHS = {"/health", "/healthz", "/ready", "/readyz", "/livez", "/metrics", "/status"}
FILESYSTEM_ROOTS = {
    "etc", "usr", "var", "home", "opt", "tmp", "bin", "sbin", "dev", "mnt", "proc", "root", "lib",
    "srv", "sys", "Users", "Library", "Applications", "c", "d",
}
FILE_SUFFIX = re.compile(r"\.(?:md|txt|rst|py|js|ts|go|java|rs|sh|ps1|conf|cfg|ini|log|toml|html|png|svg)$")

# Versions. The suffix accepts only recognisable pre-release names, so "1.2.3-based" is version 1.2.3.
_PRE = (
    r"(?:(?:a|b|rc)[0-9]+|\.(?:dev|post)[0-9]+)?"
    r"(?:-(?:alpha|beta|rc|preview|pre|dev|snapshot|SNAPSHOT|RC|M[0-9]|canary|next|nightly|slim|alpine)"
    r"(?:[.-]?[0-9A-Za-z]+)*)?(?:\+[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?"
)
_VERSION_END = r"(?![\w%]|[.,][0-9]|/[0-9])"
_PRODUCT = (
    r"(?:Python|Java|JDK|Node(?:\.js)?|PostgreSQL|Postgres|MySQL|MariaDB|MongoDB|Redis|Kafka|RabbitMQ|"
    r"Elasticsearch|Kubernetes|Helm|Docker|Terraform|Go|Ruby|PHP|\.NET|OpenAPI|Swagger|TLS|HTTP(?![ ][1-5][0-9]{2}\b)|"
    r"Spring Boot|Spring|Django|Flask|React|Angular|Ubuntu|Debian|Alpine|SQLite|Gradle|Maven|nginx|"
    r"python|node|postgres|redis|kafka)"
)
_QUOTES = r"[\"'`*]*"
V_VERSION = re.compile(rf"(?<![\w./\\-])[vV]([0-9]+(?:\.[0-9]+)*(?:\.x)?{_PRE}){_VERSION_END}")
DOTTED_VERSION = re.compile(rf"(?<![\w./\\,+$€£-])([0-9]+\.[0-9]+\.(?:[0-9]+|x){_PRE}){_VERSION_END}")
NAMED_VERSION = re.compile(
    r"(?:(?:(?<![A-Za-z])(?:[Vv]ersions?|VERSION|[Vv]erzió\w*|[Rr]elease)|(?<=[a-z])Version)"
    rf"{_QUOTES}(?:[ \t]*[:=|]|[ \t]+is)?[ \t]*{_QUOTES}(?:[<>=~^]+[ ]?)?"
    rf"|(?<![\w.-]){_PRODUCT}{_QUOTES}(?:[ ]version)?(?:[ ]|/|(?=[<>=~^])){_QUOTES}(?:[<>=~^]+[ ]?)?"
    r"|(?:\bimage:[ \t]*|\bFROM[ \t]+)[\"']?[\w./-]+:"
    r"|(?<=[\w\"'])[=~!<>]=)"
    rf"([0-9]+(?:\.[0-9]+)*(?:\.x)?{_PRE}){_VERSION_END}"
)
CARET_VERSION = re.compile(rf"(?<![\w^~])[\^~]([0-9]+\.[0-9]+(?:\.[0-9]+)*{_PRE}){_VERSION_END}")
IP_ADDRESS = re.compile(r"(?<![\w.-])((?:[0-9]{1,3}\.){3}[0-9]{1,3})(/[0-9]{1,2})?(?![\w]|\.[0-9])")
#: "10.200.300" could be a grouped number, so it is neither version nor number.
DOT_GROUPED = re.compile(r"[0-9]{1,3}(?:\.[0-9]{3}){2,}")

PORT_WORD = re.compile(
    r"(?:(?<![A-Za-z])(?:[Pp]ort|PORT)(s|S)?|(?<=[a-z])Port(s)?)"
    rf"{_QUOTES}(?:[ \t]+(?:number|is))*(?:[ \t]*[:=|])?[ \t]*{_QUOTES}([0-9]{{2,5}})(?![\w%]|[.,:/-][0-9])"
)
PORT_COLON = re.compile(
    r"(?:(?:(?<=[\s(`])|^):|(?<=[\"']):(?=[0-9]+[\"'])|\blocalhost:|(?:[0-9]{1,3}\.){3}[0-9]{1,3}:)"
    r"([0-9]{2,5})(?![\w%]|[.,:-][0-9])",
    re.M,
)
PORT_HUNGARIAN = re.compile(r"(?<![\w.,:/-])([0-9]{2,5})-[aeoö]s[ ]port")

_STATUS = r"([1-5](?:[0-9]{2}|xx|XX))"
_STATUS_END = r"(?![\w%]|[.,:-][0-9])"
STATUS_WORD = re.compile(
    r"(?:\bHTTP(?:/[0-9](?:\.[0-9])?)?(?:[ ](?:status|error|response))?(?:[ ]code)?(?:[ ]is|:)?"
    r"|\b(?:[Ss]tatus(?:[ _-]?[Cc]ode)?|[Rr]esponse[ ]code|[Ss]tátuszkód)"
    rf"{_QUOTES}(?:[ ](?:is|of)|[ ]?[:=])?"
    r"|\b(?:[Rr]eturn(?:s|ed|ing)?|[Rr]espond(?:s|ed|ing)?[ ]with|[Rr]eplie[sd][ ]with)(?:[ ](?:an?|the))?"
    rf"(?:[ ]HTTP)?)[ ]?{_QUOTES}{_STATUS}{_STATUS_END}"
)
STATUS_PHRASE = re.compile(
    rf"(?<![\w.,:/$€£-]){_STATUS}(?=((?:[ ](?:OK|Created|Accepted|No Content|Moved Permanently|Found|"
    r"Not Modified|Bad Request|Unauthori[sz]ed|Forbidden|Not Found|Method Not Allowed|Conflict|Gone|"
    r"Unprocessable|Too Many Requests|Internal Server Error|Bad Gateway|Service Unavailable|"
    r"Gateway Timeout|response|status)\b|-[aeoö]s[ ](?:hiba|státusz|válasz)\w*)))"
)
STATUS_CLASS = re.compile(r"(?<![\w.,:/-])([1-5](?:xx|XX))(?!\w)")
#: After a status or "ports", further members of the same list.
LIST_NEXT = re.compile(r"(?:,[ ]?(?:and[ ]|or[ ])?|[ ](?:and|or|és|vagy)[ ]|[ ]?/[ ]?)`?([0-9]{2,5})`?(?![\w%]|[.,:-][0-9])")
#: Counted words that do not turn "returns 404 errors" into a count.
STATUS_NOUNS = {"error", "response"}

CODE_SPAN = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
CODE_TOKEN = re.compile(r"(?:-{1,2}|[$@/~.])?[A-Za-z_{][\w$.:/@{}*\\-]*(?:\(\))?")
IDENTIFIER = re.compile(
    # UPPER_SNAKE and snake_case: an underscore between letters or digits
    r"(?<![\w./\\-])[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+(?![\w/\\])"
    # dotted.keys with at least three parts of two or more characters
    r"|(?<![\w./\\@-])[a-z][\w-]+(?:\.[a-z][\w-]+){2,}(?![\w/\\@])"
    # two-part dotted or camelCase names, only when a value is assigned to them
    r"|(?<![\w./\\@-])(?:[a-z][\w-]+\.[a-z][\w-]+|[a-z]+(?:[A-Z][a-z0-9]*)+)(?=[\"']?[ ]?[:=](?!\w))"
    # long command-line flags
    r"|(?<!\S)--[a-z][a-z0-9]*(?:-[a-z0-9]+)*(?!\w)"
    # codes such as PAY-123 or M-17
    r"|(?<![\w./\\-])[A-Z][A-Z0-9]{0,14}-[0-9]+(?![\w/]|-\w|\.[0-9])"
)

ISO_DURATION = re.compile(
    r"\bP(?=[0-9T])(?:([0-9]+)D)?(?:T(?=[0-9])(?:([0-9]+)H)?(?:([0-9]+)M)?(?:([0-9]+(?:\.[0-9]+)?)S)?)?\b"
)

# Numbers. A blank is a thousands separator only between clean groups of three digits.
_NUMBER = r"(?:[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+(?![0-9])(?:[.,][0-9]+)?|[0-9]+(?:[.,][0-9]+)*)"
NUMBER = re.compile(rf"((?<![\w)\]\-])[-\u2212])?(?<![\w#@\\])({_NUMBER})")
UNIT_WORD = re.compile(r"([ \u00a0\u202f]|-)?([^\W\d_]+)(?!_)")
PERCENT_SIGN = re.compile(r"[ \u00a0\u202f]?%(?![ ]?[0-9(])")
RANGE_NEXT = re.compile(rf"(?:[ ]?[-–—][ ]?|[ ](to|and|or)[ ])({_NUMBER})")
COMPOUND_NEXT = re.compile(r"(?:[ ]and[ ]|[ ])?([0-9]+)")
RATE = re.compile(r"(?:[ ]?/[ ]?|[ ]per[ ]|[ ]an?[ ])([^\W\d_]+)(?![\w])")
#: A unit written into the key: "timeout_ms: 500", "REQUEST_TIMEOUT_SECONDS=30", "| ttlSeconds | 60 |".
KEY_UNIT = re.compile(
    r"(?:[_-](ms|millis|milliseconds|sec|secs|seconds|mins|minutes|hours|days|bytes|kb|mb|gb|mib|gib"
    r"|MS|MILLIS|MILLISECONDS|SEC|SECS|SECONDS|MINS|MINUTES|HOURS|DAYS|BYTES|KB|MB|GB|MIB|GIB)"
    rf"|(?<=[a-z])(Ms|Millis|Seconds|Secs|Minutes|Hours|Days|Bytes)){_QUOTES}[ \t]*[:=|][ \t]*{_QUOTES}$"
)
YEARS = range(1980, 2060)
YEAR_CONTEXT = re.compile(
    r"(?:\b(?:in|since|by|until|from|during|before|after|early|late|mid|copyright|q[1-4])|©|\(c\))[ -]$|\($", re.I
)

# Markers. The first alternative that matches wins, so longer phrases come first.
_MARKERS: tuple[tuple[str, str, str], ...] = (
    ("negation", "must_not", r"(?:must|shall)[ ]+not|mustn['’]t|shan['’]t|forbidden|prohibited|tilos|nem[ ]szabad"),
    ("negation", "no_longer", r"no[ ]longer|not[ ]any[ ]?more|már[ ]nem|többé[ ]nem"),
    ("negation", "never", r"never|soha(?:sem)?|sosem"),
    ("negation", "not", r"cannot|(?:do|does|did|is|are|was|were|has|have|had|ca|wo|would|should|could|need)n['’]t"
                        r"|not(?![ ]only\b)|nem(?![ ]csak\b)|nincs(?:enek)?"),
    ("modal", "must", r"must|shall|required|mandatory|kell|kötelező|köteles"),
    ("modal", "should", r"should|recommended|ajánlott|javasolt|célszerű"),
    ("modal", "optional", r"optional(?:ly)?|opcionális(?:an)?|választható"),
    ("modal", "deprecated", r"deprecated|elavult"),
    ("modal", "planned", r"planned|tervezett|tervezzük"),
    ("modal", "will", r"will"),
    ("modal", "may", r"(?<![0-9][ ])may(?![ ][0-9])|might|lehet"),
)
MARKER = re.compile(
    r"(?<![\w-])(?:" + "|".join(f"({pattern})" for _, _, pattern in _MARKERS) + r")(?![\w-])", re.I
)


# --------------------------------------------------------------------------- numbers

def _plain(value: Decimal) -> str:
    """Decimal text without exponent, trailing zeros or a negative zero."""
    if value == 0:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _parse_number(raw: str, *, hungarian: bool, dot_is_decimal: bool = False) -> Decimal | None:
    """Read a number with separators, or return None when its value is not clear."""
    compact = re.sub(r"[ \u00a0\u202f]", "", raw)
    grouped_by_blank = compact != raw
    digits = re.sub(r"[.,]", "", compact)
    if len(digits) > 15:
        return None
    separators = [char for char in compact if char in ".,"]
    if not separators:
        is_code = len(compact) > 1 and compact.startswith("0")   # "007" is a code, not a quantity
        return None if is_code else Decimal(compact)

    head, *tail = re.split(r"[.,]", compact)
    if len(set(separators)) == 2:
        # "1,234.5" and "1.234,5": the last separator is the decimal one, the others must group cleanly.
        grouping_ok = len(set(separators[:-1])) == 1 and separators[-1] not in separators[:-1]
        grouping_ok = grouping_ok and len(head) <= 3 and all(len(group) == 3 for group in tail[:-1])
        return Decimal(head + "".join(tail[:-1]) + "." + tail[-1]) if grouping_ok else None
    if len(separators) > 1:
        clean_groups = len(head) <= 3 and head != "0" and all(len(group) == 3 for group in tail)
        return Decimal(digits) if clean_groups and separators[0] == "," else None

    decimal_value = Decimal(f"{head}.{tail[0]}")
    looks_grouped = len(tail[0]) == 3 and len(head) <= 3 and head.strip("0") != ""
    if not looks_grouped or grouped_by_blank:
        return decimal_value
    if separators[0] == ".":
        return decimal_value if dot_is_decimal else None
    return None if hungarian else Decimal(digits)


# --------------------------------------------------------------------------- the scanner

class _Unit:
    """The unit found after a number: how to normalise the number and where the unit ends."""

    __slots__ = ("type", "unit", "factor", "end")

    def __init__(self, type_: str, unit: str, factor: Decimal, end: int) -> None:
        self.type = type_
        self.unit = unit
        self.factor = factor
        self.end = end


class _Scanner:
    """One pass over one text. Detectors claim characters so that atoms never overlap."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.taken = bytearray(len(text))
        self.atoms: list[Atom] = []
        self.hungarian = HUNGARIAN_TEXT.search(text) is not None

    # -- bookkeeping

    def free(self, start: int, end: int) -> bool:
        return start < end and not any(self.taken[start:end])

    def block(self, start: int, end: int) -> None:
        self.taken[start:end] = b"\x01" * (end - start)

    def emit(self, type_: str, start: int, end: int, norm: str, unit: str = "") -> bool:
        """Record an atom and claim its characters; False if some of them are already claimed."""
        if not self.free(start, end):
            return False
        self.block(start, end)
        self.atoms.append(Atom(type_, self.text[start:end], norm, unit, start, end))
        return True

    def run(self) -> list[Atom]:
        has_digit = re.search(r"[0-9]", self.text) is not None
        self.urls()
        if has_digit:
            self.dates()
        self.non_values()
        self.endpoints()
        if has_digit:
            self.versions()
            self.ports()
            self.http_statuses()
            self.iso_durations()
        self.identifiers()
        if has_digit:
            self.numbers()
        self.markers()
        return sorted(self.atoms, key=lambda atom: (atom.start, atom.end))

    # -- detectors, in running order

    def urls(self) -> None:
        for match in URL.finditer(self.text):
            raw = match[0].rstrip(".,;:!?*_")
            while raw.endswith(")") and raw.count(")") > raw.count("("):
                raw = raw[:-1].rstrip(".,;:!?*_")
            scheme, _, rest = raw.partition("://")
            if not rest:
                continue
            host, slash, path = rest.partition("/")
            norm = f"{scheme.lower()}://{host.lower()}{slash}{path}".rstrip("/")
            self.emit("url", match.start(), match.start() + len(raw), norm)

    def dates(self) -> None:
        for match in ISO_DATE.finditer(self.text):
            year, *parts, clock, seconds, zone = match.groups()
            month, day = [part for part in parts if part is not None]
            norm = _iso_date(year, month, day)
            if norm and clock:
                zone = {"+00:00": "Z", "+0000": "Z", None: ""}.get(zone, zone)
                norm += f"T{clock}{seconds or ':00'}{zone}"
            self._date(match, norm)
        for match in NUMERIC_DATE.finditer(self.text):
            first, _, second, year = match.groups()
            readings = {_iso_date(year, second, first), _iso_date(year, first, second)} - {None}
            norm = readings.pop() if len(readings) == 1 else (AMBIGUOUS + match[0] if readings else None)
            self._date(match, norm)
        for match in DAY_MONTH_YEAR.finditer(self.text):
            self._date(match, _iso_date(match[3], MONTHS[match[2]], match[1]))
        for match in MONTH_DAY_YEAR.finditer(self.text):
            self._date(match, _iso_date(match[3], MONTHS[match[1]], match[2]))
        for match in HUNGARIAN_DATE.finditer(self.text):
            self._date(match, _iso_date(match[1], MONTHS[match[2]], match[3]))
        for match in MONTH_YEAR.finditer(self.text):
            self._date(match, f"{match[2]}-{MONTHS[match[1]]:02d}")
        for match in DATE_WITHOUT_YEAR.finditer(self.text):
            self.block(*match.span())

    def _date(self, match: re.Match[str], norm: str | None) -> None:
        """Emit a date, or block text that looks like a date but is not a valid one."""
        if norm is None:
            self.block(*match.span())
        else:
            self.emit("date", match.start(), match.end(), norm)

    def non_values(self) -> None:
        """Block numbering, references and link targets."""
        for pattern in (LIST_NUMBER, HEADING_NUMBER, SECTION_LINE, FOOTNOTE, LINK_TARGET, EMAIL, ARXIV_ID, CRON,
                        REFERENCE):
            for match in pattern.finditer(self.text):
                self.block(*match.span())

    def endpoints(self) -> None:
        if "/" not in self.text:
            return
        for match in METHOD_ENDPOINT.finditer(self.text):
            path = match[3].rstrip(".,:;*?")
            closes_code_span = match[2] and match[4] and path == match[3]
            end = match.end() if closes_code_span else match.start(3) + len(path)
            if path:
                self.emit("endpoint", match.start(), end, f"{match[1]} {_path_norm(path)}")
        for match in BARE_PATH.finditer(self.text):
            path = match[0].rstrip(".,:;*?")
            start, end = match.start(), match.start() + len(path)
            in_code = self.text[start - 1:start] == "`" and self.text[end:end + 1] == "`"
            is_file = path.split("/")[1] in FILESYSTEM_ROOTS or FILE_SUFFIX.search(path)
            if is_file:
                if not in_code:      # in a code span the identifier detector takes the whole path
                    self.block(start, end)
            elif in_code or path.count("/") >= 2 or path in WELL_KNOWN_PATHS:
                self.emit("endpoint", start, end, _path_norm(path))

    def versions(self) -> None:
        for match in IP_ADDRESS.finditer(self.text):
            is_address = all(int(octet) <= 255 for octet in match[1].split("."))
            follows_version = re.search(r"version[ :=]*$", self.text[max(0, match.start() - 12):match.start()], re.I)
            if is_address and not follows_version:
                self.emit("identifier", match.start(), match.end(), match[0])
        for match in V_VERSION.finditer(self.text):
            self.emit("version", match.start(), match.end(), match[1].lower())
        for match in DOTTED_VERSION.finditer(self.text):
            if DOT_GROUPED.fullmatch(match[1]):
                self.block(*match.span(1))
            else:
                self.emit("version", *match.span(1), match[1].lower())
        for pattern in (NAMED_VERSION, CARET_VERSION):
            for match in pattern.finditer(self.text):
                is_count = self.unit_at(match.end(1), Decimal(0)) is not None    # "Kafka 3 brokers"
                is_year = match[1].isdigit() and int(match[1]) in YEARS           # "last release 2021"
                if is_year:
                    self.block(*match.span(1))
                elif not is_count:
                    self.emit("version", *match.span(1), match[1].lower())

    def ports(self) -> None:
        for match in PORT_WORD.finditer(self.text):
            self._port(*match.span(3))
            if match[1] or match[2]:   # "ports 80, 443"
                for start, end in self._list_members(match.end(3)):
                    self._port(start, end)
        for pattern in (PORT_COLON, PORT_HUNGARIAN):
            for match in pattern.finditer(self.text):
                self._port(*match.span(1))

    def _port(self, start: int, end: int) -> None:
        digits = self.text[start:end]
        in_range = not digits.startswith("0") and int(digits) <= 65535
        if in_range and self.unit_at(end, Decimal(0)) is None:
            self.emit("port", start, end, digits)

    def http_statuses(self) -> None:
        for match in STATUS_WORD.finditer(self.text):
            if self._status(*match.span(1)):
                for start, end in self._list_members(match.end(1)):
                    if end - start != 3 or not self._status(start, end):
                        break
        for match in STATUS_PHRASE.finditer(self.text):
            self._status(*match.span(1))
            self.block(*match.span(2))      # the "Not" of "404 Not Found" is no negation
        for match in STATUS_CLASS.finditer(self.text):
            self._status(*match.span(1))

    def _status(self, start: int, end: int) -> bool:
        """Emit a status code unless it counts something ("returns 200 rows")."""
        unit = self.unit_at(end, Decimal(0))
        if self.text[start] not in "12345" or (unit is not None and unit.unit not in STATUS_NOUNS):
            return False
        return self.emit("http_status", start, end, self.text[start:end].lower())

    def _list_members(self, position: int) -> Iterator[tuple[int, int]]:
        """Spans of the numbers that continue a list: "502, 503 and 504"."""
        if self.text[position:position + 1] == "`":
            position += 1
        while match := LIST_NEXT.match(self.text, position):
            yield match.span(1)
            position = match.end()

    def iso_durations(self) -> None:
        for match in ISO_DURATION.finditer(self.text):
            days, hours, minutes, seconds = (Decimal(part or 0) for part in match.groups())
            if any(match.groups()):
                total = ((days * 24 + hours) * 60 + minutes) * 60 + seconds
                self.emit("duration", match.start(), match.end(), _plain(total * 1000), "ms")

    def identifiers(self) -> None:
        for match in CODE_SPAN.finditer(self.text):
            token = match[1]
            if CODE_TOKEN.fullmatch(token):
                self.emit("identifier", *match.span(1), token.removesuffix("()"))
        for match in IDENTIFIER.finditer(self.text):
            self.emit("identifier", match.start(), match.end(), match[0])

    # -- numbers with and without units

    def numbers(self) -> None:
        range_unit: _Unit | None = None   # set while the second half of "5-10 s" is expected
        range_start = -1
        for match in NUMBER.finditer(self.text):
            start, end = match.span()
            if not self.free(start, end):
                continue
            is_range_end = match.start(2) == range_start
            if not is_range_end and not self._may_start_value(start):
                continue
            percent = PERCENT_SIGN.match(self.text, end)
            value = _parse_number(match[2], hungarian=self.hungarian, dot_is_decimal=percent is not None)
            if value is None:
                self.block(start, end)
                continue
            if match[1]:
                value = -value

            unit = self.unit_at(end, value, match[2])
            if unit is None and not is_range_end:
                range_start, range_unit = self._range_unit(match)
                if range_unit is not None:
                    self.emit(range_unit.type, start, end, _plain(value * range_unit.factor), range_unit.unit)
                    continue
            if unit is None:
                self._plain_number(start, end, value)
            elif unit.type != "unclear":
                self._with_unit(start, value, unit)

    def _may_start_value(self, start: int) -> bool:
        """Reject digits that belong to something else: 24/7, abc-12, 10:30, .5"""
        before = self.text[max(0, start - 2):start]
        if not before:
            return True
        previous = before[-1]
        if previous == ":":
            return not before[0].isdigit() or len(before) == 1
        if previous in "–—":
            return len(before) == 2 and before[0] == " "
        if previous == "-":
            # "30s-60s": the text before the hyphen is itself a value
            return any(atom.end == start - 1 and atom.type not in ("identifier", "version") for atom in self.atoms[-2:])
        return previous not in "/.+^~'’" and not (previous == "," and before[0].isdigit())

    def _range_unit(self, first: re.Match[str]) -> tuple[int, _Unit | None]:
        """For "5-10 seconds": where the second number starts, and the unit the first one inherits."""
        link = RANGE_NEXT.match(self.text, first.end())
        if link is None:
            return -1, None
        if link[1] == "and" and not re.search(r"\bbetween[ ]$", self.text[max(0, first.start() - 9):first.start()], re.I):
            return -1, None
        unit = self.unit_at(link.end(2), Decimal(0), link[2])
        if unit is None or unit.type == "unclear":
            return -1, None
        return link.start(2), unit

    def _with_unit(self, start: int, value: Decimal, unit: _Unit) -> None:
        total, end = value * unit.factor, unit.end
        if unit.type == "duration":
            total, end = self._compound(total, unit)
        self.emit(unit.type, start, end, _plain(total), unit.unit)

    def _compound(self, total: Decimal, unit: _Unit) -> tuple[Decimal, int]:
        """Add smaller parts: "1h30m", "2 minutes and 30 seconds"."""
        end, last_factor = unit.end, unit.factor
        while link := COMPOUND_NEXT.match(self.text, end):
            part = self.unit_at(link.end(), Decimal(0), link[1], compound=True)
            if part is None or part.type != "duration" or part.factor >= last_factor:
                break
            amount = Decimal(link[1]) * part.factor
            if amount >= last_factor:
                break
            total, end, last_factor = total + amount, part.end, part.factor
        return total, end

    def _plain_number(self, start: int, end: int, value: Decimal) -> None:
        """A number without a unit, unless its surroundings make its meaning doubtful."""
        text = self.text
        after = text[end:end + 2]
        before = text[max(0, start - 100):start]
        if after[:1] and (after[0].isalnum() or after[0] in "_°"):
            return
        if len(after) == 2 and after[0] in "-–—/:.,'’" and (after[1].isalnum() or after[1] in "*_"):
            return
        if re.match(r"[ \u00a0][0-9]", after) or re.search(r"[0-9][ \u00a0]$", before):
            return      # a run such as "36 1 234": phone number or code
        if re.match(r"\.[ ][^\W\d_A-Z]", text[end:end + 3]) and text[end + 2].islower():
            return      # Hungarian ordinal: "3. lépés"
        if re.search(r"[A-Za-z_]:$", before) and end - start >= 4:
            return      # "kafka:9092": port or value?
        if value in YEARS and YEAR_CONTEXT.search(before):
            return      # a year
        currency = CURRENCY_SIGNS.get(before[-1:], "")
        if currency == "$" and value < 10:
            return      # "$1" is a shell or regular expression group
        key = KEY_UNIT.search(before)
        if key:
            word = (key[1] or key[2]).lower()
            word = {"mib": "MiB", "gib": "GiB"}.get(word, word)
            named = self._classify(word, end)
            if named is not None:
                self.emit(named.type, start, end, _plain(value * named.factor), named.unit)
                return
        self.emit("number", start, end, _plain(value), currency)

    # -- units

    def unit_at(self, position: int, value: Decimal, raw: str = "", *, compound: bool = False) -> _Unit | None:
        """The unit written directly after a number, or None. Type 'unclear' means: drop the number."""
        percent = PERCENT_SIGN.match(self.text, position)
        if percent:
            return _Unit("percent", "%", Decimal(1), percent.end())
        match = UNIT_WORD.match(self.text, position)
        if match is None:
            return None
        separator, word, end = match[1], match[2], match.end()
        next_char = self.text[end:end + 1]
        if next_char.isdigit() and not (separator is None and word in ("h", "m", "s")):
            return None
        if separator is None and word == "s" and 1900 <= value <= 2090 and value % 10 == 0:
            return _Unit("unclear", "", Decimal(1), end)      # "1990s"
        if separator is None and word == "m":
            return self._minutes(position - len(raw), end, compound)
        if separator is None and word == "d":
            return _Unit("duration", "ms", DAY, end)
        if word in BIT_OR_BYTE or (separator is None and word in UNCLEAR_SUFFIXES):
            return _Unit("unclear", "", Decimal(1), end)
        magnitude = MAGNITUDES.get(word.lower())
        if magnitude and (separator is None) == (len(word) == 1):
            return self._magnitude(magnitude, end)
        return self._classify(word, end) or self._counted(separator, word, end)

    def _minutes(self, start: int, end: int, compound: bool) -> _Unit:
        """"5m" is minutes only where configuration is being written."""
        before = self.text[max(0, start - 3):start]
        in_configuration = re.search(r"(?:[`:=\"']|[:=][ ]?[\"'`]?)$", before) is not None
        if compound or in_configuration:
            return _Unit("duration", "ms", MINUTE, end)
        return _Unit("unclear", "", Decimal(1), end)

    def _magnitude(self, magnitude: int, end: int) -> _Unit:
        """"10k requests", "2 million users"."""
        noun = UNIT_WORD.match(self.text, end)
        counted = self._counted(noun[1], noun[2], noun.end()) if noun and noun[1] else None
        if counted is None:
            return _Unit("number", "", Decimal(magnitude), end)
        return _Unit("number", counted.unit, Decimal(magnitude), counted.end)

    def _classify(self, word: str, end: int) -> _Unit | None:
        """Durations, sizes, percentages, currencies and rate abbreviations."""
        lower = word.lower()
        factor = DURATION_SYMBOLS.get(word) or DURATION_WORDS.get(lower)
        if factor is None and lower in HUNGARIAN_MINUTES:
            factor = MINUTE
        if factor is None:
            factor = next((f for stem, f in HUNGARIAN_DURATION_STEMS if lower.startswith(stem)), None)
        if factor is None and self.hungarian:
            factor = {"mp": Decimal(1000), "nap": DAY, "napig": DAY, "hét": DAY * 7}.get(lower)
        if factor is not None:
            return _Unit("duration", "ms", factor, end)
        size = SIZE_SYMBOLS.get(word) or SIZE_WORDS.get(lower)
        if size is not None:
            period, rate_end = self._rate(end)
            return _Unit("size", "byte" + period, Decimal(size), rate_end)
        if lower in PERCENT_WORDS:
            return _Unit("percent", "%", Decimal(1), end)
        named = CURRENCY_CODES.get(word) or RATE_ABBREVIATIONS.get(word)
        return _Unit("number", named, Decimal(1), end) if named else None

    def _counted(self, separator: str | None, word: str, end: int) -> _Unit | None:
        """What a plain number counts: "3 retries", "100 concurrent requests per second"."""
        if separator is None or separator == "-":
            return None
        noun = _count_noun(word, any_plural=True)
        if noun is None and word.islower() and word not in STOP_WORDS and word not in NOT_A_PLURAL:
            following = UNIT_WORD.match(self.text, end)
            if following and following[1] == " " and following[2].endswith("s"):
                noun = _count_noun(following[2], any_plural=False)
                end = following.end() if noun else end
        if noun is None:
            return None
        period, end = self._rate(end)
        return _Unit("number", noun + period, Decimal(1), end)

    def _rate(self, end: int) -> tuple[str, int]:
        """An optional "/s" or "per minute" after a unit: ('/second', new end) or ('', end)."""
        match = RATE.match(self.text, end)
        period = PERIODS.get(match[1].lower()) if match else None
        return (f"/{period}", match.end()) if match and period else ("", end)

    # -- markers

    def markers(self) -> None:
        for match in MARKER.finditer(self.text):
            if not self.free(*match.span()):
                continue
            type_, norm, _ = _MARKERS[match.lastindex - 1]
            self.atoms.append(Atom(type_, match[0], norm, "", match.start(), match.end()))


def _iso_date(year: str | int, month: str | int, day: str | int) -> str | None:
    """ISO text of a calendar date, or None if there is no such date."""
    y, m, d = int(year), int(month), int(day)
    if not (1900 <= y <= 2199 and 1 <= m <= 12 and 1 <= d <= monthrange(y, m)[1]):
        return None
    return f"{y:04d}-{m:02d}-{d:02d}"


def _path_norm(path: str) -> str:
    """Path without a trailing slash; the names of path parameters do not matter."""
    path = re.sub(r"\{[^{}]*\}|<\w+>|(?<=/):\w+", "{}", path)
    return path.rstrip("/") or "/"


def _count_noun(word: str, *, any_plural: bool) -> str | None:
    """Canonical singular of a counted thing. With any_plural, unknown English plurals count too."""
    lower = word.lower()
    known = COUNT_UNITS.get(lower)
    if known is None:
        known = next((unit for stem, unit in HUNGARIAN_COUNT_STEMS if lower.startswith(stem)), None)
    if known is not None or not any_plural:
        return known
    is_plural = word.islower() and len(word) >= 4 and word.endswith("s")
    if not is_plural or word.endswith(("ss", "us", "is")) or word in NOT_A_PLURAL or word in STOP_WORDS:
        return None
    if word.endswith("ies"):
        return word[:-3] + "y"
    return word[:-2] if word.endswith(("xes", "ches", "shes", "sses")) else word[:-1]


def extract(text: str) -> list[Atom]:
    """All typed values in ``text``, ordered by start. ``raw == text[start:end]`` for each."""
    return _Scanner(text).run()


def is_reference(atom: Atom, label_text: str) -> bool:
    """True when a value only points at a numbered record: PAY-123, or 14 in a column "ADR"."""
    if atom.type == "identifier":
        return REFERENCE_CODE.fullmatch(atom.raw) is not None
    if atom.type != "number" or atom.unit:
        return False
    words = label_text.split()
    return bool(words) and set(words) <= REFERENCE_WORDS


# --------------------------------------------------------------------------- comparison

def _version_core(norm: str) -> str:
    """A version without trailing zero parts: '2.0' and '2' share the core '2'."""
    return re.sub(r"(?:\.0)+$", "", norm)


def comparable(a: Atom, b: Atom) -> bool:
    """True when it is meaningful to compare the two values.

    Same type and same unit family. Refused as unclear: a count with a unit
    against one without, an ambiguous date against anything but itself, dates
    of different precision, a path with a method against a bare path, and
    versions that differ only in trailing zeros ('2' and '2.0').
    """
    if a.type != b.type or a.unit != b.unit:
        return False
    if a.norm == b.norm:
        return True
    if a.type == "date":
        if a.norm.startswith(AMBIGUOUS) or b.norm.startswith(AMBIGUOUS):
            return False
        return len(a.norm) == len(b.norm)
    if a.type == "endpoint":
        return a.norm.startswith("/") == b.norm.startswith("/")
    if a.type == "version":
        return _version_core(a.norm) != _version_core(b.norm)
    return True


def same_value(a: Atom, b: Atom) -> bool:
    """True when both atoms state the same value ("30s", "30 seconds" and "0.5 min")."""
    return comparable(a, b) and a.norm == b.norm


#: "5 MB": a decimal symbol that people also write for the binary unit.
_DECIMAL_SYMBOL = re.compile(r"(?<![A-Za-z])([KMGT])B\b", re.IGNORECASE)
#: Why a size that only differs so is recorded and not shown.
LOOSE_NOTATION = "the same number, once written with a decimal and once with a binary unit (MB, MiB)"


def same_size_loosely(a: Atom, b: Atom) -> bool:
    """Whether two sizes differ only because one is written "5 MB" where the other is 5 MiB.

    The number must be the same: 5 MB is 5 MiB and 5242880 bytes, and never 6 MiB.
    """
    if a.type != "size" or b.type != "size" or a.norm == b.norm:
        return False

    def binary(atom: Atom) -> str:
        found = [one for one in extract(_DECIMAL_SYMBOL.sub(lambda match: f"{match[1].upper()}iB", atom.raw)) if one.type == "size"]
        return found[0].norm if len(found) == 1 else atom.norm

    return binary(a) == b.norm or a.norm == binary(b)


# --------------------------------------------------------------------------- labels

LABEL_LIMIT = 4
#: How many characters before a value may introduce it.
INTRODUCTION_LIMIT = 400
TABLE_ROW = re.compile(r"[ \t]*\|")
TABLE_RULE = re.compile(r"^[ \t]*\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-*:?[ \t]*)*$")
#: A line that starts something new, so that the text before it does not introduce its values.
STARTS_NEW_BLOCK = re.compile(r"[ \t]*(?:[-*+#>|]|[0-9]+[.)][ \t]|[\"'`]?[\w.-]+[\"'`]?[ \t]*[:=]|$)")
CLAUSE_CUT = re.compile(
    r"[;!?({]|[.:,=](?=[\s\"'`*]|$)|(?<=\w)=|[ ][-–—][ ]"
    r"|\b(?:when|if|because|while|where|and|but|or|és|vagy|ha|de)\b", re.I
)
SENTENCE_END = re.compile(r"[.!?][\"')*_]*\s+(?=[^\Wa-z\d_])")
WORD = re.compile(r"[^\W_]+")
CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
MARKDOWN_LINK = re.compile(r"\[([^\]\n]*)\]\([^)\n]*\)")
TIME_OUT = re.compile(r"\btim(?:e|es|ed|ing)[ -]outs?\b", re.I)
#: A value inside the introducing text; what stands before it describes that other value.
EARLIER_VALUE = re.compile(r"(?<![\w-])[0-9][\w.,%]*(?:[ ](?:ms|s|sec|seconds?|minutes?|hours?|days?|[KMG]i?B|percent))?(?!\w)")
#: "listens on port 8080", "has a timeout of 30 s": the noun phrase right before the value describes it.
NOUN_AFTER_PREPOSITION = re.compile(
    r"\b(?:on|with|at|under|via|using|uses?|has|have|had)[ ]+(?:(?:an?|the)[ ]+)?"
    r"((?:[`*_]*[^\W\d][\w-]*[`*_]*[ ]+){1,3}?)(?:of[ ]+)?(?:(?:up to|about|at most|at least)[ ]+)?[`*_:]*$", re.I
)
SYNONYMS = {"maximum": "max", "minimum": "min", "defaults": "default", "timeouts": "timeout", "maximális": "max"}
QUALIFIERS = {"max", "min", "default"}
#: Words that say how a value is written, not what it describes.
LABEL_NOISE = STOP_WORDS | set(DURATION_WORDS) | set(SIZE_WORDS) | {"ms", "kb", "mb", "gb", "mib", "gib"} | set(
    "value values equals least most wait waits required optional".split()
)
GENERIC_HEADERS = {"value", "values", "setting", "settings", "description", "notes", "note", "unit", "details", "érték"}


def _label_tokens(text: str) -> list[str]:
    """Content words of a fragment, lower-cased, qualifiers such as 'max' first."""
    text = TIME_OUT.sub("timeout", MARKDOWN_LINK.sub(r"\1", text))
    tokens: list[str] = []
    for word in WORD.findall(CAMEL.sub(" ", text)):
        token = SYNONYMS.get(word.lower(), word.lower())
        if len(token) > 1 and not token.isdigit() and token not in LABEL_NOISE and token not in tokens:
            tokens.append(token)
    return sorted(tokens, key=lambda token: token not in QUALIFIERS)


def _join(tokens: list[str]) -> str:
    """At most four tokens: qualifiers, then the words nearest to the value."""
    qualifiers = [token for token in tokens if token in QUALIFIERS]
    others = [token for token in tokens if token not in QUALIFIERS]
    room = max(LABEL_LIMIT - len(qualifiers), 0)
    return " ".join((qualifiers + others[-room:] if room else qualifiers)[:LABEL_LIMIT])


def _cells(line: str) -> list[tuple[int, str]]:
    """Cells of a Markdown table row as (offset in the line, text), without the outer pipes."""
    cells, position = [], 0
    for part in re.split(r"(?<!\\)\|", line):
        cells.append((position, part))
        position += len(part) + 1
    if cells and not cells[0][1].strip():
        cells = cells[1:]
    if cells and not cells[-1][1].strip():
        cells = cells[:-1]
    return cells


@lru_cache(maxsize=16)
def _table_headers(text: str) -> dict[int, tuple[str, ...]]:
    """For each table row, by the offset of its line: the header cells of its table.

    Cached because ``label`` is called once per value, and a large table holds many values.
    """
    headers: dict[int, tuple[str, ...]] = {}
    current: tuple[str, ...] = ()
    previous, offset = "", 0
    for line in text.split("\n"):
        if "|" not in line:
            current = ()
        elif TABLE_RULE.match(line):
            current = tuple(cell for _, cell in _cells(previous))
        elif current:
            headers[offset] = current
        previous = line
        offset += len(line) + 1
    return headers


def _table_label(text: str, atom: Atom, line_start: int, line: str) -> str:
    """First cell of the row plus the header of the value's column, if the header is in the text."""
    cells = _cells(line)
    column = max((i for i, (offset, _) in enumerate(cells) if line_start + offset <= atom.start), default=0)
    headers = _table_headers(text).get(line_start, ())
    header = headers[column] if column < len(headers) else ""
    header_tokens = [token for token in _label_tokens(header) if token not in GENERIC_HEADERS]
    row_tokens = _label_tokens(cells[0][1]) if column > 0 else []
    combined = row_tokens + [token for token in header_tokens if token not in row_tokens]
    return " ".join(sorted(combined, key=lambda token: token not in QUALIFIERS)[:LABEL_LIMIT])


def _introduction(text: str, line_start: int, start: int) -> str:
    """The text of the same sentence before ``start``, across hard line breaks of one paragraph."""
    earliest = max(0, start - INTRODUCTION_LIMIT)     # keeps one-line JSON files affordable
    while line_start > earliest and not STARTS_NEW_BLOCK.match(text, line_start):
        previous = text.rfind("\n", 0, line_start - 1) + 1
        previous_line = text[previous:line_start - 1]
        if not previous_line.strip() or previous_line.lstrip().startswith(("#", "|")):
            break
        line_start = previous
    before = re.sub(r"^[ \t>]*(?:[-*+]|[0-9]+[.)])[ \t]+", "", text[max(line_start, earliest):start])
    ends = [match.end() for match in SENTENCE_END.finditer(before)]
    return before[ends[-1]:] if ends else before


@lru_cache(maxsize=8)
def _line_starts(text: str) -> tuple[int, ...]:
    return (0, *(match.end() for match in re.finditer("\n", text)))


def line_start_of(text: str, position: int) -> int:
    """Where the line of ``position`` begins.

    Looked up instead of searched backwards: a minified script is one line of two million
    characters with twenty thousand values, and searching back from each took minutes.
    """
    starts = _line_starts(text)
    return starts[bisect_right(starts, position) - 1]


def label(text: str, atom: Atom) -> str:
    """What the value describes: 'timeout' for "The timeout is 30 seconds".

    Uses the words that introduce the value in the same clause, line or table
    row. For "a 30 second timeout" the noun after the value is used, because
    the words before the article do not describe the value. '' if unclear.
    """
    line_start = line_start_of(text, atom.start)
    if TABLE_ROW.match(text, line_start):
        line_end = text.find("\n", atom.end)
        return _table_label(text, atom, line_start, text[line_start:line_end if line_end >= 0 else len(text)])

    before = _introduction(text, line_start, atom.start)
    if atom.type not in MARKER_TYPES and re.search(r"\b(?:an?|the)[ ]+[`*_]*$", before, re.I):
        following = re.match(r"[`*_]*((?:[ ][^\W\d_]+){1,2})", text[atom.end:])
        return _join(_label_tokens(following[1])) if following else ""

    earlier = [match.end() for match in EARLIER_VALUE.finditer(before)]
    if earlier:
        before = before[earlier[-1]:]
    phrase = NOUN_AFTER_PREPOSITION.search(before)
    if phrase and not any(word.lower() in STOP_WORDS for word in WORD.findall(phrase[1])):
        tokens = _label_tokens(phrase[1])
        if set(tokens) - QUALIFIERS:
            return _join(tokens)
    # Walk back over the clauses until one has content; a bare qualifier ("by default") is carried along.
    carried: list[str] = []
    for clause in reversed(CLAUSE_CUT.split(before)):
        tokens = _label_tokens(clause)
        if set(tokens) - QUALIFIERS:
            return _join(tokens + [token for token in carried if token not in tokens])
        carried += [token for token in tokens if token not in carried]
    return _join(carried)


# --------------------------------------------------------------------------- storage

BATCH_SIZE = 500


def extract_all(conn: sqlite3.Connection) -> int:
    """Extract atoms for every body not yet processed by this EXTRACTOR_VERSION; commits per batch.

    Rows left by other extractor versions are removed for each body processed,
    so that readers of ``atom`` never see the same value twice.
    """
    processed = 0
    while True:
        bodies = conn.execute(
            "SELECT b.body_hash, b.text FROM body b LEFT JOIN atom_run r"
            " ON r.body_hash = b.body_hash AND r.extractor_version = ?"
            " WHERE r.body_hash IS NULL ORDER BY b.body_id LIMIT ?",
            (EXTRACTOR_VERSION, BATCH_SIZE),
        ).fetchall()
        if not bodies:
            conn.commit()
            return processed
        atom_rows, run_rows = [], []
        for body_hash, text in bodies:
            atoms = extract(text)
            run_rows.append((body_hash, EXTRACTOR_VERSION, len(atoms)))
            atom_rows += [
                (body_hash, a.type, a.raw, a.norm, a.unit, a.start, a.end, EXTRACTOR_VERSION) for a in atoms
            ]
        hashes = [(row[0],) for row in run_rows]
        conn.executemany("DELETE FROM atom WHERE body_hash = ?", hashes)
        conn.executemany("DELETE FROM atom_run WHERE body_hash = ?", hashes)
        conn.executemany(
            'INSERT INTO atom(body_hash, type, raw, norm, unit, start, "end", extractor_version)'
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            atom_rows,
        )
        conn.executemany(
            "INSERT INTO atom_run(body_hash, extractor_version, count) VALUES (?, ?, ?)", run_rows
        )
        conn.commit()
        processed += len(bodies)
