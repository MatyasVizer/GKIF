"""Withhold secret-looking values from text before it is stored or shown.

``redact`` replaces each such value with ``MARKER``, in place: line breaks are never touched,
so line numbers stay valid. Running it on its own output changes nothing. ``looks_secret`` is
the same judgement for one key and its value; the system map uses it.

What counts as a secret
    * The value of a key that names one: password, passphrase, secret, token, credential, or a
      "key" with an owner such as api, access, private or signing (``key_strength`` 2).
    * A long random-looking value of a key that only may name one: key, auth, session, salt,
      certificate, and keys about a secret such as ``token_id`` (``key_strength`` 1).
    * The body of a private-key or certificate block, the user part of a URL or connection
      string that has a password, the credentials of an authorisation header, and access keys
      in the published formats of well-known vendors, wherever they stand.
    * Every value under ``data`` and ``stringData`` of a Kubernetes Secret.

What is left on purpose
    Settings about a secret (``TOKEN_TTL=900``, ``password_min_length: 12``), references
    (``${DB_PASSWORD}``, ``/run/secrets/db``), placeholders (``<token>``), truth values and
    words such as "required", public keys, and expressions in program code. In prose only a
    single word after "password:" or a password-like one after "password" or "password is" is taken.

A missed odd case is preferred to withholding ordinary configuration.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterator

#: Change this whenever the output for any text changes: stored text is then rebuilt.
RULES_VERSION = "redact-1"

#: Stands for a withheld value. "<" keeps it out of URL values, it is a plain YAML scalar,
#: and it holds no typed value, so nothing can compare it.
MARKER = "<redacted>"
_XML_MARKER = "&lt;redacted&gt;"


@dataclass(frozen=True)
class Redacted:
    """Text without its secrets, and how many values were withheld."""

    text: str
    count: int


# --------------------------------------------------------------------------- key names

_STRONG_WORDS = frozenset("password passwd passphrase passcode pwd secret token credential cred".split())
_STRONG_ENDINGS = ("secret", "secrets", "token", "credential", "credentials", "apikey", "accesskey",
                   "secretkey", "privatekey", "signingkey", "encryptionkey", "masterkey", "authkey",
                   "accountkey", "sharedkey")
#: Words that make the "key" after them a secret. "partition key" and "cache key" are none.
_KEY_OWNERS = frozenset(
    "api access secret private signing encryption encrypt auth master account shared storage ssh "
    "hmac jwt webhook license subscription deploy integration".split())
#: Words that make the "pass" after them a password.
_PASS_OWNERS = frozenset(
    "db database smtp mail email user redis mysql postgres pg pgsql admin root ftp http basic "
    "auth mqtt rabbitmq ldap proxy api mongo mongodb".split())
_WEAK_WORDS = frozenset(
    "key auth authorization pass pin salt session cookie signature sig cert certificate nonce".split())
#: After a secret word these say that the value describes the secret and is not the secret.
_ABOUT = frozenset(
    "ttl expiry expires expire expiration lifetime age timeout ms millis second seconds minute minutes "
    "hour hours day days length len min max size count limit quota rate per bucket budget url uri "
    "endpoint path file dir directory location name names header type kind issuer audience algorithm "
    "alg policy rotation interval enabled disabled required optional ref reference id ids version "
    "prefix suffix field param parameter attempts retries scope scopes provider source store manager "
    "service host port env var variable message error label hint placeholder title description help format encoding "
    "helper reset window leeway skew cache mode strategy usage owner role grace".split())
#: Before a secret word: a count, a question, or the name of an object that holds secrets.
_ABOUT_BEFORE = frozenset(
    "max min num number total count existing pull has is use enable disable require required "
    "allow invalid missing expired forgot no without".split())
#: Last parts of a dotted key that say nothing without the part before them.
_GENERIC_LAST = frozenset("key keys value default plain text literal".split())


def _words(name: str) -> list[str]:
    split = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)
    return [word.lower() for word in re.findall(r"[A-Za-z]+", split)]


def _is_strong_word(words: list[str], index: int) -> bool:
    word = words[index]
    before = words[index - 1] if index else ""
    singular = word[:-1] if word.endswith("s") else word
    if word in _STRONG_WORDS or singular in _STRONG_WORDS:
        return True
    if "passw" in word or word.endswith(_STRONG_ENDINGS):
        return True
    return (singular == "key" and before in _KEY_OWNERS) or (word == "pass" and before in _PASS_OWNERS)


@lru_cache(maxsize=20_000)
def key_strength(name: str) -> int:
    """2: the key names a secret. 1: it may, so only a random-looking value counts. 0: no."""
    parts = [part for part in re.split(r"[.\[\]/:]+", name) if part]
    if not parts:
        return 0
    words = _words(parts[-1])
    if len(parts) > 1 and set(words) <= _GENERIC_LAST:
        words = _words(parts[-2]) + words
    strong = [i for i in range(len(words)) if _is_strong_word(words, i)]
    if strong:
        about = _ABOUT & set(words[strong[-1] + 1:]) or _ABOUT_BEFORE & set(words[:strong[0]])
        return 1 if about else 2
    if "public" in words:
        return 0
    return 1 if words and (words[-1] in _WEAK_WORDS or words[-1].rstrip("s") in _WEAK_WORDS) else 0


def _is_password_key(name: str) -> bool:
    return bool(re.search(r"passw|passphrase|passcode|pwd|pass$", name, re.IGNORECASE))


# --------------------------------------------------------------------------- values

_PLAIN_WORDS = frozenset(
    "true false yes no on off null nil none undefined unset empty required optional enabled disabled "
    "inherit include omit same-origin string str int integer number boolean bool bytes text varchar "
    "object any unknown tbd todo n/a na bearer basic digest jwt opaque oauth oauth2 oidc saml hs256 "
    "rs256 es256 sha256 sha512 bcrypt argon2 argon2id scrypt base64 vault authentication "
    "authorization auth scheme header hidden masked redacted rotated expired invalid valid missing "
    "changed encrypted hashed read write".split())
#: Parts of a format string that stand for a value: "{user}:{password}", "%s:%s".
_SLOT = re.compile(r"\{[^{}]*\}|%(?:\(\w+\))?[-+0-9.]*[a-z]")
_REFERENCE = re.compile(
    r"\$\{\{.*\}\}|\$\{[^{}]*\}|\$\(.*\)?|\$[A-Z_][A-Z0-9_]*|\$[a-z_]+|\$env:\w+|\{\{.*\}\}|#\{.*\}"
    r"|\{[\w.\[\]()]*\}|%[\w()]+%?s?|<[^<>]*>|&lt;.*&gt;|\[[\w :#-]+\]"
    r"|(?:vault|op|env|file|ssm|secretsmanager|awssm|gcpsm|keyvault|sops|ref|arn|projects)[:/].*"
    r"|@Microsoft\.KeyVault\(.*", re.DOTALL)
_MASK = re.compile(r"(?:[*•·#._-]|[xX](?=[xX*]|$)){3,}|\.{2,}|…")
_PATH = re.compile(r"(?:~|\.{1,2})?/[\w.@-]+(?:/[\w.@-]+)*/?|[A-Za-z]:\\.*|[\w./-]+\.(?:pem|key|crt|cer|p12|jks|pfx|"
                   r"json|ya?ml|txt|env)")
_PLAIN_URL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://.*", re.DOTALL)
_QUANTITY = re.compile(r"\d+(?:[.,]\d+)*[ ]?(?:%|[A-Za-z]{1,7})")
_VARIABLE_NAME = re.compile(r"[A-Z][A-Z]*(?:_[A-Z]+)+")
#: "^4.0.0" beside a package whose name ends in "tokens".
_VERSION_RANGE = re.compile(r"[\^~<>=v ]+\d+(?:\.[\dx*]+)+[\w.+-]*")
_NAME_LIKE = re.compile(r"[a-z]+(?:[-_./:][a-z]+)+")
_WITH_DEFAULT = re.compile(r"\$\{[\w.\-]*?(?::[-=]?(?![?+])|-)([^{}\n]+)\}")

#: Published formats of access keys and tokens.
_KNOWN = re.compile(
    r"(?<![A-Za-z0-9])(?:(?:AKIA|ASIA)[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}"
    r"|glpat-[\w-]{16,}|xox[abeoprs]-[\w-]{10,}|[sr]k_(?:live|test)_[A-Za-z0-9]{10,}"
    r"|sk-(?:ant-|proj-)?[\w-]{20,}|AIza[\w-]{35}|npm_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{30,}"
    r"|SG\.[\w-]{16,}\.[\w-]{16,}|dop_v1_[0-9a-f]{40,}|shp(?:at|ss|ca|pa)_[0-9a-fA-F]{32}"
    r"|eyJ[\w-]{8,}\.[\w-]{8,}(?:\.[\w-]*)?|(?<=hooks\.slack\.com/services/)[\w/]{20,})")


def _random_looking(value: str) -> bool:
    """Long, one word, and mixing digits and letters in a way that names do not."""
    if len(value) < 16 or not re.fullmatch(r"[A-Za-z0-9+/=_.~-]+", value):
        return False
    if re.fullmatch(r"[0-9a-fA-F]{24,}", value) and re.search(r"[a-fA-F]", value) and re.search(r"\d", value):
        return True
    classes = ["d" if c.isdigit() else "u" if c.isupper() else "l" if c.isalpha() else "" for c in value]
    changes = sum(1 for a, b in zip(classes, classes[1:]) if a and b and a != b)
    # Camel case changes class too, so a value needs digits as well as many changes.
    return "d" in classes and ("u" in classes or "l" in classes) and changes >= max(4, len(value) // 5)


def _password_like(value: str) -> bool:
    """One word that mixes letters with digits or signs, and is no quantity, date or name."""
    if len(value) < 6 or re.search(r"\s", value) or _is_plain(value) or _QUANTITY.fullmatch(value):
        return False
    if re.fullmatch(r"v?\d+(?:[.-]\w+)+|[A-Z]+-\d+|[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+", value) or "(" in value:
        return False
    return bool(re.search(r"[A-Za-z]", value) and re.search(r"[0-9!@#$%^&*?]", value))


def _is_plain(value: str) -> bool:
    """True for a value that is no secret whatever its key: a word, a reference, a path."""
    value = value.strip()
    if not value.strip("\"'") or value.lower() in _PLAIN_WORDS or _MASK.fullmatch(value):
        return True
    if _SLOT.search(value) and not re.search(r"\w", _SLOT.sub("", value)):
        return True
    if _REFERENCE.fullmatch(value) or _VARIABLE_NAME.fullmatch(value):
        return True
    if _PLAIN_URL.fullmatch(value):
        return True                     # credentials inside a URL have a rule of their own
    return bool(_PATH.fullmatch(value)) and not any(
        _random_looking(part) for part in re.split(r"[/\\]", value))


def _judge(name: str, strength: int, value: str, mode: str) -> bool:
    """Whether ``value``, assigned to a key of this strength, is withheld."""
    value = value.strip()
    if not strength or _is_plain(value):
        return False
    if _random_looking(value):
        return True
    if strength < 2:
        return False
    is_password = _is_password_key(name)
    if not is_password and (_QUANTITY.fullmatch(value) or _VERSION_RANGE.fullmatch(value) or (
            name.lower().endswith("tokens") and re.fullmatch(r"[\d_,.]+", value))):
        return False
    words = value.split()
    if len(words) > 1:                  # a passphrase, unless it reads as a sentence
        return is_password and mode != "prose" and len(words) <= 6 and value[-1] not in ".!?:"
    if mode == "code" and not is_password and (not re.search(r"\w", value) or (
            _NAME_LIKE.fullmatch(value.replace("_", "-")) and _words(name)[-1:] == ["key"])):
        return False                    # token = "@", storageKey = "recent_searches"
    if mode in ("code", "prose", "mixed"):
        if re.fullmatch(r"[A-Za-z_ -]+", value) and key_strength(value) == 2:
            return False                # the name of a field: PASSWORD_KEY = "password"
        if mode != "code" and not is_password and (
                _NAME_LIKE.fullmatch(value) or re.fullmatch(r"[A-Za-z]+", value)):
            return False                # "Token: opaque", "secret: payroll-tls"
    return True


def looks_secret(name: str, value: str) -> bool:
    """Whether a configuration value must not be shown: by its key, or by what it holds."""
    return (MARKER in value or _judge(name, key_strength(name), value, "config")
            or any(True for _ in _anywhere(value)))


# --------------------------------------------------------------------------- secrets that need no key

_PEM = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*(?:PRIVATE KEY(?: BLOCK)?|CERTIFICATE)-----")
_PEM_END = re.compile(r"-----END [A-Z0-9 ]+-----")
_PEM_LINE = re.compile(r"[ \t]*(?:\r?\n[ \t]*[A-Za-z0-9+/=]{16,}[ \t]*)+|(?:\\r)?(?:\\n)?[A-Za-z0-9+/=\\]{16,}")
MAX_PEM = 40_000
#: How far around a key its line is examined, so that a huge line stays cheap to read.
NEAR = 300
_URL_USER = re.compile(r"://([^/\s@:\"'`<>]*:([^/\s\"'`<>]+))@")
#: ``user:password@tcp(host)`` as Go's MySQL driver writes it.
_DSN_USER = re.compile(r"(?<![\w/])[\w.-]{1,64}:([^\s@:/\"'`<>]+)@(?:tcp|unix)\(")
_CURL_USER = re.compile(r"(?<!\S)(?:-u|--user|--proxy-user)[ \t=]+[\"']?[^\s:\"'$]+:([^\s\"'`<>]+)")
_AUTHORIZATION = re.compile(
    r"authorization\\?[\"'`*]{0,3}[ \t]*[:=,][ \t]*\\?[\"'`]?(?:bearer|basic|token|digest|api-?key|negotiate|"
    r"aws4-hmac-sha256)[ \t]+([^\s\"'`<>\\]+)([^\"'`\n<>\\]*)", re.IGNORECASE)
_SCHEME = re.compile(r"\b(?:bearer|basic)[ \t]+([A-Za-z0-9+/=_.~-]{8,})", re.IGNORECASE)
_SQL_PASSWORD = re.compile(r"\b(?:IDENTIFIED[ \t]+BY|PASSWORD)[ \t]+'([^'\n]+)'", re.IGNORECASE)


def _anywhere(text: str) -> Iterator[tuple[int, int]]:
    """Ranges of secrets that are recognised by their own shape."""
    done = 0
    for match in _PEM.finditer(text):
        if match.start() < done:
            continue
        done = min(match.end() + MAX_PEM, len(text))
        end = _PEM_END.search(text, match.end(), match.end() + MAX_PEM)
        if end is None:
            end = _PEM_LINE.match(text, match.end(), match.end() + MAX_PEM)
            stop = end.end() if end else match.end()
        else:
            stop = done = end.start()
        if re.search(r"[A-Za-z0-9+/=]{12,}", text[match.end():stop]):
            start = match.end()
            # Leave escaped line breaks beside the labels as they are.
            while text.startswith(("\\n", "\\r"), start) and start + 2 <= stop:
                start += 2
            while text.endswith(("\\n", "\\r"), start, stop) and stop - 2 >= start:
                stop -= 2
            yield start, stop
    if "@" in text:
        for match in _URL_USER.finditer(text):
            if not _is_plain(match[2]):
                yield match.span(1)
        for pattern in (_DSN_USER, _CURL_USER):
            for match in pattern.finditer(text):
                if not _is_plain(match[1]):
                    yield match.span(1)
    else:
        for match in _CURL_USER.finditer(text):
            if not _is_plain(match[1]) and not match[1].isdigit():
                yield match.span(1)
    lower = text.lower()
    for match in _AUTHORIZATION.finditer(text) if "authorization" in lower else ():
        value, more = match[1], match[2]
        is_word = re.fullmatch(r"[A-Za-z-]+[.,;:]?", value)
        if _is_plain(value.rstrip(".,;")) or (is_word and (more.strip() or key_strength(value) == 2)):
            continue
        yield match.start(1), match.end(2) if "=" in value + more else match.end(1)
    for match in _SCHEME.finditer(text) if "bearer" in lower or "basic" in lower else ():
        if _random_looking(match[1]) or _password_like(match[1]):
            yield match.span(1)
    for match in _SQL_PASSWORD.finditer(text) if "password" in lower or "identified" in lower else ():
        if not _is_plain(match[1]):
            yield match.span(1)
    for match in _KNOWN.finditer(text):
        yield match.span()


# --------------------------------------------------------------------------- what each line is written in

#: Modes: yaml, props (key=value files), json (also TOML: values need quotes), xml, shell,
#: code, prose, and mixed (a fenced block that does not say what it holds).
_BY_SUFFIX = {
    ".yaml": "yaml", ".yml": "yaml", ".json": "json", ".toml": "json", ".properties": "props",
    ".env": "props", ".ini": "props", ".conf": "props", ".xml": "xml", ".sh": "shell", ".bash": "shell", ".zsh": "shell",
    ".bat": "shell", ".cmd": "shell", ".ps1": "shell", ".psm1": "shell", ".dockerfile": "shell",
}
_BY_FENCE = {
    **{suffix[1:]: mode for suffix, mode in _BY_SUFFIX.items()},
    "shell": "shell", "console": "shell", "shell-session": "shell", "powershell": "shell", "json5": "json",
    "jsonc": "json", "dotenv": "props", "docker": "shell", "": "mixed", "text": "mixed", "txt": "mixed",
    "http": "mixed", "plaintext": "mixed",
}
_CONFIG_MODES = ("yaml", "props", "json", "xml")
_FENCE = re.compile(r"[ \t>]*(?:[-*+][ \t]+)?(`{3,}|~{3,})[ \t]*([\w+-]*)")


def _file_mode(kind: str, path: str) -> str:
    name = path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if kind == "doc":
        return "prose"
    if name.startswith("dockerfile"):
        return "shell"
    suffix = "." + name.rpartition(".")[2] if "." in name else ""
    return _BY_SUFFIX.get(suffix, "code" if kind == "code" else "props")


def _line_modes(lines: list[str], kind: str, path: str) -> list[str]:
    """The mode of every line. Only Markdown changes it: front matter and fenced blocks."""
    mode = _file_mode(kind, path)
    if kind != "doc" or path.lower().endswith((".txt", ".rst")):
        return [mode] * len(lines)
    modes = []
    index = 0
    if len(lines) > 1 and lines[0].rstrip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].rstrip() in ("---", "...")), 0)
        modes = ["yaml"] * end
        index = end
    fence, inside = "", mode
    for line in lines[index:]:
        match = _FENCE.match(line)
        if fence:
            closes = match and not match[2] and match[1][0] == fence[0] and len(match[1]) >= len(fence)
            modes.append(mode if closes else inside)
            fence = "" if closes else fence
        elif match:
            fence, inside = match[1], _BY_FENCE.get(match[2].lower(), "code")
            modes.append(mode)
        else:
            modes.append(mode)
    return modes


# --------------------------------------------------------------------------- keys and their values

#: A line without one of these holds no key that matters.
_HINT = re.compile(r"pass|pwd|secret|token|cred|key|auth|pin|salt|session|cookie|sig|cert|nonce")
_KEY = re.compile(r"[A-Za-z_][\w.\-]{0,119}")
_CLOSE = r"\\?[\"'`*\])]{0,4}"
_TYPED = re.compile(_CLOSE + r"[ \t]*:[ \t]*[\w.\[\]<>|?, ]{1,40}?=[ \t]*(?=[\"'`])")
_ASSIGN = re.compile(_CLOSE + r"[ \t]{0,40}(?::=|=>|\?=|\+=|={1,3}(?![=~>])|:(?!:|//))(?:\*\*)?[ \t]*")
_ASSIGN_NEXT_LINE = re.compile(_CLOSE + r"\s{0,40}:\s*(?=[\"\[])")
_FALLBACK = re.compile(r"[\"'`\])]{0,3}[ \t]*(?:\|\||\?\?|\?:|\bor\b)[ \t]*(?=[\"'`])")
_SECOND_ARGUMENT = re.compile(r"[\"'`][ \t]*,[ \t]*(?=[\"'`])")
_CALL = re.compile(r"\([ \t]*(?=[\"'`])")
_BEFORE_QUOTE = re.compile(r"[ \t]+(?=[\"'])")
_IS = re.compile(r"[\"'`*)]{0,3}[ \t]+(?:is|are|was|=|to)[ \t]+(?:now[ \t]+)?(?=\S)")
_BESIDE = re.compile(r"[ \t]+(?=`|[A-Za-z0-9]*[A-Z][A-Za-z0-9]*(?:[^\w`-]|$))")
_DEFAULT = re.compile(r"(?::[-=]?(?![?+])|-)([^{}\n]+)\}")
_TAGS = re.compile(r"(?:[!&][^\s\"']*[ \t]+)*")
_STRING_PREFIX = re.compile(r"(?:[rbfuRBFU]{1,2}|@|\$)(?=[\"'])")
_LINE_START = re.compile(r"[\s\-#;!/>*]*(?:(?:export|set|ENV|ARG|setx)[ \t]+|\$env:)?[\"'`]?", re.IGNORECASE)
_BLOCK = re.compile(r"[|>][+\-\d]*[ \t]*(?:#.*)?")
_CONNECTION_WORD = re.compile(r"\b(?:host|server|data source|user|uid|dbname|database|port)[ ]?=", re.IGNORECASE)
_NAME_FIELD = re.compile(
    r"(?:\b(?:name|key|variable|parameter)\\?[\"']?[ \t]*(?:[:=][ \t]*)?)\\?[\"']?([A-Za-z_][\w.\-]{0,99})", re.IGNORECASE)
_VALUE_FIELD = re.compile(r"(?<![\w-])\\?[\"']?(?:value|default)\\?[\"']?[ \t]*[:=][ \t]*", re.IGNORECASE)
_VALUE_HEADING = re.compile(r"values?|defaults?|settings?|examples?|current|production|staging|test", re.IGNORECASE)
_SECRET_KIND = re.compile(r"([ \t]*)(?:-[ \t]+)?kind:[ \t]*[\"']?Secret[\"']?[ \t]*(?:#.*)?\r?$")
_JSON_SECRET = re.compile(r"\"kind\"\s*:\s*\"Secret\"")
_JSON_DATA = re.compile(r"\"(?:data|stringData)\"\s*:\s*\{([^{}]*)\}")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" \t"))


class _Finder:
    """Collects the ranges of one text that must be withheld."""

    def __init__(self, text: str, kind: str, path: str) -> None:
        self.text = text
        self.lines = text.split("\n")
        self.modes = _line_modes(self.lines, kind, path)
        self.is_properties = path.lower().endswith(".properties")
        self.starts = [0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.spans: list[tuple[int, int]] = []
        self.needs_quotes: set[int] = set()     # starts of bare JSON and TOML values

    def run(self) -> list[tuple[int, int]]:
        """Every range, sorted and merged."""
        self.spans += _anywhere(self.text)
        for number, line in enumerate(self.lines):
            if _HINT.search(line.lower()):
                self._read_line(number, line)
        self._read_kubernetes_secrets()
        self._read_tables()
        merged: list[tuple[int, int]] = []
        for start, end in sorted(self.spans):
            if merged and start < merged[-1][1]:
                merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
            elif end > start:
                merged.append((start, end))
        return merged

    # -- one line

    def _read_line(self, number: int, line: str) -> None:
        for match in _KEY.finditer(line):
            name = match.group().rstrip(".-")
            start, end = match.start(), match.start() + len(name)
            words_before = re.search(r"([A-Za-z]+)[ ]$", line[max(0, start - 30):start])
            if words_before and name.lower() in ("key", "keys"):
                name = f"{words_before[1]}_{name}"
            strength = key_strength(name)
            if strength:
                self._read_value(number, line, name, strength, start, end)
        for match in _NAME_FIELD.finditer(line):
            if key_strength(match[1]) == 2:
                self._read_value_field(number, match)

    def _value_start(self, number: int, line: str, name: str, strength: int, start: int,
                     end: int) -> tuple[int, str] | None:
        """Where the value of a key begins on the line, and how it is tied to the key."""
        mode = self.modes[number]
        for how, pattern in (("assign", _TYPED), ("assign", _ASSIGN), ("literal", _FALLBACK)):
            match = pattern.match(line, end)
            if match and not (mode == "prose" and pattern is _FALLBACK):
                return match.end(), "comparison" if "==" in match.group() else how
        before = line[max(0, start - NEAR):start]
        if before.endswith("--"):
            match = re.compile(r"[ \t]+(?!-)").match(line, end)
            return (match.end(), "flag") if match and mode != "code" else None
        if strength < 2:
            return None
        if re.search(r"(?:env|get|prop|config|setting|var|default|option|param)\w*\([ \t]*[\"'`]$", before, re.IGNORECASE):
            match = _SECOND_ARGUMENT.match(line, end)
            return (match.end(), "literal") if match else None
        is_method = _is_password_key(name) and (before.endswith(".") or "." in name)
        if is_method or re.match(r"(?:set|with)[A-Z_]", name.rpartition(".")[2]):
            match = _CALL.match(line, end)
            if match:
                return match.end(), "literal"
        if _is_password_key(name) or "#define" in before:
            match = _BEFORE_QUOTE.match(line, end)
            if match:
                return match.end(), "literal"
        if mode == "shell" and re.fullmatch(r"\s*ENV[ \t]+", before, re.IGNORECASE):
            match = re.compile(r"[ \t]+").match(line, end)
            return (match.end(), "assign") if match else None
        if mode == "prose":
            match = _IS.match(line, end)
            if match:
                return match.end(), "sentence"
            match = _BESIDE.match(line, end)        # "with password `x9kQ2z`"
            return (match.end(), "beside") if match else None
        return None

    def _read_value(self, number: int, line: str, name: str, strength: int, start: int, end: int) -> None:
        base, mode = self.starts[number], self.modes[number]
        if line[max(0, start - 2):start] == "${":
            match = _DEFAULT.match(line, end)
            if match:
                self._take(name, strength, base + match.start(1), base + match.end(1), mode)
            return
        if line[max(0, start - 1):start] == "<":
            match = re.compile(r"[^<>\n]*>([^<\n]+)<").match(line, end)
            if match:
                self._take(name, strength, base + match.start(1), base + match.end(1), mode)
                return
        if mode == "json":
            below = _ASSIGN_NEXT_LINE.match(self.text, base + end)
            if below and "\n" in below.group():
                self._quoted(name, strength, below.end(), mode)
                return
        found = self._value_start(number, line, name, strength, start, end)
        if found is None:
            return
        at, how = found
        if mode == "yaml":
            at = _TAGS.match(line, at).end()
        prefix = _STRING_PREFIX.match(line, at)
        at = prefix.end() if prefix else at
        if line[at:at + 1] in ("'", '"', "`") or line.startswith('\\"', at):
            if self._quoted(name, strength, base + at, mode, how):
                return
            if mode not in ("code", "prose"):       # a quote that does not close on this line
                self._take(name, strength, base + at + 1, base + len(line.rstrip()), "config")
            return
        if how in ("literal", "comparison"):
            return
        if line[at:at + 1] == "{" and line[at + 1:at + 2] in ("", "{", '"', "'", " ", "}", "\r"):
            return                                  # a mapping; its own keys are read by themselves
        if mode in ("yaml", "shell") and re.search(r"[ \t]=[ \t]*$|=[ \t]+$", line[end:at]):
            return                                  # a statement of a script, not a setting
        if line[at:at + 1] == "[" and mode in ("yaml", "json", "code", "mixed"):
            self._list(name, strength, base + at, mode)
            return
        self._bare(number, line, name, strength, start, at, how)

    def _take(self, name: str, strength: int, start: int, end: int, mode: str) -> bool:
        """Withhold a range if its text is judged a secret."""
        value = self.text[start:end]
        inner = _WITH_DEFAULT.fullmatch(value.strip())
        if inner:                               # ${NAME:-value}: the default is the value
            start += len(value) - len(value.lstrip()) + inner.start(1)
            value = inner[1]
            end = start + len(value)
        if not _judge(name, strength, value, mode):
            return False
        self.spans.append((start, end))
        return True

    def _quoted(self, name: str, strength: int, at: int, mode: str, how: str = "assign") -> bool:
        """Read the quoted text at ``at``. False when the quote does not close."""
        text = self.text
        for quote in ('"""', "'''"):
            if text.startswith(quote, at):
                close = text.find(quote, at + 3)
                if close < 0:
                    return False
                if not _is_plain(text[at + 3:close]) and strength == 2:
                    self.spans.append((at + 3, close))
                return True
        if text.startswith('\\"', at):
            match = re.compile(r'\\"((?:[^"\\\n]|\\\\.)*)\\"').match(text, at)
        elif text.startswith("`", at):
            match = re.compile(r"`+([^`\n]*)`").match(text, at)
        elif text[at:at + 1] == "'":
            match = re.compile(r"'((?:[^'\\\n]|\\.|'')*)'").match(text, at)
        else:
            match = re.compile(r'"((?:[^"\\\n]|\\.)*)"').match(text, at)
        if match is None:
            return False
        if how == "beside" and not _password_like(match[1]):
            return True
        if how in ("sentence", "comparison") and not (_password_like(match[1]) or _is_password_key(name)):
            return True
        self._take(name, strength, match.start(1), match.end(1), mode)
        return True

    def _list(self, name: str, strength: int, at: int, mode: str) -> None:
        """The members of a bracketed list, which may run over several lines."""
        close = self.text.find("]", at, at + MAX_PEM)
        if close < 0:
            return
        for match in re.finditer(r"\"((?:[^\"\\\n]|\\.)*)\"|'([^'\n]*)'|([^\s,\[\]\"']+)", self.text[at:close]):
            group = match.lastindex
            if group == 3 and mode == "code":
                continue
            start, end = at + match.start(group), at + match.end(group)
            if not self._names_only(name, self.text[start:end]) and self._take(name, strength, start, end, mode):
                if group == 3 and mode == "json":
                    self.needs_quotes.add(start)

    @staticmethod
    def _names_only(name: str, value: str) -> bool:
        """``secrets: [db_password]`` lists the names of secrets, not their values."""
        return name.lower().endswith(("secrets", "credentials")) and not (
            _password_like(value) or _random_looking(value))

    # -- values without quotes

    def _bare(self, number: int, line: str, name: str, strength: int, key_start: int, at: int,
              how: str) -> None:
        base, mode = self.starts[number], self.modes[number]
        before = line[max(0, key_start - NEAR):key_start]
        is_first = key_start < NEAR and _LINE_START.fullmatch(before) is not None
        # - "DB_PASSWORD=abc": the value ends where the quote around the whole entry does.
        around = before[-1:] if before[-1:] in ("'", '"', "`") and before[-1:] not in line[key_start:at] else ""

        def token(stops: str) -> int:
            return re.compile(rf"(?:\$\{{[^{{}}]*\}}|[^\s{stops}])*").match(line, at).end()

        if mode == "code" and how != "flag":
            tied = "=" in line[at - 1:at] and (before[-1:] in (";", "?", "&", '"', "'") or (
                before[-1:] == " " and _CONNECTION_WORD.search(before)))
            end = token(";&\"'`")
            if tied and (line[end:end + 1] or "\n") in ";&\"'` " and not re.search(r"[,()]", line[at:end]):
                self._take(name, strength, base + at, base + end, mode)
            return
        if how == "flag" and mode == "prose" and not _password_like(line[at:token("`|,;\"'<>")]):
            return
        if how == "flag" or mode == "shell":
            end = token(";|&\"'`)")
        elif mode in ("yaml", "props") and is_first:
            end = line.find(around, at) if around and around in line[at:] else len(line)
            comment = None if self.is_properties else re.compile(r"\s#").search(line, at, end)
            end = comment.start() if comment else end
            end = at + len(line[at:end].rstrip())
            value = line[at:end]
            if mode == "yaml" and strength == 2 and (not value or _BLOCK.fullmatch(value)):
                self._nested(number, name, is_block=bool(value))
                return
            if self._take(name, strength, base + at, base + end, "config"):
                self._continued(number, mode, value)
            return
        elif mode == "json":
            end = token(",}\\]#")
            if self._take(name, strength, base + at, base + end, mode):
                self.needs_quotes.add(base + at)
            return
        elif mode in _CONFIG_MODES:
            end = token(";,&\"'`}\\]<>")
        else:
            end = token("`|,;\"'<>&")
            end = at + len(line[at:end].rstrip(".,:)!?*"))
            value, after = line[at:end], line[end:]
            is_code = re.search(r"\w\(|^\w+(?:\.[A-Za-z_]\w*)+$", value)
            ends_here = re.match(r"[ \t]*(?:$|[`|,;.)\"'&*_(\r])", after)
            likely = how not in ("sentence", "beside") and (ends_here or mode == "mixed")
            if is_code or not (likely or _password_like(value)):
                return
        self._take(name, strength, base + at, base + end, mode)

    def _continued(self, number: int, mode: str, value: str) -> None:
        """Further lines of a withheld value: after a backslash, or a folded YAML scalar."""
        if mode == "props":
            while value.endswith("\\") and number + 1 < len(self.lines):
                number += 1
                value = self.lines[number].strip()
                self._withhold_line(number)
            return
        indent = _indent(self.lines[number])
        for following in range(number + 1, len(self.lines)):
            line = self.lines[following]
            if not line.strip() or _indent(line) <= indent or re.match(r"\s*(?:-\s|#|[\"']?[\w.\-/]+[\"']?:(?:\s|$))", line):
                return
            self._withhold_line(following)

    def _nested(self, number: int, name: str, is_block: bool) -> None:
        """What stands below a YAML key that names a secret: a block, a list or a ``value``."""
        parent = self.lines[number]
        indent = _indent(parent)
        is_item = parent.lstrip().startswith("- ")
        first = last = None
        for following in range(number + 1, len(self.lines)):
            line = self.lines[following]
            if not line.strip():
                continue
            depth = _indent(line)
            entry = re.match(r"\s*-[ \t]+(?=\S)", line)
            if depth < indent or (depth == indent and (is_block or is_item or not entry)):
                break
            if is_block:
                first = following if first is None else first
                last = following
                continue
            field = re.match(r"\s*(?:value|default|plain|literal)[ \t]*:[ \t]*(?=\S)", line)
            place = field or entry
            if place is None or (entry and re.match(r"[\"']?[\w.\-/]+[\"']?:(?:\s|$)", line[place.end():])):
                continue
            at = self.starts[following] + place.end()
            if line[place.end()] in "\"'" and self._quoted(name, 2, at, "yaml"):
                continue
            value = re.split(r"\s#", line[place.end():].rstrip())[0].rstrip()
            if not (entry and self._names_only(name, value)):
                self._take(name, 2, at, at + len(value), "config")
        if first is not None:
            block = self.text[self.starts[first]:self.starts[last + 1] - 1]
            if not _is_plain(block):
                start = self.starts[first]
                self.spans.append((start + _indent(self.lines[first]), start + len(block.rstrip())))

    def _withhold_line(self, number: int) -> None:
        line = self.lines[number]
        if line.strip() and not _is_plain(line):
            start = self.starts[number]
            self.spans.append((start + _indent(line), start + len(line.rstrip())))

    # -- a name in one field and its value in another

    def _read_value_field(self, number: int, field: re.Match[str]) -> None:
        """``name: DB_PASSWORD`` with ``value: ...`` on the same line, or just below or above."""
        name, line = field[1], self.lines[number]
        before = max(line.rfind("{", max(0, field.start() - NEAR), field.start()), field.start() - NEAR, 0)
        after = line.find("}", field.end(), field.end() + NEAR)
        for low, high in ((field.end(), after if after >= 0 else field.end() + NEAR), (before, field.start())):
            match = _VALUE_FIELD.search(line, low, high)
            if match:
                self._field_value(number, name, match.end())
                return
        starts_entry = re.compile(r"\s*(?:-\s|[}\]]|\{)")
        for step, reach in ((1, 8), (-1, 3)):
            current = number
            if step < 0 and starts_entry.match(line):
                return
            for _ in range(reach):
                current += step
                if not 0 <= current < len(self.lines):
                    break
                other = self.lines[current]
                if step > 0 and starts_entry.match(other):
                    break
                match = _VALUE_FIELD.search(other)
                if match and not other[:match.start()].strip(" \t-{,"):
                    self._field_value(current, name, match.end())
                    return
                if step < 0 and starts_entry.match(other):
                    break

    def _field_value(self, number: int, name: str, at: int) -> None:
        base, line, mode = self.starts[number], self.lines[number], self.modes[number]
        if line[at:at + 1] in ("'", '"') or line.startswith('\\"', at):
            self._quoted(name, 2, base + at, mode)
        elif mode == "yaml" and _BLOCK.fullmatch(line[at:].rstrip()):
            self._nested(number, name, is_block=True)
        elif mode in ("yaml", "props", "mixed"):
            value = re.match(r"[^,}]*" if "{" in line[:at] else r".*", line[at:])[0]
            value = re.split(r"\s#", value)[0].rstrip()
            self._take(name, 2, base + at, base + at + len(value), "config")
        elif mode == "json":
            value = re.match(r"[^\s,}\]]*", line[at:])[0]
            if self._take(name, 2, base + at, base + at + len(value), mode):
                self.needs_quotes.add(base + at)

    # -- Kubernetes secrets

    def _read_kubernetes_secrets(self) -> None:
        if "Secret" not in self.text:
            return
        low = 0
        columns: set[int] = set()           # of the secrets in the document that starts at low
        for number, line in enumerate([*self.lines, "---"]):
            if line.startswith(("---", "...")) or _FENCE.match(line):
                for column in sorted(columns):
                    self._read_secret_object(low, number, column)
                low, columns = number + 1, set()
            elif self.modes[number] in ("yaml", "mixed") and _SECRET_KIND.match(line):
                columns.add(line.index("kind"))
        if _JSON_SECRET.search(self.text):
            for data in _JSON_DATA.finditer(self.text):
                for value in re.finditer(r":\s*\"((?:[^\"\\]|\\.)*)\"", data[1]):
                    if value[1] and not _is_plain(value[1]):
                        self.spans.append((data.start(1) + value.start(1), data.start(1) + value.end(1)))

    def _read_secret_object(self, low: int, high: int, column: int) -> None:
        """Every value under ``data`` and ``stringData``, of the document in lines [low, high).

        ``column`` is where the keys of the object start.
        """
        parent = None
        for current in range(low, high):
            line = self.lines[current]
            if not line.strip():
                continue
            opened = re.match(r"([ \t]*(?:-[ \t]+)?)(?:data|stringData):[ \t]*(\{.*)?", line)
            if opened and len(opened[1]) == column:
                parent = current
                if opened[2]:
                    for value in re.finditer(r":[ \t]*[\"']?([^\s,\"'}]+)", opened[2]):
                        start = self.starts[current] + opened.start(2) + value.start(1)
                        self.spans.append((start, start + len(value[1])))
            elif parent is not None and _indent(line) <= column:
                parent = None
            elif parent is not None:
                entry = re.match(r"\s*[\"']?[\w.\-/]+[\"']?:[ \t]*(?:[|>][+\-\d]*[ \t]*$)?[\"']?", line)
                start = entry.end() if entry else _indent(line)
                value = line[start:].rstrip().rstrip("\"'")
                if value and not _is_plain(value):
                    self.spans.append((self.starts[current] + start, self.starts[current] + start + len(value)))

    # -- tables in documents

    def _read_tables(self) -> None:
        """Rows such as ``| DB_PASSWORD | value |`` and columns headed "Password"."""
        header: list[tuple[int, int]] | None = None
        for number, line in enumerate(self.lines):
            if self.modes[number] != "prose" or "|" not in line:
                header = None
                continue
            cells = self._cells(number, line)
            if header is None:
                header = cells
                continue
            titles = [self.text[a:b] for a, b in header]
            for index, (start, end) in enumerate(cells):
                title = titles[index] if index < len(titles) else ""
                self._read_cell(title.replace(" ", "_"), start, end, title)
                name = self.text[start:end].replace(" ", "_")
                if re.fullmatch(r"[\w.\-]{1,100}", name) and key_strength(name) == 2:
                    for other, (low, high) in enumerate(cells[index + 1:], index + 1):
                        self._read_cell(name, low, high, titles[other] if other < len(titles) else "")

    def _read_cell(self, name: str, start: int, end: int, title: str) -> None:
        value = self.text[start:end]
        if key_strength(name) != 2 or re.search(r"\s", value):
            return
        expected = _VALUE_HEADING.fullmatch(title) or (_is_password_key(name) and title.replace(" ", "_") == name)
        if expected or _password_like(value):
            self._take(name, 2, start, end, "prose")

    def _cells(self, number: int, line: str) -> list[tuple[int, int]]:
        """Ranges of the cells' text, without blanks, code marks and emphasis."""
        cells, base = [], self.starts[number]
        body = line.strip().strip("|")
        at = line.find(body) if body else 0
        for part in body.split("|"):
            inner = part.strip(" \t`*")
            start = base + at + (part.find(inner) if inner else 0)
            cells.append((start, start + len(inner)))
            at += len(part) + 1
        return cells


# --------------------------------------------------------------------------- the whole text

def _redact_unknown(text: str, path: str) -> Redacted:
    """A text whose notation is not known (kind 'other'): it is searched as every notation in turn."""
    count = 0
    own = [("source", "x.xml")] if text.lstrip()[:1] == "<" else []
    for kind, name in (*own, ("source", "x.env"), ("source", "x.yaml"), ("source", "x.json"), ("doc", "x.md")):
        found = redact(text, kind, name)
        # One mark for all: the text is not parsed as XML, and the next passes know this one.
        text, count = found.text.replace(_XML_MARKER, MARKER), count + found.count
    return Redacted(text, count)


def redact(text: str, kind: str = "doc", path: str = "") -> Redacted:
    """Replace every secret-looking value in ``text``. ``kind`` and ``path`` as for ``split``."""
    if MARKER in text and not text.replace(MARKER, "").strip():
        return Redacted(text, 0)
    if kind == "other":
        return _redact_unknown(text, path)
    finder = _Finder(text, kind, path)
    spans = finder.run()
    if not spans:
        return Redacted(text, 0)
    marker = _XML_MARKER if path.lower().endswith(".xml") else MARKER
    parts: list[str] = []
    position = count = 0
    for start, end in spans:
        shown = f'"{marker}"' if start in finder.needs_quotes else marker
        old = text[start:end]
        new = "\n".join(_mark_line(part, shown) for part in old.split("\n"))
        parts += (text[position:start], new)
        position = end
        count += new != old
    parts.append(text[position:])
    return Redacted("".join(parts), count)


def _mark_line(part: str, marker: str) -> str:
    """The marker in place of the content of one line; surrounding blanks stay."""
    content = part.strip()
    return part.replace(content, marker, 1) if content else part
