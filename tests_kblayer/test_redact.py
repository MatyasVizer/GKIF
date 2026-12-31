"""Tests for kblayer.redact: what is withheld, what is left, and that lines do not move."""

from __future__ import annotations

import time
import unittest

from kblayer import redact

SECRET = "hunTer2Zx"
PEM = ("-----BEGIN RSA PRIVATE KEY-----\n  MIIEowIBAAKCAQEA7bq1\n  Zx81kfjQPslw0aLL\n"
       "  -----END RSA PRIVATE KEY-----")
#: Secrets with a shape of their own, used where SECRET cannot stand.
OTHERS = ("73519462", "MIIEow", "Zx81kf", "ghp_abc", "a8f3Kd92")

#: (file, kind) -> texts that each hold a secret. ``@`` stands for SECRET.
WITHHELD = {
    ("app.env", "source"): (
        "DB_PASSWORD=@", "export API_TOKEN='@'", "DB_PASS=@;x&y", "# OLD_SECRET=@", "SMTP_PASS=a @ # x",
        "URL=postgres://app:@@db:5432/x", "URL=redis://:@@db:5432/x", "MASTER_PASSWORD=ab\\\n@"),
    ("app.properties", "source"): (
        "spring.datasource.password=@", "api.key = @", "db.password: ab#@", "db.password=ab\\\n  @",
        "db.password=${DB_PW:@}", "url=jdbc:sqlserver://h:1;user=a;password=@;x=1"),
    ("app.yaml", "source"): (
        "db:\n  password: @ # note", 'password: "@"', "clientSecret: |\n  @\n  @\nport: 1",
        "env:\n  - name: DB_PASSWORD\n    value: @\n  - name: PORT\n    value: '80'",
        "env:\n  - value: @\n    name: DB_PASSWORD\n",
        'environment:\n  - DB_PASSWORD=@\n  - "API_KEY=@"\n', "tokens:\n  - @\n",
        "x: {password: @, port: 80}", "password: ${DB:-@}", "password: !!str @",
        "password:\n  value: @", "password: ab\n  @\nport: 1", f"tls.key: |\n  {PEM}\n",
        "apiVersion: v1\nkind: Secret\nmetadata:\n  name: x\nstringData:\n  username: @\n  c.ini: |\n    @\n",
        "session_key: a8f3Kd92LmQ0zX7pR4tV"),
    ("app.json", "source"): (
        '{"password": "@", "port": 80}', '{"password":\n "@"}', '{"tokens": ["@",\n"@"]}',
        '{"name": "API_KEY", "value": "@"}', '{"kind": "Secret", "data": {"u": "@"}}',
        '{"password": 73519462, "a": 1}', '{"key": "' + PEM.replace("\n", "\\n") + '"}'),
    ("app.toml", "source"): ('[db]\npassword = "@"\n', "api_key = '''@'''", "password = 73519462"),
    ("Dockerfile", "source"): ("ENV A=1 DB_PASSWORD=@ B=2", "ENV DB_PASSWORD @", "ARG NPM_TOKEN=@"),
    ("pom.xml", "source"): ("<a><password>@</password></a>",),
    ("app.py", "code"): (
        'PASSWORD = "@"', 'token: str = "@"', 'os.getenv("DB_PASSWORD", "@")', 'f(host="x", password="@")',
        'd = {"api_key": "@"}', 'c = "host=db password=@ port=5"', 'c = "Server=x;Password=@;"',
        'h = {"Authorization": "Bearer @"}', f'K = """{PEM}"""'),
    ("app.js", "code"): (
        "const t = process.env.API_TOKEN || '@'", "client.setPassword('@')", "if (password === '@') x()",
        "const apiKey = `@`;"),
    ("app.go", "code"): ('dsn := "app:@@tcp(db:3306)/x"',),
    ("app.tf", "code"): ('variable "db_password" {\n  default = "@"\n}',
                         'env = [{ name = "DB_PASSWORD", value = "@" }]'),
    ("app.sh", "code"): (
        "export DB_PASSWORD=@", "mysql --password @ -h x", "curl -u bob:@ https://x",
        "curl -H 'Authorization: Basic @' x", "curl -H 'X-Api-Key: @' x"),
    ("app.sql", "code"): ("CREATE USER a IDENTIFIED BY '@'",),
    ("page.md", "doc"): (
        "Set `DB_PASSWORD=@` first.", "The password is `@`.", "The admin password is @.",
        "- **Password:** @\n", "API key: @", "| Key | Value |\n|---|---|\n| `DB_PASSWORD` | `@` |",
        "| User | Password |\n|---|---|\n| bob | @ |", "```yaml\ndb:\n  password: @\n```",
        "```\nTOKEN=@\n```", "```sh\nexport X_TOKEN=@\n```", "```python\npassword = '@'\n```",
        '```json\n{"secret": "@"}\n```', PEM, "See https://bob:@@host/x", "Send `Authorization: Bearer @`",
        "---\napi_token: @\n---\n", "get https://h/x?token=@&a=1", "use ghp_abcdefghij0123456789ABCD now",
        "```yaml\nkind: Secret\ndata:\n  u: @\n```"),
    ("notes.txt", "doc"): ("password: @",),
}

KEPT_SETTINGS = (
    "TOKEN_TTL=900", "password_min_length: 12", "PORT=8080", "REQUEST_TIMEOUT_MS=3000", "max_tokens: 4096",
    "secretName: app-tls", "tokenUrl: https://id.x/token", "DB_PASSWORD: ${DB_PASSWORD}",
    "password_file: /run/secrets/db", "existingSecret: ledger-db", "cache_key: orders",
    "partition_key: customerId", "secretKeyRef:\n  name: x\n  key: password", "id-token: write",
    "token: ${{ secrets.GITHUB_TOKEN }}", "private: true", "HOST=ledger.internal",
    "secrets:\n  - db_password", "tls.key: /etc/x/tls.key", "image: a/b:1.2.3",
    "digest: sha256:9f86d081884c7d659a2feaa0c55ad015", "TOKEN_EXPIRY=900s", "tokens_per_minute: 300",
    "JWT_ISSUER=https://id.x", "password: ''", "public_key: a8f3Kd92LmQ0zX7pR4tV")
KEPT_PROSE = (
    "Tokens expire after 15 minutes.", "Token: opaque string issued by login",
    "The token is valid for 3600 seconds", "Password: at least 12 characters",
    "The password is rotated every 90 days.", "| Key | Value |\n|--|--|\n| DB_PASSWORD | Vault |",
    "The secret is `billing-tls`.", "Tokens `[RQ:123]` link a commit.", "Authorization: Bearer <token>", "Use bearer authentication for this",
    "| `API_KEY` | string | required |", "https://host:8080/a@b", "Runs with `-u 1000:1000`.")
KEPT_CODE = (
    "password = get_password()", "def f(password: str, token=None):", "const token = req.headers.auth;",
    "PASSWORD_FIELD = 'password'", "raise ValueError('token expired')", "password=password, user=user",
    "key = 'orders:' + id", 'secret := os.Getenv("SECRET")', "type T = { password: string; token?: string }",
    'if token == "lambda":', "auth = '%s:%s' % (user, password)", 'storageKey = "recent_searches"')


class RedactTest(unittest.TestCase):
    def test_secrets_are_withheld_and_lines_stay(self):
        for (path, kind), texts in WITHHELD.items():
            for template in texts:
                text = template.replace("@@", f"{SECRET}\0").replace("@", SECRET).replace("\0", "@")
                with self.subTest(path=path, text=text):
                    result = redact.redact(text, kind, path)
                    for secret in (SECRET, *OTHERS):
                        self.assertNotIn(secret, result.text)
                    self.assertGreater(result.count, 0)
                    self.assertEqual(result.text.count("\n"), text.count("\n"))
                    self.assertEqual(redact.redact(result.text, kind, path), redact.Redacted(result.text, 0))

    def test_ordinary_text_is_left_alone(self):
        cases = [(t, "source", p) for t in KEPT_SETTINGS for p in ("a.yaml", "a.properties")]
        cases += [(t, "doc", "a.md") for t in KEPT_PROSE] + [(t, "code", "a.ts") for t in KEPT_CODE]
        for text, kind, path in cases:
            with self.subTest(path=path, text=text):
                self.assertEqual(redact.redact(text, kind, path), redact.Redacted(text, 0))

    def test_neighbours_and_line_endings_survive(self):
        text = "port: 80\r\npassword: x9!kQ\r\nhost: db\r\n"
        self.assertEqual(redact.redact(text, "source", "a.yaml").text,
                         "port: 80\r\npassword: <redacted>\r\nhost: db\r\n")
        self.assertEqual(redact.redact('{"password": 73519462, "a": 1}', "source", "a.json").text,
                         '{"password": "<redacted>", "a": 1}')

    def test_the_predicate_for_one_setting(self):
        for name, value in (("DB_PASSWORD", "abc"), ("api.key", "abc"), ("URL", "amqp://a:b1c@mq:5672/"),
                            ("X", redact.MARKER), ("jwt.secret.value", "abc")):
            self.assertTrue(redact.looks_secret(name, value), name)
        for name, value in (("TOKEN_TTL", "900"), ("PORT", "80"), ("password.min-length", "12"),
                            ("URL", "amqp://mq:5672/"), ("cache.key", "orders")):
            self.assertFalse(redact.looks_secret(name, value), name)

    def test_hostile_text_takes_no_quadratic_time(self):
        for text in ("-----BEGIN PRIVATE KEY-----\n" * 20_000, "kind: Secret\n" * 20_000,
                     '{"token":"a1","name":"key"},' * 5_000, "://" * 60_000 + "@", "a.b-" * 60_000 + "@"):
            for path in ("a.yaml", "a.json"):
                start = time.perf_counter()
                redact.redact(text, "source", path)
                self.assertLess(time.perf_counter() - start, 20, text[:20])


if __name__ == "__main__":
    unittest.main()
