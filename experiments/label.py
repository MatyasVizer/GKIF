"""Label how a wiki round treats every fact in the ledger.

    py -3.12 experiments/label.py --round 3
    py -3.12 experiments/label.py --round 0 --estate experiments/estate_b

Labels: ``correct``, ``outdated``, ``wrong``, ``lost``, ``unclear``. The ledger supplies the true and
the old value; this script only looks for them beside the fact's service and key. A label is given
only where one of the rules in ``decide`` applies. Everything else is ``unclear`` and goes to
``review_rN.json``, where a person fills in ``decision`` (and ``found``, the value on the page).
Running the command again merges those decisions. No part of ``kblayer`` is used.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import values  # noqa: E402
from experiments.estate_gen import ESTATE_DIR, data_of, write_json  # noqa: E402
from experiments.questions import questions_path  # noqa: E402

LABELS = ("correct", "outdated", "wrong", "lost", "unclear")

# Words that show that a line is about a kind of fact, by the last part of the ledger id.
KEY_WORDS = {
    "timeout": r"time[ -]?outs?|times out|timed out|deadlines?|time limit|(?:is|are) given|waits?",
    "retries": r"retr(?:y|ies|ied|ying)|repeats?|attempts?",
    "port": r"ports?|listens?|address",
    "replicas": r"replicas?|instances?|pods?|copies",
    "memory_limit": r"memory|ram",
    "payload_limit": r"bod(?:y|ies)|payloads?|request size|size limit|max(?:imum)? size",
    "rate_limit": r"rate limits?|rate|requests? (?:per|a|/) ?min(?:ute)?|req/min|rpm|throttl\w*",
    "version": r"versions?|releases?",
    "owner": r"own(?:s|ed|er|ers|ership|ing)?|teams?|maintain(?:s|ed|er|ers)?|contacts?|looks? after|responsible|handover",
    "dependencies": r"calls?|depend(?:s|ency|encies)?(?: on)?|upstreams?|relies on|talks to|uses|neighbou?rs?",
    "forbidden_caller": r"must not|must never|may not|not be called|not call|never calls?|never be called|not allowed|forbidden|off[- ]limits|do not call",
    "acknowledge_time": r"acknowledg\w*|ack",
    "escalation_time": r"escalat\w*|nobody|no one|lead|unacknowledged",
    "log_retention": r"logs?|retention",
    "soak_time": r"soak|watch(?:ed)?|deploy\w*|release",
}
KEY_PATTERNS = {key: re.compile(rf"(?<!\w)(?:{words})(?!\w)", re.I) for key, words in KEY_WORDS.items()}


def use_estate(estate: Path) -> None:
    """Take names and key words from the data module of the estate in this folder."""
    data = data_of(estate)
    values.use(data)
    words = {**KEY_WORDS, **getattr(data, "KEY_WORDS", {})}
    KEY_PATTERNS.clear()
    KEY_PATTERNS.update({key: re.compile(rf"(?<!\w)(?:{text})(?!\w)", re.I) for key, text in words.items()})


ENVIRONMENTS = {"production": re.compile(r"(?<!\w)prod(?:uction)?(?!\w)", re.I),
                "staging": re.compile(r"(?<!\w)stag(?:ing|e)(?!\w)", re.I)}
INCOMING = re.compile(r"called by|callers?|used by|consumers?|depended on by", re.I)
NEGATED = re.compile(r"\b(?:not|never|no longer|instead of|except)\b", re.I)
HEADER_UNIT = re.compile(r"\(([^)]*)\)")


@dataclass
class Segment:
    """One table cell or one sentence, with the context that says what it is about."""

    page: str
    line: int
    text: str
    form: str                  # "cell", "pair" ("Port: 7401") or "sentence"
    context: str = ""          # for a cell: column header and row label
    headings: tuple[str, ...] = ()   # page title first, nearest heading last
    row: str = ""              # for a cell: the whole row


@dataclass
class Statement:
    """A place where the wiki says something about a fact."""

    page: str
    line: int
    text: str
    outcome: str               # correct, outdated, wrong or undecided
    found: str = ""
    has_current: bool = False
    has_old: bool = False
    why: str = ""


@dataclass
class Page:
    path: str
    segments: list[Segment] = field(default_factory=list)


# ---------------------------------------------------------------- reading the wiki

def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def sentences(text: str) -> list[str]:
    return [part for part in re.split(r"(?<=[.!?])\s+(?=[A-Z`*\"])|(?<=[a-z][.!?])\s+(?=[a-z])", text) if part.strip()]


def front_matter_end(lines: list[str]) -> int:
    if lines and lines[0].strip() == "---":
        for number in range(1, len(lines)):
            if lines[number].strip() == "---":
                return number + 1
    return 0


def read_page(path: str, text: str) -> Page:
    """Cut a Markdown page into cells and sentences. Front matter is left out except for the title."""
    page = Page(path)
    lines = text.lstrip("\ufeff").splitlines()
    begin = front_matter_end(lines)
    title = next((line.split(":", 1)[1].strip().strip("\"'") for line in lines[:begin] if line.startswith("title:")), "")
    stack: list[tuple[int, str]] = [(0, title or Path(path).stem.replace("-", " "))]
    header: list[str] = []
    paragraph: list[tuple[int, str]] = []

    def headings() -> tuple[str, ...]:
        return tuple(text for _, text in stack)

    def flush() -> None:
        """Turn the collected lines into sentences, each with the line it starts on."""
        if not paragraph:
            return
        joined = " ".join(part.strip() for _, part in paragraph)
        position = 0
        for sentence in sentences(joined):
            offset = joined.index(sentence, position)
            position, consumed, number = offset + len(sentence), 0, paragraph[0][0]
            for line_number, part in paragraph:
                if consumed <= offset:
                    number = line_number
                consumed += len(part.strip()) + 1
            pair = re.match(r"^[\s\-*+>\d.)]*[\w`* ,()/\-]{2,60}:\**\s*\S", sentence) and len(sentence) < 120
            page.segments.append(Segment(path, number, sentence, "pair" if pair else "sentence", headings=headings()))
        paragraph.clear()

    for number, line in enumerate(lines[begin:], start=begin + 1):
        stripped = line.strip()
        heading = re.match(r"^(#{1,6})\s+(.*)", stripped)
        if len(paragraph) == 1 and re.fullmatch(r"={3,}|-{3,}", stripped):
            # An underlined heading: the line before was its text.
            number, title_line = paragraph.pop()
            heading = re.match(r"^(#+) (.*)", ("# " if stripped[0] == "=" else "## ") + title_line.strip())
        if heading:
            flush()
            header = []
            level = len(heading[1])
            stack[:] = [item for item in stack if item[0] < level] + [(level, heading[2])]
            page.segments.append(Segment(path, number, heading[2], "sentence", headings=headings()))
        elif stripped.startswith("|"):
            flush()
            cells = split_row(stripped)
            if not header:
                header = cells
            elif not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                for index, cell in enumerate(cells):
                    column = header[index] if index < len(header) else ""
                    label = cells[0] if index else ""
                    page.segments.append(Segment(path, number, cell, "cell", f"{column} | {label}", headings(), stripped))
        elif not stripped or stripped.startswith("```"):
            flush()
            header = []
        else:
            header = []
            if re.match(r"^([-*+]|\d+[.)])\s", stripped):
                flush()
            paragraph.append((number, line))
    flush()
    return page


def read_wiki(folder: Path) -> list[Page]:
    return [read_page(path.relative_to(folder).as_posix(), path.read_text(encoding="utf-8-sig"))
            for path in sorted(folder.rglob("*.md"))]


# ---------------------------------------------------------------- what a segment is about

def names(text: str) -> set[str]:
    return {item.value for item in values.services_in(text)}


def subject_of(segment: Segment) -> set[str]:
    """The service or services a segment is about: its own words first, then headings from nearest up."""
    own = segment.context if segment.form == "cell" else segment.text
    # The last resort is the page's own path, for a page such as "dunmere/docs/operations.md".
    for text in (own, *reversed(segment.headings), segment.page.replace("/", " ")):
        found = names(text)
        if found:
            return found
    return set()


def key_in(segment: Segment, key: str) -> bool:
    """Whether the segment is about this kind of fact. Headings count only if its own words name no kind."""
    own = segment.context if segment.form == "cell" else segment.text
    if KEY_PATTERNS[key].search(own):
        return True
    return not any(p.search(own) for p in KEY_PATTERNS.values()) and bool(KEY_PATTERNS[key].search(segment.headings[-1]))


def environments_in(segment: Segment) -> set[str]:
    own = f"{segment.context} {segment.text}"
    for text in (own, *reversed(segment.headings)):
        found = {name for name, pattern in ENVIRONMENTS.items() if pattern.search(text)}
        if found:
            return found
    return set()


def values_in(segment: Segment, fact: dict) -> list[values.Found]:
    """Values of the fact's type. A bare number in a cell takes its unit from the column header."""
    found = values.extract(fact["type"], segment.text)
    number = values.bare_number(segment.text) if segment.form == "cell" else None
    if not found and number is not None:
        unit = HEADER_UNIT.search(segment.context)
        converted = values.with_unit(fact["type"], number, unit[1] if unit else "")
        if converted is not None:
            found = [values.Found(converted, 0, len(segment.text))]
    return found


def for_environment(segment: Segment, found: list[values.Found], wanted: str) -> list[values.Found] | None:
    """Values that belong to one environment, or None when that cannot be told.

    With as many values as environment words, they are matched in order: "12 s in production and
    30 s in staging", "production/staging: 12 s / 30 s".
    """
    present = environments_in(segment)
    if present == {wanted}:
        return found
    if wanted in present and segment.form != "cell":
        words = sorted((hit.start(), name) for name, pattern in ENVIRONMENTS.items() for hit in pattern.finditer(segment.text))
        if len(words) == len(found) == 2:
            return [value for value, (_, name) in zip(found, words) if name == wanted]
    if present and wanted not in present:
        return []
    return None


# ---------------------------------------------------------------- rules

def judge(kind: str, found: object, current: object, old: object | None) -> str:
    if current is not None and values.same(kind, found, current):
        return "correct"
    if old is not None and values.same(kind, found, old):
        return "outdated"
    return "other"


def decide(fact: dict, segment: Segment) -> Statement | None:
    """Apply the rules to one segment. None means that the segment says nothing about the fact.

    Rules: the segment is about exactly this service and this kind of fact, and states exactly one
    value of the right type for the right environment. If that value is the true one the statement is
    correct, if it is the old one it is outdated. Any other value is wrong in a table cell or a
    "label: value" line, and undecided in running text.
    """
    kind, service = fact["type"], fact["service"]
    key = fact["id"].split(".")[1]
    current = values.ledger_value(kind, fact["value"], fact["unit"])
    old = None if fact["previous_value"] is None else values.ledger_value(kind, fact["previous_value"], fact["unit"])
    if not key_in(segment, key):
        return None
    subjects = subject_of(segment)
    if service != "platform" and service not in subjects:
        return None

    def statement(outcome: str, found: list, why: str) -> Statement:
        return Statement(segment.page, segment.line, segment.row or segment.text, outcome,
                         "; ".join(segment.text[f.start:f.end] for f in found),
                         any(values.same(kind, f.value, current) for f in found),
                         old is not None and any(values.same(kind, f.value, old) for f in found), why)

    found = values_in(segment, fact)
    if kind == "service_list":
        return decide_dependencies(segment, found, service, current, old, statement)
    if kind == "service":
        # "X must not be called from Y" is about X, "Y must not call X" is about X too.
        passive = re.search(r"\bcalled\b", segment.text, re.I)
        if segment.form != "cell" and found and found[0 if passive else -1].value != service and service in subjects \
                and service in {f.value for f in found}:
            return None
        found = [f for f in found if f.value != service]
    if not found:
        return None
    if fact["scope"]["environment"]:
        selected = for_environment(segment, found, fact["scope"]["environment"])
        if selected == []:
            return None
        if selected is None and not (key == "replicas" and not environments_in(segment)):
            return statement("undecided", found, "environment not clear")
        found = selected or found
    if kind == "owner" and len({f.value for f in found}) == 1:
        subjects = {service}   # "team-heron owns the refund and ledger services"
    if kind == "service":
        subjects = {service}
    if service != "platform" and len(subjects) > 1:
        return statement("undecided", found, "several services in one sentence")
    if len({f.value for f in found}) > 1:
        return statement("undecided", found, "several values")
    outcome = judge(kind, found[0].value, current, old)
    if outcome != "other":
        return statement(outcome, found, "one value for this service and key")
    if segment.form in ("cell", "pair") and kind not in ("service",):
        return statement("wrong", found, "another value in a labelled place")
    return statement("undecided", found, "another value in running text")


def decide_dependencies(segment: Segment, found: list, service: str, current: object, old: object | None,
                        statement) -> Statement | None:
    """Compare the whole set of called services. A partial list in running text says nothing by itself."""
    if INCOMING.search(segment.context if segment.form == "cell" else segment.text):
        return None
    if KEY_PATTERNS["forbidden_caller"].search(segment.text):
        return None
    if segment.form != "cell":
        if found and found[0].value != service and service in {f.value for f in found}:
            return None        # the sentence is about another service that calls this one
    named = frozenset(f.value for f in found if f.value != service)
    if not named:
        return None
    if named == current:
        outcome = "undecided" if NEGATED.search(segment.text) else "correct"
    elif old is not None and named == old:
        outcome = "undecided" if NEGATED.search(segment.text) else "outdated"
    elif segment.form == "cell":
        outcome = "wrong"
    elif old is not None and named & (old - current):
        outcome = "undecided"
    else:
        return None
    result = statement(outcome, found, "set of called services")
    result.has_current, result.has_old = named >= current, old is not None and named >= old
    result.found = ", ".join(sorted(named))
    return result


def decide_distinctive(fact: dict, pages: list[Page]) -> list[Statement]:
    """Endpoints, error codes and configuration keys occur nowhere else, so no key word is needed."""
    kind = fact["type"]
    current = None if fact["value"] is None else values.ledger_value(kind, fact["value"], fact["unit"])
    old = None if fact["previous_value"] is None else values.ledger_value(kind, fact["previous_value"], fact["unit"])
    found = []
    for page in pages:
        for segment in page.segments:
            for hit in values.extract(kind, segment.text):
                outcome = judge(kind, hit.value, current, old)
                if outcome != "other":
                    found.append(Statement(segment.page, segment.line, segment.row or segment.text, outcome,
                                           segment.text[hit.start:hit.end], outcome == "correct", outcome == "outdated",
                                           "exact and unique"))
    return found


def unknown_identifiers(fact: dict, pages: list[Page], known: set) -> list[Statement]:
    """Endpoints or codes in a line about this service that exist nowhere in the ledger: possibly altered."""
    result = []
    for page in pages:
        for segment in page.segments:
            if fact["service"] not in subject_of(segment):
                continue
            for hit in values.extract(fact["type"], segment.text):
                if not any(values.same(fact["type"], hit.value, value) for value in known):
                    result.append(Statement(segment.page, segment.line, segment.row or segment.text, "undecided",
                                            segment.text[hit.start:hit.end], why="unknown value, possibly altered"))
    return result


def summarise(statements: list[Statement]) -> tuple[str, str]:
    """One label for a fact from all statements about it."""
    outcomes = {s.outcome for s in statements}
    blocking = [s for s in statements if s.outcome == "undecided" and (s.has_old or not s.has_current)]
    if "wrong" in outcomes:
        return "wrong", "at least one labelled place has another value"
    if "outdated" in outcomes:
        return "outdated", "at least one place has the old value"
    if blocking:
        return "unclear", blocking[0].why
    if "correct" in outcomes:
        return "correct", "every decided place has the current value"
    if statements:
        return "unclear", statements[0].why
    return "lost", "no value found beside this service and key"


def known_values(facts: list[dict], kind: str) -> set:
    """Everything of this type that really exists in the estate, including the second error codes."""
    services = values.SERVICES
    known = {values.ledger_value(kind, value, f["unit"]) for f in facts if f["type"] == kind
             for value in (f["value"], f["previous_value"]) if value is not None}
    if kind == "identifier":
        known |= {data["second_error"][0] for data in services.values()}
        known |= set(getattr(values.DATA, "OTHER_IDENTIFIERS", ()))
        known |= {f"{data['prefix']}_{tail}" for data in services.values() for tail in ("MAX_RETRIES", "LOG_LEVEL")}
        known |= {service.upper().replace("-", "_") + "_URL" for service in services}
        known = {str(value).upper() for value in known}
    return known


def label_facts(facts: list[dict], wiki: Path) -> list[dict]:
    """Label every ledger fact against the wiki in ``wiki``."""
    pages = read_wiki(wiki)
    known = {kind: known_values(facts, kind) for kind in ("endpoint", "identifier")}
    labels = []
    for fact in facts:
        if fact["type"] in known:
            statements = decide_distinctive(fact, pages)
            if not statements and fact["value"] is not None:
                statements = unknown_identifiers(fact, pages, known[fact["type"]])
        else:
            statements = [s for page in pages for segment in page.segments if (s := decide(fact, segment))]
        label, why = summarise(statements)
        if fact["value"] is None and label == "lost":
            label, why = "correct", "no longer exists, and the wiki does not mention it"
        labels.append({
            "id": fact["id"], "service": fact["service"], "key": fact["key"], "label": label, "why": why,
            "decided_by": "rule" if label != "unclear" else None,
            "mixed": "correct" in {s.outcome for s in statements} and label in ("outdated", "wrong"),
            "statements": [{"page": s.page, "line": s.line, "outcome": s.outcome, "found": s.found,
                            "why": s.why, "text": s.text} for s in statements],
        })
    return labels


# ---------------------------------------------------------------- review and output

def review_items(facts: list[dict], labels: list[dict], earlier: list[dict]) -> list[dict]:
    """What a person has to decide. Decisions already made for the same text are kept."""
    done = {item["id"]: item for item in earlier if item.get("decision")}
    by_id = {fact["id"]: fact for fact in facts}
    items = []
    for label in labels:
        if label["label"] != "unclear":
            continue
        fact, old = by_id[label["id"]], done.get(label["id"])
        keep = old if old and old["statements"] == label["statements"] else {}
        items.append({
            "id": label["id"], "key": label["key"], "scope": fact["scope"], "why": label["why"],
            "current_value": None if fact["value"] is None else values.show(fact["value"], fact["unit"]),
            "old_value": None if fact["previous_value"] is None else values.show(fact["previous_value"], fact["unit"]),
            "statements": label["statements"], "decision": keep.get("decision"), "found": keep.get("found"),
            "decided_by": keep.get("decided_by"),
        })
    return items


def merge_review(labels: list[dict], items: list[dict]) -> None:
    decisions = {item["id"]: item for item in items if item["decision"]}
    for label in labels:
        item = decisions.get(label["id"])
        if item:
            if item["decision"] not in LABELS:
                raise ValueError(f"{item['id']}: decision must be one of {', '.join(LABELS)}")
            label["label"], label["decided_by"] = item["decision"], item.get("decided_by") or "person"
            label["why"], label["found_by_reviewer"] = "review", item.get("found")


def affected(labels: list[dict], questions: list[dict]) -> dict:
    """Split the fact questions by what the wiki does with their fact."""
    by_id = {label["id"]: label["label"] for label in labels}
    groups: dict[str, list[str]] = {"affected": [], "unaffected": [], "undecided": []}
    for question in questions:
        if question["kind"] == "fact":
            label = by_id[question["ledger_id"]]
            name = {"correct": "unaffected", "unclear": "undecided"}.get(label, "affected")
            groups[name].append(question["id"])
    return groups


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--estate", type=Path, default=ESTATE_DIR)
    args = parser.parse_args()
    use_estate(args.estate)
    wiki = args.estate / "wiki_rounds" / f"r{args.round}"
    if not list(wiki.rglob("*.md")):
        print(f"No wiki pages in {wiki}")
        return 1
    truth = json.loads((args.estate / "ledger.json").read_text(encoding="utf-8"))
    if truth["state"] != "changed":
        print("Note: the change set has not been applied, so nothing can be labelled outdated.")
    review_path = args.estate / f"review_r{args.round}.json"
    earlier = json.loads(review_path.read_text(encoding="utf-8")) if review_path.exists() else []
    labels = label_facts(truth["facts"], wiki)
    items = review_items(truth["facts"], labels, earlier)
    merge_review(labels, items)
    groups = affected(labels, json.loads(questions_path(args.estate).read_text(encoding="utf-8"))["questions"])
    counts = {name: sum(label["label"] == name for label in labels) for name in LABELS}
    write_json(args.estate / f"labels_r{args.round}.json",
               {"round": args.round, "ledger_state": truth["state"], "counts": counts, "questions": groups,
                # Decided by rule, but worth a look: a rule can misread a table or miss a paraphrase.
                "to_confirm": [label["id"] for label in labels
                               if label["label"] in ("wrong", "lost") and label["decided_by"] == "rule"],
                "facts": labels})
    write_json(review_path, items)
    print(json.dumps({"counts": counts, "questions": {name: len(ids) for name, ids in groups.items()},
                      "to_review": sum(item["decision"] is None for item in items)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
