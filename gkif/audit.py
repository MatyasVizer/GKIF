"""Local hash-linked tool-call ledger; no raw payloads. Not a WORM or SIEM substitute."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .common import canonical, digest


def append(state, snapshot, name, args, result, outcome):
    with sqlite3.connect(Path(state)/'audit.sqlite',timeout=10) as db:
        db.execute('CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, payload TEXT NOT NULL, hash TEXT NOT NULL)')
        db.execute('BEGIN IMMEDIATE')
        last=db.execute('SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        seq,prev=(last[0]+1,last[1]) if last else (1,'0'*64)
        event={'seq':seq,'previous':prev,'time_utc':datetime.now(timezone.utc).isoformat(),'snapshot':snapshot,'tool':name,'args_sha256':digest(args),'result_sha256':digest(result),'outcome':outcome}
        # Persist only non-content run correlation and status. Raw source text stays out of ledger.
        payload=result
        try:
            if isinstance(result,dict) and 'content' in result:payload=json.loads(result['content'][0]['text'])
            if isinstance(payload,dict):
                rid=payload.get('run_id')
                if isinstance(rid,str) and __import__('re').fullmatch('[a-f0-9]{64}',rid):event['run_id']=rid
                status=payload.get('status')
                if status in ('NAVIGATION_ONLY','INCONCLUSIVE','READY_FOR_HUMAN_REVIEW','STRUCTURALLY_VALID_FOR_HUMAN_REVIEW','REJECTED'):event['result_status']=status
        except (ValueError,TypeError,KeyError,IndexError):pass
        db.execute('INSERT INTO events VALUES (?,?,?)',(seq,canonical(event),digest(event)))


def verify(state):
    path=Path(state)/'audit.sqlite'
    if not path.exists(): return {'events':0,'valid':True,'notice':'No tool-call ledger exists yet.'}
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        prev='0'*64;n=0
        for seq,payload,h in db.execute('SELECT seq,payload,hash FROM events ORDER BY seq'):
            n+=1
            try:
                event=json.loads(payload)
                valid=isinstance(event,dict) and seq==n and event.get('seq')==n and event.get('previous')==prev and digest(event)==h
            except (ValueError,TypeError): valid=False
            if not valid:
                return {'events_checked':n,'valid':False,'first_invalid_sequence':seq}
            prev=h
        return {'events':n,'valid':True,'head':prev,'notice':'Local consistency only; deletion of suffix or replacement of entire ledger is not detectable without an independent checkpoint.'}
    finally: db.close()
