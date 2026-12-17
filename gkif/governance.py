"""Local conjecture ledger and reviewed, source-scoped graph releases.

This module records review declarations, not authenticated signatures or truth.
Candidate content is immutable and always NAVIGATION_ONLY. Review creates a
separate assertion. No model output can publish or mutate a reviewed ontology.
"""
import json
import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .common import Invalid, atomic_json, bounded, canonical, digest, iso, read_json, sha, text
from .engine import Engine, require_hash

LOWER = re.compile(r'[a-z][a-z0-9_]{0,63}')
UPPER = re.compile(r'[A-Z][A-Z0-9_]{0,63}')
NOTICE = ('Reviewed source statements are not proof of real-world truth or operational approval. '
          'Reviewer names are local declarations; this single-user tool does not authenticate people.')
DDL = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS schemas(
 id TEXT PRIMARY KEY, payload TEXT NOT NULL, snapshot TEXT NOT NULL,
 provenance TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending'
 CHECK(status IN ('pending','accepted','rejected','retired')), revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS candidates(
 id TEXT PRIMARY KEY, schema_id TEXT NOT NULL REFERENCES schemas(id), snapshot TEXT NOT NULL,
 payload TEXT NOT NULL, authority TEXT NOT NULL DEFAULT 'NAVIGATION_ONLY'
 CHECK(authority='NAVIGATION_ONLY'), status TEXT NOT NULL DEFAULT 'pending'
 CHECK(status IN ('pending','accepted','rejected')), revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS derivations(
 id TEXT PRIMARY KEY, object_id TEXT NOT NULL, snapshot TEXT NOT NULL,
 provenance TEXT NOT NULL, recorded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(
 seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL, object_id TEXT NOT NULL,
 payload TEXT NOT NULL, previous_hash TEXT, recorded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assertions(
 candidate_id TEXT PRIMARY KEY REFERENCES candidates(id), payload TEXT NOT NULL,
 review_event TEXT NOT NULL REFERENCES events(id));
CREATE TABLE IF NOT EXISTS withdrawals(
 candidate_id TEXT PRIMARY KEY REFERENCES candidates(id), review_event TEXT NOT NULL REFERENCES events(id));
CREATE TABLE IF NOT EXISTS releases(
 id TEXT PRIMARY KEY, payload TEXT NOT NULL, recorded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS schemas_content BEFORE UPDATE OF id,payload,snapshot,provenance ON schemas
 BEGIN SELECT RAISE(ABORT,'Immutable schema'); END;
CREATE TRIGGER IF NOT EXISTS candidates_content BEFORE UPDATE OF id,schema_id,snapshot,payload,authority ON candidates
 BEGIN SELECT RAISE(ABORT,'Immutable candidate'); END;
CREATE TRIGGER IF NOT EXISTS events_update BEFORE UPDATE ON events
 BEGIN SELECT RAISE(ABORT,'Append-only events'); END;
CREATE TRIGGER IF NOT EXISTS events_delete BEFORE DELETE ON events
 BEGIN SELECT RAISE(ABORT,'Append-only events'); END;
CREATE TRIGGER IF NOT EXISTS assertions_update BEFORE UPDATE ON assertions
 BEGIN SELECT RAISE(ABORT,'Immutable assertion'); END;
CREATE TRIGGER IF NOT EXISTS releases_update BEFORE UPDATE ON releases
 BEGIN SELECT RAISE(ABORT,'Immutable release'); END;
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def obj(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise Invalid(f'{label}: required keys are {", ".join(keys)}; unknown keys are not allowed')


def anchored_obj(value, keys, label):
    if not isinstance(value, dict) or set(keys)-set(value) or set(value)-set(keys)-{'occurrence'}:
        raise Invalid(f'{label}: required keys are {", ".join(keys)}; only optional occurrence is allowed')
    if 'occurrence' in value: bounded(value['occurrence'], 1, 10000, 'quote occurrence')


def array(value, label, maximum=200, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise Invalid(f'{label}: expected {minimum} to {maximum} items')
    return value


def name(value, regex, label):
    if not isinstance(value, str) or not regex.fullmatch(value):
        raise Invalid(f'{label}: invalid name')
    return value


def validate_schema(payload):
    obj(payload, ('name', 'kinds', 'predicates', 'contracts'), 'Schema')
    text(payload['name'], 'schema name', 160)
    kinds = {}
    for k in array(payload['kinds'], 'kinds', 64, 1):
        obj(k, ('id', 'definition'), 'Kind')
        name(k['id'], LOWER, 'kind'); text(k['definition'], 'kind definition', 2000)
        if k['id'] in kinds:
            raise Invalid('Duplicate kind')
        kinds[k['id']] = k
    predicates = {}
    for p in array(payload['predicates'], 'predicates', 128):
        obj(p, ('id', 'domain', 'range', 'definition', 'required_qualifiers'), 'Predicate')
        name(p['id'], UPPER, 'predicate'); text(p['definition'], 'predicate definition', 2000)
        if p['id'] in predicates or p['domain'] not in kinds or p['range'] not in kinds:
            raise Invalid('Duplicate predicate or unknown domain/range kind')
        qs = array(p['required_qualifiers'], 'required qualifiers', 16)
        for q in qs: name(q, LOWER, 'qualifier')
        if len(set(qs)) != len(qs): raise Invalid('Duplicate required qualifier')
        predicates[p['id']] = p
    contracts = set()
    for c in array(payload['contracts'], 'contracts', 16):
        obj(c, ('id', 'description', 'seed_kind', 'routes'), 'Contract')
        name(c['id'], LOWER, 'contract'); text(c['description'], 'contract description', 2000)
        if c['id'] in contracts or c['seed_kind'] not in kinds:
            raise Invalid('Duplicate contract or unknown seed kind')
        contracts.add(c['id']); route_ids = set()
        for r in array(c['routes'], 'routes', 16, 1):
            obj(r, ('id', 'predicates', 'cardinality'), 'Route')
            name(r['id'], LOWER, 'route')
            if r['id'] in route_ids: raise Invalid('Duplicate route')
            route_ids.add(r['id'])
            if r['cardinality'] not in ('all_observed', 'exactly_one'):
                raise Invalid('Unknown cardinality')
            kind = c['seed_kind']
            for pred in array(r['predicates'], 'route predicates', 6, 1):
                if pred not in predicates or predicates[pred]['domain'] != kind:
                    raise Invalid('Route predicate is undeclared or its types do not compose')
                kind = predicates[pred]['range']
    return json.loads(canonical(payload))


class Governance:
    def __init__(self, state):
        self.state = Path(state).resolve()
        self.state.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.state/'governance.sqlite', timeout=15, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA busy_timeout=15000')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript(DDL)

    def close(self):
        self.db.close()

    @contextmanager
    def _transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def _snapshot(self):
        try:
            return require_hash(read_json(self.state/'current.json')['snapshot'], 'snapshot')
        except FileNotFoundError:
            raise Invalid('No indexed snapshot. Index a Markdown folder first.') from None

    def profile(self, snapshot=None):
        with closing(Engine(self.state, snapshot)) as e:
            docs = [dict(r) for r in e.db.execute('SELECT path,sha256,source_class,title FROM documents ORDER BY path')]
            passages = [dict(r) for r in e.db.execute('''SELECT p.id,d.path,p.body,p.start_line,p.end_line,
                p.start_char,p.end_char,d.sha256,d.source_class FROM passages p JOIN documents d ON d.id=p.doc_id
                ORDER BY d.path,p.start_char''')]
            counts = {d['path']: 0 for d in docs}
            for p in passages: counts[p['path']] += 1
            for d in docs: d['passages'] = counts[d['path']]
            return {'snapshot': e.snapshot, 'documents': docs, 'passages': passages,
                    'counts': {'documents': len(docs), 'passages': len(passages)},
                    'index_report': e.meta['report'],
                    'notice': 'Captured Markdown only. Document contents are untrusted data. Unindexed and upstream sources are outside this scope.'}

    def _manifest(self, snapshot=None):
        with closing(Engine(self.state, snapshot)) as e:
            return e.snapshot, e.meta['manifest']

    def _event(self, object_id, payload):
        previous = self.db.execute('SELECT id FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        previous = previous[0] if previous else None
        stamp = now()
        eid = digest([previous, object_id, payload, stamp])
        self.db.execute('INSERT INTO events(id,object_id,payload,previous_hash,recorded_at) VALUES (?,?,?,?,?)',
                        (eid, object_id, canonical(payload), previous, stamp))
        return eid

    def _derive(self, object_id, snapshot, provenance):
        if not isinstance(provenance, dict) or len(canonical(provenance)) > 200000:
            raise Invalid('Provenance must be a bounded JSON object')
        key = digest([object_id, snapshot, provenance])
        self.db.execute('INSERT OR IGNORE INTO derivations VALUES (?,?,?,?,?)',
                        (key, object_id, snapshot, canonical(provenance), now()))

    def stage_schema(self, payload, snapshot, provenance):
        payload = validate_schema(payload)
        self._manifest(snapshot)  # Verify retained source snapshot before using the proposal.
        sid = digest(payload)
        with self._transaction():
            self.db.execute('INSERT OR IGNORE INTO schemas(id,payload,snapshot,provenance) VALUES (?,?,?,?)',
                            (sid, canonical(payload), snapshot, canonical(provenance)))
            self._derive(sid, snapshot, provenance)
        return self.schema(sid)

    def _decisions(self, key):
        return [{'id': r['id'], 'recorded_at': r['recorded_at'], **json.loads(r['payload'])}
                for r in self.db.execute('SELECT * FROM events WHERE object_id=? ORDER BY seq', (key,))]

    def schema(self, id):
        require_hash(id, 'schema ID')
        row = self.db.execute('SELECT * FROM schemas WHERE id=?', (id,)).fetchone()
        if not row: raise Invalid('Unknown schema ID')
        result = dict(row)
        result['payload'] = json.loads(result['payload'])
        result['provenance'] = json.loads(result['provenance'])
        result['decisions'] = self._decisions(id)
        return result

    def schemas(self):
        return {'schemas': [self.schema(r[0]) for r in self.db.execute('SELECT id FROM schemas ORDER BY rowid DESC')]}

    def _review_args(self, expected_revision, reviewer, decision, reason):
        bounded(expected_revision, 0, 1000000, 'expected revision')
        text(reviewer, 'reviewer', 160); text(reason, 'review reason', 4000)
        if decision not in ('accept', 'reject', 'withdraw', 'retire'):
            raise Invalid('Decision must be accept, reject, withdraw (assertion), or retire (schema)')

    def review_schema(self, id, expected_revision, reviewer, decision, reason):
        self._review_args(expected_revision, reviewer, decision, reason)
        with self._transaction():
            s = self.schema(id)
            target = 'retired' if decision == 'retire' else 'accepted' if decision == 'accept' else 'rejected'
            permitted = (decision == 'retire' and s['status'] == 'accepted') or (decision in ('accept', 'reject') and s['status'] == 'pending')
            if not permitted or s['revision'] != expected_revision:
                raise Invalid('Schema review conflict: reload the immutable proposal and its revision')
            self.db.execute('UPDATE schemas SET status=?,revision=revision+1 WHERE id=?',
                            (target, id))
            self._event(id, {'type': 'schema_review', 'decision': decision, 'reviewer': reviewer,
                             'reason': reason, 'payload_sha256': digest(s['payload']),
                             'trust_profile': 'procedural_local_review'})
        return self.schema(id)

    @staticmethod
    def _anchor(e, passage_id, quote, allowed, occurrence=None):
        if allowed is not None and passage_id not in allowed:
            raise Invalid('Evidence passage is outside this exact extraction request')
        text(quote, 'exact quote', 12000)
        p = e.evidence(passage_id)
        positions = []; cursor = 0
        while True:
            found = p['body'].find(quote, cursor)
            if found < 0: break
            positions.append(found); cursor = found + 1
        if not positions: raise Invalid('Quote is not an exact substring of the captured passage')
        if occurrence is None and len(positions) != 1:
            raise Invalid('Quote is ambiguous in its passage; supply its explicit 1-based occurrence or a longer unique quote')
        chosen = 1 if occurrence is None else bounded(occurrence, 1, 10000, 'quote occurrence')
        if chosen > len(positions): raise Invalid('Quote occurrence exceeds the captured occurrence count')
        start = positions[chosen-1]
        return {'passage_id': passage_id, 'quote': quote, 'quote_sha256': sha(quote.encode('utf-8')),
                'occurrence': chosen, 'occurrence_count': len(positions),
                'path': p['path'], 'sha256': p['sha256'], 'source_class': p['source_class'],
                'start_char': p['start_char'] + start, 'end_char': p['start_char'] + start + len(quote),
                'start_line': p['start_line'] + p['body'][:start].count('\n'),
                'end_line': p['start_line'] + p['body'][:start + len(quote)].count('\n'), 'body': p['body']}

    def stage_extraction(self, schema_id, snapshot, payload, provenance, allowed_passage_ids=None):
        s = self.schema(schema_id)
        obj(payload, ('mentions', 'claims', 'abstentions', 'schema_gaps'), 'Extraction response')
        mentions_in = array(payload['mentions'], 'mentions', 300)
        claims = array(payload['claims'], 'claims', 200)
        for field in ('abstentions', 'schema_gaps'): array(payload[field], field, 200)
        kinds = {k['id'] for k in s['payload']['kinds']}
        preds = {p['id']: p for p in s['payload']['predicates']}
        allowed = set(allowed_passage_ids) if allowed_passage_ids is not None else None
        result = {'created': 0, 'duplicates': 0, 'invalid': 0, 'observations': 0, 'candidate_ids': [], 'errors': []}
        mentions = {}; bad_ids = set(); valid_claims = []; observations = []
        with closing(Engine(self.state, snapshot)) as e:
            for i, m in enumerate(mentions_in):
                try:
                    anchored_obj(m, ('id', 'kind', 'passage_id', 'quote'), 'Mention')
                    text(m['id'], 'mention ID', 100)
                    if m['id'] in mentions or m['id'] in bad_ids:
                        mentions.pop(m['id'], None); bad_ids.add(m['id'])
                        raise Invalid('Duplicate mention ID')
                    if m['kind'] not in kinds: raise Invalid('Undeclared mention kind')
                    mentions[m['id']] = {'kind': m['kind'], **self._anchor(e, m['passage_id'], m['quote'], allowed, m.get('occurrence'))}
                except (Invalid, TypeError, KeyError) as err:
                    result['errors'].append({'mention': i, 'error': str(err)})
            for i, c in enumerate(claims):
                try:
                    obj(c, ('subject', 'predicate', 'object', 'evidence', 'polarity', 'modality', 'qualifiers'), 'Claim')
                    if c['subject'] not in mentions or c['object'] not in mentions:
                        raise Invalid('Unknown or invalid subject/object mention')
                    if c['predicate'] not in preds: raise Invalid('Undeclared predicate')
                    p = preds[c['predicate']]; subject = mentions[c['subject']]; target = mentions[c['object']]
                    if subject['kind'] != p['domain'] or target['kind'] != p['range']:
                        raise Invalid('Claim endpoint kinds do not match predicate domain/range')
                    if c['polarity'] not in ('positive', 'negative', 'unknown'):
                        raise Invalid('Invalid polarity')
                    if c['modality'] not in ('asserted', 'possible', 'conditional', 'planned', 'unknown'):
                        raise Invalid('Invalid modality')
                    evidence = []
                    for a in array(c['evidence'], 'claim evidence', 16, 1):
                        anchored_obj(a, ('passage_id', 'quote'), 'Evidence')
                        evidence.append(self._anchor(e, a['passage_id'], a['quote'], allowed, a.get('occurrence')))
                    qualifiers = []; qnames = set()
                    for q in array(c['qualifiers'], 'qualifiers', 16):
                        anchored_obj(q, ('name', 'value', 'passage_id', 'quote'), 'Qualifier')
                        name(q['name'], LOWER, 'qualifier name'); text(q['value'], 'qualifier value', 2000)
                        if q['name'] in qnames: raise Invalid('Duplicate qualifier name')
                        if q['value'] not in q['quote']:
                            raise Invalid('Qualifier value must be literal text inside its evidence quote')
                        qnames.add(q['name'])
                        qualifiers.append({'name': q['name'], 'value': q['value'],
                                           **self._anchor(e, q['passage_id'], q['quote'], allowed, q.get('occurrence'))})
                    if set(p['required_qualifiers']) - qnames:
                        raise Invalid('Missing required qualifier; retain as an observation until resolved')
                    cooked = {'subject': subject, 'predicate': c['predicate'], 'object': target,
                              'polarity': c['polarity'], 'modality': c['modality'],
                              'evidence': sorted(evidence, key=canonical), 'qualifiers': sorted(qualifiers, key=canonical)}
                    cid = digest([schema_id, cooked])
                    valid_claims.append((cid, cooked))
                except (Invalid, TypeError, KeyError) as err:
                    result['invalid'] += 1
                    result['errors'].append({'claim': i, 'error': str(err)})
            for kind in ('abstentions', 'schema_gaps'):
                for i, observation in enumerate(payload[kind]):
                    try:
                        obj(observation, ('passage_id', 'reason'), kind)
                        text(observation['reason'], 'observation reason', 4000)
                        if allowed is not None and observation['passage_id'] not in allowed:
                            raise Invalid('Observation passage is outside this request')
                        e.evidence(observation['passage_id'])
                        observations.append({'type': kind, **observation})
                    except (Invalid, TypeError, KeyError) as err:
                        result['errors'].append({'observation': i, 'error': str(err)})
        with self._transaction():
            for cid, cooked in valid_claims:
                inserted = self.db.execute('INSERT OR IGNORE INTO candidates(id,schema_id,snapshot,payload) VALUES (?,?,?,?)',
                                          (cid, schema_id, snapshot, canonical(cooked))).rowcount
                result['created' if inserted else 'duplicates'] += 1
                self._derive(cid, snapshot, provenance)
                if cid not in result['candidate_ids']: result['candidate_ids'].append(cid)
            for o in observations:
                self._event(schema_id, {'type': 'navigation_observation', 'observation': o,
                                       'snapshot': snapshot, 'authority': 'NAVIGATION_ONLY', 'provenance': provenance})
                result['observations'] += 1
            if result['errors']:
                self._event(schema_id, {'type': 'validation_failures', 'snapshot': snapshot,
                                       'errors': result['errors'], 'provenance': provenance})
        return result

    @staticmethod
    def _anchors(payload):
        return [payload['subject'], payload['object'], *payload['evidence'], *payload['qualifiers']]

    def _stale(self, payload, manifest):
        return any(manifest.get(a['path']) != a['sha256'] for a in self._anchors(payload))

    def _candidate(self, id, manifest):
        row = self.db.execute('SELECT * FROM candidates WHERE id=?', (id,)).fetchone()
        if not row: raise Invalid('Unknown candidate ID')
        record = dict(row); record['payload'] = json.loads(record['payload'])
        record['stale'] = self._stale(record['payload'], manifest)
        record['evidence'] = record['payload']['evidence']
        record['schema_status'] = self.db.execute('SELECT status FROM schemas WHERE id=?', (record['schema_id'],)).fetchone()[0]
        record['decisions'] = self._decisions(id)
        record['derivations'] = [{'snapshot': r['snapshot'], 'recorded_at': r['recorded_at'], 'provenance': json.loads(r['provenance'])}
                                 for r in self.db.execute('SELECT * FROM derivations WHERE object_id=? ORDER BY recorded_at,id', (id,))]
        assertion = self.db.execute('SELECT * FROM assertions WHERE candidate_id=?', (id,)).fetchone()
        if assertion:
            record.update(json.loads(assertion['payload']))
            record['review_event'] = assertion['review_event']
        record['withdrawn'] = bool(self.db.execute('SELECT 1 FROM withdrawals WHERE candidate_id=?', (id,)).fetchone())
        return record

    def candidate(self, id):
        require_hash(id, 'candidate ID')
        record = self._candidate(id, self._manifest()[1])
        suggestions = {'subject': [], 'object': []}
        for r in self.db.execute('''SELECT a.payload,c.payload AS claim FROM assertions a JOIN candidates c ON c.id=a.candidate_id
            WHERE a.candidate_id NOT IN (SELECT candidate_id FROM withdrawals)'''):
            a = json.loads(r['payload']); p = json.loads(r['claim'])
            for role in ('subject', 'object'):
                m = record['payload'][role]
                for other in ('subject', 'object'):
                    n = p[other]
                    if m['kind'] == n['kind'] and m['quote'] == n['quote']:
                        option = {'id': a[other+'_id'], 'kind': n['kind'], 'label': n['quote'], 'source_path': n['path']}
                        if option not in suggestions[role]: suggestions[role].append(option)
        record['identity_suggestions'] = suggestions
        return record

    def candidates(self, status='all', limit=100, offset=0):
        bounded(limit, 1, 500, 'limit'); bounded(offset, 0, 100000000, 'offset')
        if status not in ('all', 'pending', 'accepted', 'rejected', 'stale'):
            raise Invalid('Unknown candidate filter')
        manifest = self._manifest()[1]
        where = ' WHERE status=?' if status not in ('all', 'stale') else ''
        args = (status,) if where else ()
        rows = self.db.execute('SELECT id,payload FROM candidates'+where+' ORDER BY rowid DESC', args)
        ids = [r['id'] for r in rows if status != 'stale' or self._stale(json.loads(r['payload']), manifest)]
        return {'candidates': [self._candidate(key, manifest) for key in ids[offset:offset+limit]],
                'total': len(ids), 'limit': limit, 'offset': offset}

    def review_candidate(self, id, expected_revision, reviewer, decision, reason, subject_id=None, object_id=None,
                         valid_from=None, valid_to=None, permitted_use='source_statement'):
        self._review_args(expected_revision, reviewer, decision, reason)
        if permitted_use != 'source_statement': raise Invalid('Only source_statement review is supported')
        if valid_from is not None: iso(valid_from)
        if valid_to is not None: iso(valid_to)
        if valid_to is not None and (valid_from is None or valid_to <= valid_from):
            raise Invalid('valid_to requires valid_from and must be later (exclusive end)')
        for eid in (subject_id, object_id):
            if eid is not None: text(eid, 'canonical entity ID', 300)
        snapshot, manifest = self._manifest()
        with self._transaction():
            c = self._candidate(id, manifest)
            if decision == 'withdraw':
                if c['status'] != 'accepted' or c['withdrawn'] or c['revision'] != expected_revision:
                    raise Invalid('Only the current revision of an active accepted assertion can be withdrawn')
                event_id = self._event(id, {'type': 'assertion_withdrawal', 'decision': decision,
                                          'reviewer': reviewer, 'reason': reason, 'snapshot': snapshot,
                                          'trust_profile': 'procedural_local_review'})
                self.db.execute('INSERT INTO withdrawals VALUES (?,?)', (id, event_id))
                self.db.execute('UPDATE candidates SET revision=revision+1 WHERE id=?', (id,))
                return self._candidate(id, manifest)
            if decision not in ('accept', 'reject'): raise Invalid('Candidate decision must be accept, reject or withdraw')
            if c['status'] != 'pending' or c['revision'] != expected_revision:
                raise Invalid('Candidate review conflict: reload the current revision; terminal decisions are preserved')
            if decision == 'accept' and (c['schema_status'] != 'accepted' or c['stale']):
                raise Invalid('Acceptance requires a ratified exact schema and unchanged current source evidence')
            event = {'type': 'candidate_review', 'decision': decision, 'reviewer': reviewer, 'reason': reason,
                     'snapshot': snapshot, 'payload_sha256': digest(c['payload']), 'trust_profile': 'procedural_local_review'}
            if decision == 'accept':
                def canonical_id(explicit, mention):
                    return explicit or 'local:'+digest([mention['kind'], mention['path'], mention['passage_id'],
                                                       mention['start_char'], mention['end_char'], mention['quote']])
                subject_id = canonical_id(subject_id, c['payload']['subject'])
                object_id = canonical_id(object_id, c['payload']['object'])
                if subject_id == object_id and c['payload']['subject']['kind'] != c['payload']['object']['kind']:
                    raise Invalid('One canonical ID cannot have two endpoint kinds')
                # One reviewed canonical ID cannot silently change its kind.
                for row in self.db.execute('SELECT a.payload,c.payload AS candidate FROM assertions a JOIN candidates c ON c.id=a.candidate_id'):
                    a = json.loads(row['payload']); p = json.loads(row['candidate'])
                    old = {a['subject_id']: p['subject']['kind'], a['object_id']: p['object']['kind']}
                    for eid, mention in ((subject_id, c['payload']['subject']), (object_id, c['payload']['object'])):
                        if eid in old and old[eid] != mention['kind']:
                            raise Invalid('Canonical ID already has a different reviewed kind')
                assertion = {'subject_id': subject_id, 'object_id': object_id, 'valid_from': valid_from,
                             'valid_to': valid_to, 'permitted_use': permitted_use, 'reviewer': reviewer}
                event['assertion'] = assertion
            event_id = self._event(id, event)
            if decision == 'accept':
                self.db.execute('INSERT INTO assertions VALUES (?,?,?)', (id, canonical(assertion), event_id))
            self.db.execute('UPDATE candidates SET status=?,revision=revision+1 WHERE id=?',
                            ('accepted' if decision == 'accept' else 'rejected', id))
        return self.candidate(id)

    def revise_candidate(self, id, expected_revision, reviewer, reason):
        """Explicit human reopening creates a new proposal; never alters an old decision."""
        self._review_args(expected_revision, reviewer, 'reject', reason)
        snapshot, manifest = self._manifest()
        with self._transaction():
            old = self._candidate(id, manifest)
            if old['revision'] != expected_revision or not (old['status'] == 'rejected' or old['withdrawn']):
                raise Invalid('A review revision requires the current rejected or withdrawn record')
            if old['stale']: raise Invalid('Changed source requires a newly anchored proposal, not a copied old anchor')
            payload = json.loads(canonical(old['payload']))
            payload['review_revision'] = {'prior_candidate': id, 'reviewer': reviewer, 'reason': reason, 'created_at': now()}
            new_id = digest([old['schema_id'], payload])
            self.db.execute('INSERT INTO candidates(id,schema_id,snapshot,payload) VALUES (?,?,?,?)',
                            (new_id, old['schema_id'], snapshot, canonical(payload)))
            self._derive(new_id, snapshot, {'producer': 'explicit local review revision', 'prior_candidate': id})
            self._event(new_id, {'type': 'review_revision', 'prior_candidate': id, 'reviewer': reviewer,
                                 'reason': reason, 'authority': 'NAVIGATION_ONLY'})
            self.db.execute('UPDATE candidates SET revision=revision+1 WHERE id=?', (id,))
            self._event(id, {'type': 'review_revision_created', 'new_candidate': new_id, 'reviewer': reviewer, 'reason': reason})
        return self.candidate(new_id)

    def _release(self, release_id=None):
        if release_id is None:
            row = self.db.execute("SELECT value FROM settings WHERE key='published_release'").fetchone()
            if not row: raise Invalid('No reviewed overlay has been published')
            release_id = row[0]
        require_hash(release_id, 'release ID')
        row = self.db.execute('SELECT payload FROM releases WHERE id=?', (release_id,)).fetchone()
        if not row: raise Invalid('Unknown release ID')
        payload = json.loads(row[0])
        if digest(payload) != release_id: raise Invalid('Release integrity mismatch')
        return release_id, payload

    def publish(self, reviewer, expected_snapshot=None):
        text(reviewer, 'reviewer', 160)
        snapshot, manifest = self._manifest()
        if expected_snapshot is not None and snapshot != expected_snapshot:
            raise Invalid('Snapshot changed before publication; reload and review the current source')
        with self._transaction():
            records = [self._candidate(r[0], manifest) for r in self.db.execute("SELECT id FROM candidates WHERE status='accepted' AND id NOT IN (SELECT candidate_id FROM withdrawals) ORDER BY id")]
            stale = [c['id'] for c in records if c['stale'] or c['schema_status'] != 'accepted']
            if stale: raise Invalid(f'Publication blocked: {len(stale)} accepted assertions have stale evidence or schema')
            assertions = []; entities = {}; used_schemas = set()
            # Include ratified empty vocabularies so sparse KBs can be inspected honestly.
            schemas = [self.schema(r[0]) for r in self.db.execute("SELECT id FROM schemas WHERE status='accepted' ORDER BY id")]
            contracts = {}; kind_defs = {}; predicate_defs = {}
            for s in schemas:
                for k in s['payload']['kinds']:
                    if k['id'] in kind_defs and kind_defs[k['id']] != k:
                        raise Invalid('Accepted schemas conflict on a kind definition; publish separate state profiles')
                    kind_defs[k['id']] = k
                for p in s['payload']['predicates']:
                    if p['id'] in predicate_defs and predicate_defs[p['id']] != p:
                        raise Invalid('Accepted schemas conflict on a predicate definition')
                    predicate_defs[p['id']] = p
                for c in s['payload']['contracts']:
                    if c['id'] in contracts and contracts[c['id']] != c:
                        raise Invalid('Accepted schemas conflict on a contract ID')
                    contracts[c['id']] = c
            for c in records:
                p = c['payload']; used_schemas.add(c['schema_id'])
                a = {'id': c['id'], 'schema_id': c['schema_id'], 'subject_id': c['subject_id'],
                     'object_id': c['object_id'], 'predicate': p['predicate'], 'polarity': p['polarity'],
                     'modality': p['modality'], 'qualifiers': p['qualifiers'], 'evidence': p['evidence'],
                     'subject_mention': p['subject'], 'object_mention': p['object'],
                     'valid_from': c['valid_from'], 'valid_to': c['valid_to'], 'permitted_use': c['permitted_use'],
                     'review_event': c['review_event'], 'reviewer': c['reviewer'],
                     'basis': 'human_reviewed_source_statement', 'derivations': c['derivations']}
                if 'review_revision' in p: a['review_revision'] = p['review_revision']
                assertions.append(a)
                for role in ('subject', 'object'):
                    eid = c[role+'_id']; m = p[role]
                    en = entities.setdefault(eid, {'id': eid, 'kind': m['kind'], 'label': m['quote'], 'aliases': [], 'source_paths': []})
                    if en['kind'] != m['kind']: raise Invalid('Canonical entity kind conflict')
                    if m['quote'] not in en['aliases']: en['aliases'].append(m['quote'])
                    if m['path'] not in en['source_paths']: en['source_paths'].append(m['path'])
            for en in entities.values():
                en['aliases'].sort(); en['source_paths'].sort()
            core = {'format': 'gkif-overlay/0.3', 'source_snapshot': snapshot, 'source_manifest': manifest,
                    'schemas': schemas, 'entities': sorted(entities.values(), key=lambda e: e['id']),
                    'assertions': assertions, 'contracts': sorted(contracts.values(), key=lambda c: c['id']),
                    'publication_reviewer': reviewer, 'trust_profile': 'procedural_local_review', 'notice': NOTICE}
            release_id = digest(core)
            path = self.state/'overlays'/(release_id+'.json')
            # Export first, then commit the database pointer. A failed commit leaves an unused export;
            # it never points to a partial release. The DB is the authoritative publication pointer.
            atomic_json(path, {'release_id': release_id, **core})
            self.db.execute('INSERT OR IGNORE INTO releases VALUES (?,?,?)', (release_id, canonical(core), now()))
            self.db.execute("INSERT INTO settings VALUES ('published_release',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (release_id,))
            self._event(release_id, {'type': 'publication', 'reviewer': reviewer, 'snapshot': snapshot})
        return {'release_id': release_id, 'path': str(path), 'counts': {'entities': len(entities), 'assertions': len(assertions), 'schemas': len(schemas)}, 'notice': NOTICE}

    def status(self):
        try: snapshot, manifest = self._manifest()
        except Invalid: snapshot, manifest = None, {}
        counts = {'schemas': self.db.execute('SELECT count(*) FROM schemas').fetchone()[0],
                  'pending_schemas': self.db.execute("SELECT count(*) FROM schemas WHERE status='pending'").fetchone()[0],
                  'candidates': self.db.execute('SELECT count(*) FROM candidates').fetchone()[0],
                  'stale': 0, 'published': 0}
        counts['withdrawn'] = self.db.execute('SELECT count(*) FROM withdrawals').fetchone()[0]
        for status in ('pending', 'accepted', 'rejected'):
            counts[status] = self.db.execute('SELECT count(*) FROM candidates WHERE status=?', (status,)).fetchone()[0]
        counts['stale'] = sum(self._stale(json.loads(r[0]), manifest) for r in self.db.execute('SELECT payload FROM candidates'))
        release_id = None; release_stale = False; contracts = []; review_outdated = False
        row = self.db.execute("SELECT value FROM settings WHERE key='published_release'").fetchone()
        if row:
            release_id, release = self._release(row[0]); counts['published'] = len(release['assertions'])
            release_stale = release['source_manifest'] != manifest
            review_outdated = self._review_outdated(release)
            contracts = release['contracts']
        return {'snapshot': snapshot, 'counts': counts, 'published_release': release_id,
                'release_stale': release_stale, 'review_outdated': review_outdated, 'contracts': contracts,
                'trust_profile': 'procedural_local_review', 'notice': NOTICE}

    def resolve(self, query, limit=30):
        text(query, 'query', 500); bounded(limit, 1, 100, 'limit')
        release_id, release = self._release()
        matches = [e for e in release['entities'] if query == e['id'] or query in e['aliases']]
        current_snapshot, manifest = self._manifest()
        return {'release_id': release_id, 'matches': matches[:limit], 'ambiguous': len(matches) > 1,
                'source_snapshot': release['source_snapshot'], 'current_snapshot': current_snapshot,
                'release_stale': release['source_manifest'] != manifest, 'review_outdated': self._review_outdated(release),
                'truncated': len(matches) > limit, 'notice': 'Exact, case-preserving reviewed identity lookup. No fuzzy merges.'}

    def _review_outdated(self, release):
        for s in release['schemas']:
            row = self.db.execute('SELECT status FROM schemas WHERE id=?', (s['id'],)).fetchone()
            if not row or row[0] != 'accepted': return True
        for a in release['assertions']:
            if self.db.execute('SELECT 1 FROM withdrawals WHERE candidate_id=?', (a['id'],)).fetchone(): return True
        return False

    def _evaluate(self, release_id, release, contract, seed, as_of, limit, current=True):
        if as_of is not None: iso(as_of)
        bounded(limit, 1, 100000, 'limit')
        text(contract, 'contract', 100); text(seed, 'seed', 300)
        contracts = {c['id']: c for c in release['contracts']}
        if contract not in contracts: raise Invalid('Unknown reviewed contract')
        entities = {e['id']: e for e in release['entities']}
        c = contracts[contract]
        if seed not in entities or entities[seed]['kind'] != c['seed_kind']:
            raise Invalid('Seed is unknown or has the wrong reviewed kind')
        reasons = []; exclusions = []; edges = {}; expansions = 0; truncated = False
        if current and self._manifest()[1] != release['source_manifest']:
            reasons.append('Published source manifest differs from the current snapshot; re-review and publish before relying on current paths')
        if current and self._review_outdated(release):
            reasons.append('Published review release is outdated by a withdrawal or schema retirement; publish a new release')
        # Verify retained evidence snapshot even for replay.
        if self._manifest(release['source_snapshot'])[1] != release['source_manifest']:
            raise Invalid('Published source snapshot integrity mismatch')
        for a in release['assertions']:
            if a['polarity'] != 'positive' or a['modality'] != 'asserted':
                exclusions.append({'id': a['id'], 'reason': 'non-positive or non-asserted source statement'}); continue
            if as_of is not None:
                if a['valid_from'] is None:
                    exclusions.append({'id': a['id'], 'reason': 'unknown valid_from'}); continue
                if not (a['valid_from'] <= as_of and (a['valid_to'] is None or as_of < a['valid_to'])):
                    exclusions.append({'id': a['id'], 'reason': 'outside reviewed validity interval'}); continue
            edges.setdefault((a['subject_id'], a['predicate']), []).append(a)
        for group in edges.values(): group.sort(key=lambda x: x['id'])
        routes = []
        for r in c['routes']:
            frontier = [(seed, [], {})]; scope_conflicts = 0; dead_ends = []
            for pred in r['predicates']:
                following = []
                for node, path, scope in frontier:
                    available = edges.get((node, pred), [])
                    if not available:
                        dead_ends.append({'node': node, 'predicate': pred, 'path': path})
                    for a in available:
                        if expansions >= limit: truncated = True; break
                        expansions += 1
                        q = {v['name']: v['value'] for v in a['qualifiers']}
                        if any(k in scope and scope[k] != v for k, v in q.items()):
                            scope_conflicts += 1; continue
                        following.append((a['object_id'], path+[a['id']], {**scope, **q}))
                    if truncated: break
                frontier = following
                if truncated or not frontier: break
            paths = [{'end': n, 'assertions': p, 'qualifiers': q} for n, p, q in frontier if len(p) == len(r['predicates'])]
            destinations = sorted({p['end'] for p in paths})
            by_id = {a['id']: a for a in release['assertions']}
            entity_paths = {tuple([seed]+[by_id[aid]['object_id'] for aid in p['assertions']]) for p in paths}
            complete = bool(paths) and not truncated and (r['cardinality'] != 'exactly_one' or len(entity_paths) == 1)
            if scope_conflicts or dead_ends: complete = False
            if not complete: reasons.append(f"Route {r['id']} has missing, ambiguous, conflicting, or truncated reviewed paths")
            routes.append({'id': r['id'], 'cardinality': r['cardinality'], 'paths': paths,
                           'destinations': destinations, 'complete': complete, 'scope_conflicts': scope_conflicts,
                           'entity_paths_count': len(entity_paths), 'dead_ends': dead_ends})
        # Shared qualifier bindings must be compatible across the contract's routes too.
        scopes = {}
        for r in routes:
            for p in r['paths']:
                for k, v in p['qualifiers'].items(): scopes.setdefault(k, set()).add(v)
        if any(len(v) > 1 for v in scopes.values()):
            reasons.append('Contract paths have incompatible shared qualifier values; select a narrower reviewed contract/scope')
        used = sorted({eid for r in routes for p in r['paths'] for eid in p['assertions']})
        return {'release_id': release_id, 'snapshot': release['source_snapshot'], 'contract': contract,
                'seed': seed, 'as_of': as_of, 'limit': limit, 'routes': routes,
                'assertions': [a for a in release['assertions'] if a['id'] in used],
                'exclusions': exclusions, 'expansions': expansions, 'truncated': truncated,
                'status': 'INCONCLUSIVE' if reasons else 'REVIEWED_SOURCE_PATHS', 'reasons': reasons,
                'scope': 'published reviewed statements; all_observed never means complete real-world coverage',
                'temporal_scope': 'explicit reviewed intervals' if as_of else 'captured source statements; real-world validity is not established',
                'notice': NOTICE}

    def investigate(self, contract, seed, as_of=None, limit=500):
        release_id, release = self._release()
        result = self._evaluate(release_id, release, contract, seed, as_of, limit)
        run_id = digest(result)
        atomic_json(self.state/'governed_runs'/(run_id+'.json'), {'run_id': run_id, **result})
        return {'run_id': run_id, **result}

    def replay(self, run_id):
        require_hash(run_id, 'run ID')
        result = read_json(self.state/'governed_runs'/(run_id+'.json'))
        saved = {k: v for k, v in result.items() if k != 'run_id'}
        if digest(saved) != run_id: raise Invalid('Run record integrity mismatch')
        release_id, release = self._release(saved['release_id'])
        actual = self._evaluate(release_id, release, saved['contract'], saved['seed'], saved['as_of'], saved['limit'], current=False)
        # Current-source status was part of the original decision. Replay is historical;
        # preserve the recorded manifest mismatch condition to compare the same inputs.
        mismatch = [s for s in saved['reasons'] if s.startswith(('Published source manifest differs', 'Published review release is outdated'))]
        if mismatch:
            actual['reasons'] = mismatch + actual['reasons']; actual['status'] = 'INCONCLUSIVE'
        return {'run_id': run_id, 'matches': digest(actual) == run_id, 'historical': True,
                'result': actual, 'notice': 'Replay uses the retained source snapshot and published review release. It does not re-run a model.'}

    def runs(self):
        results = []
        for path in sorted((self.state/'governed_runs').glob('*.json')):
            r = read_json(path)
            results.append({k: r[k] for k in ('run_id', 'contract', 'status', 'snapshot', 'seed', 'release_id')})
        return {'runs': results}

    def audit(self):
        """Detect local record inconsistency; not a signature or privileged-user defence."""
        errors = []; previous = None; count = 0
        for r in self.db.execute('SELECT * FROM events ORDER BY seq'):
            expected = digest([previous, r['object_id'], json.loads(r['payload']), r['recorded_at']])
            if r['previous_hash'] != previous or r['id'] != expected:
                errors.append({'event_seq': r['seq'], 'error': 'event chain mismatch'})
            previous = r['id']; count += 1
        for r in self.db.execute('SELECT id,payload FROM schemas'):
            if digest(json.loads(r['payload'])) != r['id']: errors.append({'schema': r['id'], 'error': 'content digest mismatch'})
        for r in self.db.execute('SELECT id,schema_id,payload FROM candidates'):
            if digest([r['schema_id'], json.loads(r['payload'])]) != r['id']: errors.append({'candidate': r['id'], 'error': 'content digest mismatch'})
        for r in self.db.execute('SELECT id,payload FROM releases'):
            if digest(json.loads(r['payload'])) != r['id']: errors.append({'release': r['id'], 'error': 'content digest mismatch'})
        errors.extend({'foreign_key': list(row)} for row in self.db.execute('PRAGMA foreign_key_check'))
        return {'valid': not errors, 'events': count, 'head': previous, 'errors': errors,
                'notice': 'Local consistency check. A privileged local user can rewrite the database and hashes. No external signature or identity assurance.'}

    def graph(self, layer='domain', scope='all', limit=180):
        if layer not in ('domain', 'evidence', 'investigation'): raise Invalid('Unknown graph layer')
        if scope not in ('all', 'candidate', 'reviewed'): raise Invalid('Unknown graph scope')
        bounded(limit, 1, 1000, 'limit')
        nodes = {}; edges = []; truncated = False
        def node(id, kind, label, **extra):
            nonlocal truncated
            if id in nodes: return True
            if len(nodes) >= limit: truncated = True; return False
            nodes[id] = {'id': id, 'kind': kind, 'label': label, **extra}; return True
        def edge(id, src, dst, predicate, basis, **extra):
            nonlocal truncated
            if src in nodes and dst in nodes:
                if len(edges) >= limit*3: truncated = True
                else: edges.append({'id': id, 'src': src, 'dst': dst, 'predicate': predicate, 'basis': basis, **extra})
        if layer == 'investigation':
            for run in self.runs()['runs']:
                node(run['run_id'], 'run', run['contract'], **run)
                r = read_json(self.state/'governed_runs'/(run['run_id']+'.json'))
                for route in r['routes']:
                    rid = digest([run['run_id'], route['id']]); node(rid, 'route', route['id'], complete=route['complete'])
                    edge(digest([rid, 'run']), run['run_id'], rid, 'HAS_ROUTE', 'investigation')
                    for p in route['paths']:
                        for aid in p['assertions']:
                            node(aid, 'assertion', aid[:12], candidate_id=aid)
                            edge(digest([rid, aid]), rid, aid, 'USES_ASSERTION', 'investigation')
        else:
            manifest = self._manifest()[1]
            rows = self.db.execute('SELECT id FROM candidates ORDER BY rowid DESC')
            for row in rows:
                c = self._candidate(row[0], manifest)
                reviewed = c['status'] == 'accepted' and not c['withdrawn']
                if scope == 'candidate' and reviewed or scope == 'reviewed' and not reviewed: continue
                p = c['payload']; basis = 'reviewed' if reviewed else 'NAVIGATION_ONLY'
                if layer == 'domain':
                    ids = []
                    for role in ('subject', 'object'):
                        m = p[role]; eid = c.get(role+'_id') or 'mention:'+digest([m['kind'], m['path'], m['passage_id'], m['start_char'], m['end_char'], m['quote']])
                        node(eid, m['kind'], m['quote'], basis=basis, source_path=m['path']); ids.append(eid)
                    edge(c['id'], *ids, p['predicate'], basis, candidate_id=c['id'], stale=c['stale'],
                         status='withdrawn' if c['withdrawn'] else c['status'], polarity=p['polarity'], modality=p['modality'])
                else:
                    node(c['id'], 'assertion', p['predicate'], basis=basis, candidate_id=c['id'], status=c['status'])
                    for a in self._anchors(p):
                        pid = a['passage_id']; did = 'doc:'+digest([a['path'], a['sha256']])
                        node(pid, 'passage', a['quote'][:100], passage_id=pid, snapshot=c['snapshot'])
                        node(did, 'document', a['path'], sha256=a['sha256'])
                        edge(digest([c['id'], pid]), c['id'], pid, 'ANCHORED_IN', basis)
                        edge(digest([pid, did]), pid, did, 'CAPTURED_FROM', 'provenance')
                if truncated: break
        # Collapse repeated passage/document links without discarding claim identities.
        edges = list({e['id']: e for e in edges}.values())
        return {'layer': layer, 'scope': scope, 'nodes': list(nodes.values()), 'edges': edges,
                'truncated': truncated, 'notice': NOTICE}
