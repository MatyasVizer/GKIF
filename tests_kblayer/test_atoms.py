"""Tests for kblayer.atoms: extraction, comparison, labels and storage."""

from __future__ import annotations

import random
import time
import unittest

from kblayer import atoms, store
from tests_kblayer.helpers import TempCase

# Each case: (text, expected atoms). An expected atom is (type, raw, norm) or (type, raw, norm, unit).
# The list is complete: an atom that is not listed makes the case fail.
Case = tuple[str, list[tuple[str, ...]]]

DURATIONS: list[Case] = [
    ("30s", [("duration", "30s", "30000", "ms")]),
    ("wait 30 seconds", [("duration", "30 seconds", "30000", "ms")]),
    ("wait 30 sec.", [("duration", "30 sec", "30000", "ms")]),
    ("500 ms", [("duration", "500 ms", "500", "ms")]),
    ("2 minutes", [("duration", "2 minutes", "120000", "ms")]),
    ("1.5 h", [("duration", "1.5 h", "5400000", "ms")]),
    ("1,5 h", [("duration", "1,5 h", "5400000", "ms")]),
    ("a 30-second timeout", [("duration", "30-second", "30000", "ms")]),
    ("kept for 7 days", [("duration", "7 days", "604800000", "ms")]),
    ("ttl: 7d", [("duration", "7d", "604800000", "ms")]),
    ("after 1h30m it stops", [("duration", "1h30m", "5400000", "ms")]),
    ("2 minutes and 30 seconds", [("duration", "2 minutes and 30 seconds", "150000", "ms")]),
    ("interval: 5m", [("duration", "5m", "300000", "ms")]),
    ("set `15m` here", [("duration", "15m", "900000", "ms")]),
    ("PT30S", [("duration", "PT30S", "30000", "ms")]),
    ("500 µs", [("duration", "500 µs", "0.5", "ms")]),
    ("5-10 seconds", [("duration", "5", "5000", "ms"), ("duration", "10 seconds", "10000", "ms")]),
    ("from 5 to 10 seconds", [("duration", "5", "5000", "ms"), ("duration", "10 seconds", "10000", "ms")]),
    ("between 1 and 2 hours", [("duration", "1", "3600000", "ms"), ("duration", "2 hours", "7200000", "ms")]),
    ("30s-60s", [("duration", "30s", "30000", "ms"), ("duration", "60s", "60000", "ms")]),
    ("timeout_ms: 500", [("identifier", "timeout_ms", "timeout_ms"), ("duration", "500", "500", "ms")]),
    ("TIMEOUT_SECONDS=30", [("identifier", "TIMEOUT_SECONDS", "TIMEOUT_SECONDS"), ("duration", "30", "30000", "ms")]),
    ("| `ttl_seconds` | 60 |", [("identifier", "ttl_seconds", "ttl_seconds"), ("duration", "60", "60000", "ms")]),
    ("10 000 ms", [("duration", "10 000 ms", "10000", "ms")]),
    ("30 s, not 60 s", [("duration", "30 s", "30000", "ms"), ("negation", "not", "not"),
                        ("duration", "60 s", "60000", "ms")]),
]

SIZES: list[Case] = [
    ("512 MB", [("size", "512 MB", "512000000", "byte")]),
    ("512 MiB", [("size", "512 MiB", "536870912", "byte")]),
    ("2 GiB", [("size", "2 GiB", "2147483648", "byte")]),
    ("64kb", [("size", "64kb", "64000", "byte")]),
    ("memory: 256Mi", [("size", "256Mi", "268435456", "byte")]),
    ("1.5 GB", [("size", "1.5 GB", "1500000000", "byte")]),
    ("4096 bytes", [("size", "4096 bytes", "4096", "byte")]),
    ("10 megabytes", [("size", "10 megabytes", "10000000", "byte")]),
    ("5 MB/s", [("size", "5 MB/s", "5000000", "byte/second")]),
    ("5 MB per second", [("size", "5 MB per second", "5000000", "byte/second")]),
]

NUMBERS: list[Case] = [
    ("99.9%", [("percent", "99.9%", "99.9", "%")]),
    ("99.999% uptime", [("percent", "99.999%", "99.999", "%")]),
    ("5 percent", [("percent", "5 percent", "5", "%")]),
    ("5-10%", [("percent", "5", "5", "%"), ("percent", "10%", "10", "%")]),
    ("3 retries", [("number", "3 retries", "3", "retry")]),
    ("5 replicas", [("number", "5 replicas", "5", "replica")]),
    ("100 requests per second", [("number", "100 requests per second", "100", "request/second")]),
    ("100 req/s", [("number", "100 req/s", "100", "request/second")]),
    ("100 rps", [("number", "100 rps", "100", "request/second")]),
    ("100 concurrent requests", [("number", "100 concurrent requests", "100", "request")]),
    ("3 times a day", [("number", "3 times a day", "3", "time/day")]),
    ("4 widgets", [("number", "4 widgets", "4", "widget")]),
    ("max retries: 5", [("number", "5", "5", "")]),
    ("max = -1", [("number", "-1", "-1", "")]),
    ('{"limit": 20}', [("number", "20", "20", "")]),
    ("1,000 requests", [("number", "1,000 requests", "1000", "request")]),
    ("10 000 users", [("number", "10 000 users", "10000", "user")]),
    ("1,234,567 rows", [("number", "1,234,567 rows", "1234567", "row")]),
    ("a limit of 1,234.5", [("number", "1,234.5", "1234.5", "")]),
    ("a limit of 1.234,5", [("number", "1.234,5", "1234.5", "")]),
    ("a factor of 1,5", [("number", "1,5", "1.5", "")]),
    ("a factor of 0,125", [("number", "0,125", "0.125", "")]),
    ("a factor of 0.75", [("number", "0.75", "0.75", "")]),
    ("a factor of 3.12", [("number", "3.12", "3.12", "")]),
    ("10k requests", [("number", "10k requests", "10000", "request")]),
    ("2 million users", [("number", "2 million users", "2000000", "user")]),
    ("costs €50", [("number", "50", "50", "EUR")]),
    ("costs 50 EUR", [("number", "50 EUR", "50", "EUR")]),
    ("5 percentage points", [("number", "5", "5", "")]),
    ("it is 5. Then stop", [("number", "5", "5", "")]),
    ("Kafka 3 brokers", [("number", "3 brokers", "3", "broker")]),
    ("2 of 3 replicas", [("number", "2", "2", ""), ("number", "3 replicas", "3", "replica")]),
    ("returns 200 rows", [("number", "200 rows", "200", "row")]),
]

VERSIONS: list[Case] = [
    ("release 1.2.3", [("version", "1.2.3", "1.2.3")]),
    ("v2.0", [("version", "v2.0", "2.0")]),
    ("Python 3.12", [("version", "3.12", "3.12")]),
    ("version 3.12.", [("version", "3.12", "3.12")]),
    ("1.4.0-rc.1", [("version", "1.4.0-rc.1", "1.4.0-rc.1")]),
    ("1.2.3-based", [("version", "1.2.3", "1.2.3")]),
    ("TLS 1.2 or newer", [("version", "1.2", "1.2")]),
    ("Java 17", [("version", "17", "17")]),
    ("image: redis:7.2", [("version", "7.2", "7.2")]),
    ("lodash@4.17.21", [("version", "4.17.21", "4.17.21")]),
    ("python>=3.11", [("version", "3.11", "3.11")]),
    ("# 1.2.3.", [("version", "1.2.3", "1.2.3")]),
]

DATES: list[Case] = [
    ("on 2026-12-22", [("date", "2026-12-22", "2026-12-22")]),
    ("2026-12-22T10:30:00Z", [("date", "2026-12-22T10:30:00Z", "2026-12-22T10:30:00Z")]),
    ("2026-12-22 10:30", [("date", "2026-12-22 10:30", "2026-12-22T10:30:00")]),
    ("22 December 2026", [("date", "22 December 2026", "2026-12-22")]),
    ("22nd Dec 2026", [("date", "22nd Dec 2026", "2026-12-22")]),
    ("December 22, 2026", [("date", "December 22, 2026", "2026-12-22")]),
    ("since December 2026", [("date", "December 2026", "2026-12")]),
    ("5 May 2026", [("date", "5 May 2026", "2026-05-05")]),
    ("03/04/2026", [("date", "03/04/2026", "ambiguous:03/04/2026")]),
    ("22/12/2026", [("date", "22/12/2026", "2026-12-22")]),
    ("12/22/2026", [("date", "12/22/2026", "2026-12-22")]),
    ("## 2026-12-22", [("date", "2026-12-22", "2026-12-22")]),
]

NETWORK: list[Case] = [
    ("listens on :8080", [("port", "8080", "8080")]),
    ("port 8080", [("port", "8080", "8080")]),
    ("containerPort: 8080", [("identifier", "containerPort", "containerPort"), ("port", "8080", "8080")]),
    ("SERVER_PORT=8080", [("identifier", "SERVER_PORT", "SERVER_PORT"), ("port", "8080", "8080")]),
    ("ports 80, 443 and 8443", [("port", "80", "80"), ("port", "443", "443"), ("port", "8443", "8443")]),
    ("localhost:5432", [("port", "5432", "5432")]),
    ("HTTP 503", [("http_status", "503", "503")]),
    ("returns 404 when missing", [("http_status", "404", "404")]),
    ("status 429", [("http_status", "429", "429")]),
    ("status code: 201", [("http_status", "201", "201")]),
    ("returns 502, 503 or 504", [("http_status", "502", "502"), ("http_status", "503", "503"),
                                 ("http_status", "504", "504")]),
    ("184 responses", [("number", "184 responses", "184", "response")]),
    ("a 404 Not Found", [("http_status", "404", "404")]),
    ("any 5xx", [("http_status", "5xx", "5xx")]),
    ("GET /v1/payments/{id}", [("endpoint", "GET /v1/payments/{id}", "GET /v1/payments/{}")]),
    ("POST `/v1/payments`", [("endpoint", "POST `/v1/payments`", "POST /v1/payments")]),
    ("call /api/orders.", [("endpoint", "/api/orders", "/api/orders")]),
    ("call `/orders`", [("endpoint", "/orders", "/orders")]),
    ("see https://Example.com:8443/v1/a?b=2.", [
        ("url", "https://Example.com:8443/v1/a?b=2", "https://example.com:8443/v1/a?b=2")]),
    ("[docs](https://example.com/v2)", [("url", "https://example.com/v2", "https://example.com/v2")]),
    ("redis://cache:6379/0", [("url", "redis://cache:6379/0", "redis://cache:6379/0")]),
]

IDENTIFIERS: list[Case] = [
    ("set DB_HOST", [("identifier", "DB_HOST", "DB_HOST")]),
    ("set max_retries", [("identifier", "max_retries", "max_retries")]),
    ("set spring.datasource.url", [("identifier", "spring.datasource.url", "spring.datasource.url")]),
    ("server.name = x", [("identifier", "server.name", "server.name")]),
    ("run `kubectl`", [("identifier", "kubectl", "kubectl")]),
    ("call `retry()`", [("identifier", "retry()", "retry")]),
    ("use `eu-west-1`", [("identifier", "eu-west-1", "eu-west-1")]),
    ("pass --max-wait now", [("identifier", "--max-wait", "--max-wait")]),
    ("uses SHA-256", [("identifier", "SHA-256", "SHA-256")]),
    ("at 10.0.0.1", [("identifier", "10.0.0.1", "10.0.0.1")]),
    ("in `/etc/app.conf`", [("identifier", "/etc/app.conf", "/etc/app.conf")]),
    ("`30s`", [("duration", "30s", "30000", "ms")]),
]

MARKERS: list[Case] = [
    ("it does not retry", [("negation", "not", "not")]),
    ("it never retries", [("negation", "never", "never")]),
    ("no longer used", [("negation", "no longer", "no_longer")]),
    ("you must not retry", [("negation", "must not", "must_not")]),
    ("it doesn't retry", [("negation", "doesn't", "not")]),
    ("it can’t retry", [("negation", "can’t", "not")]),
    ("clients must retry", [("modal", "must", "must")]),
    ("the key is required", [("modal", "required", "must")]),
    ("clients should retry", [("modal", "should", "should")]),
    ("clients may retry", [("modal", "may", "may")]),
    ("an optional key", [("modal", "optional", "optional")]),
    ("deprecated planned", [("modal", "deprecated", "deprecated"), ("modal", "planned", "planned")]),
    ("it will retry", [("modal", "will", "will")]),
    ("should not retry", [("modal", "should", "should"), ("negation", "not", "not")]),
]

HUNGARIAN: list[Case] = [
    ("Az időkorlát 30 másodperc.", [("duration", "30 másodperc", "30000", "ms")]),
    ("legfeljebb 5 percig", [("duration", "5 percig", "300000", "ms")]),
    ("2 óra múlva", [("duration", "2 óra", "7200000", "ms")]),
    ("az 1,5 óra", [("duration", "1,5 óra", "5400000", "ms")]),
    ("99,9 százalék", [("percent", "99,9 százalék", "99.9", "%")]),
    ("3 példány fut", [("number", "3 példány", "3", "instance")]),
    ("5 újrapróbálkozás", [("number", "5 újrapróbálkozás", "5", "retry")]),
    ("2026. december 22.", [("date", "2026. december 22", "2026-12-22")]),
    ("a 8080-as port", [("port", "8080", "8080")]),
    ("404-es hiba", [("http_status", "404", "404")]),
    ("nem indul", [("negation", "nem", "not")]),
    ("soha ne állítsd le", [("negation", "soha", "never")]),
    ("tilos leállítani", [("negation", "tilos", "must_not")]),
    ("nem szabad leállítani", [("negation", "nem szabad", "must_not")]),
    ("le kell állítani", [("modal", "kell", "must")]),
    ("kötelező mező", [("modal", "kötelező", "must")]),
    ("lehet üres", [("modal", "lehet", "may")]),
    ("opcionális mező", [("modal", "opcionális", "optional")]),
    ("tervezett funkció", [("modal", "tervezett", "planned")]),
    ("elavult mező", [("modal", "elavult", "deprecated")]),
    ("A jegyzet nem állítja, hogy az M-17 hibás.", [("negation", "nem", "not"), ("identifier", "M-17", "M-17")]),
]

LAYOUT: list[Case] = [
    ("| Name | Default |\n|---|---:|\n| Timeout | 30 s |", [("duration", "30 s", "30000", "ms")]),
    ("1. Wait 30 s\n2. Retry 3 times", [("duration", "30 s", "30000", "ms"), ("number", "3 times", "3", "time")]),
    ("## 2.1 Limits\nThe limit is 5", [("number", "5", "5", "")]),
    ("```yaml\nreplicas: 3\n```", [("number", "3", "3", "")]),
    ("**30 s**", [("duration", "30 s", "30000", "ms")]),
]

#: Texts that must not produce any atom.
NEGATIVE = [
    "", " \n\n ", "Plain English words only.", "1. First\n2. Second", "1) First", "## 3. Timeouts",
    "## 2.1 Scope", "3.1 Scope", "| --- | ---: |", "|---|---|", "-----", "see section 3", "Step 2",
    "ADR 14", "ADRs 14 and 15", "| ADR 14 | Use Kafka |", "PR 55", "issue 812", "see #812", "pull request 7",
    "(ADR #14)", "PEP 8", "§ 4",
    "Phase 1 to 3", "Figure 4", "RFC 7231", "a footnote[1]", "issue #123", "support 24/7", "at 10:30",
    "1.500", "az 1,500", "a 5m cable", "100 Mb", "the 1990s", "in 2026", "22 December", "on May 5",
    "call +36 1 234 5678", "0 3 * * *", "a 3-way merge", "the 2nd one", "1/2 done", "code 007",
    "e.g. this and/or that", "TCP/IP", "mail a.b@example.com", "[text](../v2/file_name.md)",
    "3. lépés", "not only this", "nem csak ez", "color #123456", "abc-12", "sha256", "0x1F", "</div>",
    "GitHub and iPhone", "/usr/local/bin", "10.200.300", "31/02/2026", "kafka:9092", "echo $1",
    "arXiv 2411.02400", "an 8B model", "last release 2021", "(2008)", "a must-have", "1,2,3", "the 5th of 7th", "lehetőség", "well-known names",
]

POSITIVE = DURATIONS + SIZES + NUMBERS + VERSIONS + DATES + NETWORK + IDENTIFIERS + MARKERS + HUNGARIAN + LAYOUT


def only(text: str, type_: str | None = None) -> atoms.Atom:
    """The single atom of a text (or the single one of a type)."""
    found = [atom for atom in atoms.extract(text) if type_ in (None, atom.type)]
    if len(found) != 1:
        raise AssertionError(f"expected one atom in {text!r}, got {found}")
    return found[0]


class ExtractTest(unittest.TestCase):
    def test_table_is_large_enough(self) -> None:
        self.assertGreaterEqual(len(POSITIVE) + len(NEGATIVE), 120)
        self.assertGreaterEqual(len(NEGATIVE), 25)

    def test_positive_cases(self) -> None:
        for text, expected in POSITIVE:
            with self.subTest(text=text):
                wanted = [case if len(case) == 4 else (*case, "") for case in expected]
                self.assertEqual([(a.type, a.raw, a.norm, a.unit) for a in atoms.extract(text)], wanted)

    def test_negative_cases(self) -> None:
        for text in NEGATIVE:
            with self.subTest(text=text):
                self.assertEqual(atoms.extract(text), [])

    def test_every_type_is_covered(self) -> None:
        seen = {atom[0] for _, expected in POSITIVE for atom in expected}
        self.assertEqual(seen, set(atoms.ATOM_TYPES))


class PropertyTest(unittest.TestCase):
    FRAGMENTS = [case[0] for case in POSITIVE] + NEGATIVE
    GLUE = ["", " ", "\n", ", ", ". ", "-", ":", " | ", "`", "**", "(", ")", "/", "=", "ő", "😀", "\u00a0", "%", "٣"]

    def test_offsets_order_and_overlap(self) -> None:
        rng = random.Random(20261222)
        for _ in range(600):
            text = "".join(rng.choice(self.FRAGMENTS) + rng.choice(self.GLUE) for _ in range(rng.randint(1, 8)))
            if rng.random() < 0.3:
                characters = list(text)
                rng.shuffle(characters)
                text = "".join(characters)
            with self.subTest(text=text):
                found = atoms.extract(text)
                end = 0
                for atom in found:
                    self.assertEqual(atom.raw, text[atom.start:atom.end])
                    self.assertIsInstance(atom.norm, str)
                    self.assertTrue(atom.norm)
                    self.assertIn(atom.type, atoms.ATOM_TYPES)
                    self.assertGreaterEqual(atom.start, end)
                    end = atom.end
                    self.assertTrue(atoms.same_value(atom, atom))
                    self.assertLessEqual(len(atoms.label(text, atom).split()), 4)
                self.assertEqual(found, atoms.extract(text))


class SizeNotationTest(unittest.TestCase):
    def test_a_decimal_symbol_for_a_binary_unit(self):
        def size(text: str):
            return next(atom for atom in atoms.extract(text) if atom.type == "size")

        for one, other, expected in (("5MB", "5 MiB", True), ("5 MB", "5242880 bytes", True), ("2 GiB", "2GB", True),
                                     ("5 MB", "6 MiB", False), ("5 MB", "5 GiB", False), ("5 MiB", "5 MiB", False),
                                     ("6 MB", "6000000 bytes", False)):
            with self.subTest(one=one, other=other):
                self.assertEqual(atoms.same_size_loosely(size(one), size(other)), expected)
                self.assertEqual(atoms.same_size_loosely(size(other), size(one)), expected)


class LongLineTest(unittest.TestCase):
    def test_values_in_one_very_long_line_take_time_in_proportion(self):
        import time

        text = "".join(f'"wait{number}":"{number} ms",' for number in range(1, 60_001))
        found = [atom for atom in atoms.extract(text) if atom.type == "duration"][::3]
        self.assertGreater(len(found), 10_000)
        start = time.perf_counter()
        labels = [atoms.label(text, atom) for atom in found]
        self.assertLess(time.perf_counter() - start, 15)
        self.assertIn("wait", labels[5])

    def test_the_line_of_a_position(self):
        text = "a\n\nbc\n"
        self.assertEqual([atoms.line_start_of(text, at) for at in range(len(text) + 1)], [0, 0, 2, 3, 3, 3, 6])


class LargeTextTest(unittest.TestCase):
    def test_repetitive_text_is_not_quadratic(self) -> None:
        """Before their repeats were bounded, some of these took 8 to 40 seconds each."""
        def seconds(text: str) -> float:
            started = time.perf_counter()
            atoms.extract(text)
            return time.perf_counter() - started

        for unit in ("-a", " ", "ab.", "100 ", "1 2 ", "a.b"):
            with self.subTest(unit=unit):
                quarter = seconds(unit * (25_000 // len(unit)))
                whole = seconds(unit * (100_000 // len(unit)))
                # Four times the text. Quadratic work would take sixteen times as long; a busy
                # machine must not fail the test, so the bound is on growth unless it is fast anyway.
                self.assertLess(whole, max(5.0, 10 * max(quarter, 0.05)))


class CompareTest(unittest.TestCase):
    SAME = [
        ("30s", "30 seconds"), ("30s", "0.5 min"), ("30 másodperc", "30 seconds"), ("90 s", "PT1M30S"),
        ("1 GB", "1000 MB"), ("1 GiB", "1024 MiB"), ("5%", "5 percent"), ("v2.0", "version 2.0"),
        ("1,000 requests", "1000 requests"), ("3 retries", "3 újrapróbálkozás"),
        ("2026-12-22", "22 December 2026"), ("03/04/2026", "03/04/2026"),
        ("GET /v1/a/{id}", "GET /v1/a/{paymentId}"), ("port 8080", ":8080"), ("tilos", "must not"),
        ("required", "must"), ("100 rps", "100 requests per second"),
    ]
    DIFFERENT = [
        ("30 s", "60 s"), ("512 MB", "512 MiB"), ("version 2.0", "2.0.1"), ("3 retries", "5 retries"),
        ("2026-12-22", "2026-12-23"), ("GET /v1/a", "POST /v1/a"), ("HTTP 503", "HTTP 504"), ("must", "may"),
    ]
    NOT_COMPARABLE = [
        ("30 s", "30 MB"), ("3 retries", "3 replicas"), ("limit: 3", "3 retries"), ("5 MB", "5 MB/s"),
        ("03/04/2026", "2026-04-03"), ("December 2026", "2026-12-22"), ("GET /v1/a", "/v1/a"),
        ("v2", "v2.0"), ("5%", "limit: 5"), ("port 8080", "limit: 8080"),
    ]

    def check(self, pairs: list[tuple[str, str]], comparable: bool, same: bool) -> None:
        for left, right in pairs:
            with self.subTest(left=left, right=right):
                a, b = only(left), only(right)
                for x, y in ((a, b), (b, a)):
                    self.assertEqual(atoms.comparable(x, y), comparable)
                    self.assertEqual(atoms.same_value(x, y), same)

    def test_same(self) -> None:
        self.check(self.SAME, comparable=True, same=True)

    def test_different(self) -> None:
        self.check(self.DIFFERENT, comparable=True, same=False)

    def test_not_comparable(self) -> None:
        self.check(self.NOT_COMPARABLE, comparable=False, same=False)


class ReferenceTest(unittest.TestCase):
    def test_values_beside_a_reference_survive(self) -> None:
        self.assertEqual(only("PR 55 sets the timeout to 30 s").norm, "30000")
        self.assertEqual(only("ADR 14 allows 3 retries").norm, "3")

    def test_references_as_values(self) -> None:
        for text, expected in (("| ADR | T |\n|---|---|\n| 14 | x |", True), ("see PAY-12", True),
                               ("| Retries | T |\n|---|---|\n| 14 | x |", False), ("ADR: 30 s", False),
                               ("set max_retries", False)):
            with self.subTest(text=text):
                atom = only(text)
                self.assertIs(atoms.is_reference(atom, atoms.label(text, atom)), expected)


class LabelTest(unittest.TestCase):
    CASES = [
        ("The timeout is 30 seconds", "duration", "timeout"),
        ("timeout: 30s", "duration", "timeout"),
        ("timeout = 30s", "duration", "timeout"),
        ("- **Max retries**: 5", "number", "max retries"),
        ("maxRetries: 5", "number", "max retries"),
        ("REQUEST_TIMEOUT=30s", "duration", "request timeout"),
        ('{"name": "x", "timeout": 30}', "number", "timeout"),
        ("| Name | Default |\n|---|---|\n| Timeout | 30 s |", "duration", "default timeout"),
        ("| Name | Value |\n|---|---|\n| Timeout | 30 s |", "duration", "timeout"),
        ("| Timeout | 30 s |", "duration", "timeout"),
        ("30 seconds", "duration", ""),
        ("It uses a 30 second timeout", "duration", "timeout"),
        ("The cache is large. The timeout is 30 s", "duration", "timeout"),
        ("The replica count is 3 and the timeout is 30 s", "duration", "timeout"),
        ("The gateway timeout\nis 30 s", "duration", "gateway timeout"),
        ("# Limits\n30 s", "duration", ""),
        ("Az időkorlát 30 másodperc", "duration", "időkorlát"),
        ("one two three four five six is 30 s", "duration", "three four five six"),
        ("Retry limit 5 with 30 s", "duration", ""),
        ("The service listens on port 8080", "port", "port"),
        ("The gateway has a timeout of 30 s", "duration", "timeout"),
        ("The size of the queue is 30", "number", "size queue"),
        ("Supported: Python 3.12", "version", "python"),
    ]
    PARAPHRASES = [
        ("The request timeout is 30 seconds.", "request_timeout: 30s"),
        ("The default timeout is 30 s.", "The timeout defaults to 30 s."),
        ("The default timeout is 30 s.", "The timeout, by default, is 30 s."),
        ("The maximum upload size is 5 MB.", "- Max upload size: 5 MB"),
        ("The upload limit is set to 5 MB.", "| Upload limit | 5 MB |"),
        ("Requests time out after 30 s.", "The requests timeout is 30 s."),
    ]

    def test_labels(self) -> None:
        for text, type_, expected in self.CASES:
            with self.subTest(text=text):
                self.assertEqual(atoms.label(text, only(text, type_)), expected)

    def test_paraphrases_share_a_label(self) -> None:
        for left, right in self.PARAPHRASES:
            with self.subTest(left=left, right=right):
                label = atoms.label(left, only(left))
                self.assertTrue(label)
                values = [a for a in atoms.extract(right) if a.type != "identifier"]
                self.assertEqual(atoms.label(right, values[0]), label)


class ExtractAllTest(TempCase):
    def test_writes_rows_and_is_idempotent(self) -> None:
        conn = self.index()
        with_atoms = store.put_body(conn, "The timeout is 30 seconds and it must not change.")
        without = store.put_body(conn, "Plain words.")
        self.assertEqual(atoms.extract_all(conn), 2)
        self.assertFalse(conn.in_transaction)
        rows = conn.execute("SELECT * FROM atom WHERE body_hash = ? ORDER BY start", (with_atoms,)).fetchall()
        self.assertEqual([(r["type"], r["norm"], r["unit"]) for r in rows],
                         [("duration", "30000", "ms"), ("negation", "must_not", "")])
        runs = {r["body_hash"]: r["count"] for r in conn.execute("SELECT * FROM atom_run")}
        self.assertEqual(runs, {with_atoms: 2, without: 0})
        self.assertEqual(atoms.extract_all(conn), 0)
        self.assertEqual(conn.execute("SELECT count(*) FROM atom").fetchone()[0], 2)

    def test_only_new_bodies_and_several_batches(self) -> None:
        conn = self.index()
        total = atoms.BATCH_SIZE + 7
        for number in range(total):
            store.put_body(conn, f"limit: {number + 1}")
        self.assertEqual(atoms.extract_all(conn), total)
        store.put_body(conn, "limit: 30 s")
        self.assertEqual(atoms.extract_all(conn), 1)
        self.assertEqual(conn.execute("SELECT count(*) FROM atom").fetchone()[0], total + 1)

    def test_rows_of_an_older_version_are_replaced(self) -> None:
        conn = self.index()
        body = store.put_body(conn, "limit: 5")
        conn.execute("INSERT INTO atom(body_hash, type, raw, norm, unit, start, \"end\", extractor_version)"
                     " VALUES (?, 'number', '5', '5', '', 7, 8, 'old')", (body,))
        conn.execute("INSERT INTO atom_run VALUES (?, 'old', 1)", (body,))
        self.assertEqual(atoms.extract_all(conn), 1)
        versions = [r[0] for r in conn.execute("SELECT extractor_version FROM atom")]
        self.assertEqual(versions, [atoms.EXTRACTOR_VERSION])


if __name__ == "__main__":
    unittest.main()
