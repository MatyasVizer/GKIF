import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from .common import Invalid, digest, read_json
from .audit import append, verify
from .engine import Engine
from .index import build
from .mcp import BY_NAME, dispatch, serve, validate


def main():
    p=argparse.ArgumentParser(description='GKIF: local governed Markdown investigation POC')
    sub=p.add_subparsers(dest='command',required=True)
    i=sub.add_parser('index');i.add_argument('--kb',required=True);i.add_argument('--state',default='.gkif');i.add_argument('--overlay');i.add_argument('--manifest')
    for name in ['serve','call']:
        s=sub.add_parser(name);s.add_argument('--state',default='.gkif');s.add_argument('--snapshot')
        if name=='call':
            s.add_argument('tool',choices=sorted(BY_NAME));s.add_argument('--args',default='{}',help='JSON object; @file reads from a local JSON file')
    c=sub.add_parser('config');c.add_argument('--state',default='.gkif');c.add_argument('--snapshot');c.add_argument('--format',choices=['native','legacy'],default='native')
    v=sub.add_parser('audit');v.add_argument('--state',default='.gkif')
    u=sub.add_parser('studio');u.add_argument('--state',default='.gkif');u.add_argument('--kb');u.add_argument('--overlay');u.add_argument('--manifest');u.add_argument('--port',type=int,default=8765);u.add_argument('--no-browser',action='store_true')
    r=sub.add_parser('review-export');r.add_argument('--state',default='.gkif');r.add_argument('--snapshot');r.add_argument('--base',required=True);r.add_argument('--plan',required=True);r.add_argument('--output',required=True)
    w=sub.add_parser('workbench',help='Open adaptive Studio; --kb mounts a Markdown folder without changing it')
    w.add_argument('--kb');w.add_argument('--state');w.add_argument('--model');w.add_argument('--port',type=int,default=8765)
    w.add_argument('--ollama-port',type=int,default=11434);w.add_argument('--no-browser',action='store_true')
    d=sub.add_parser('doctor',help='Check stdlib/FTS5 and the installed loopback Ollama runtime');d.add_argument('--ollama-port',type=int,default=11434)
    l=sub.add_parser('learn',help='Propose a schema and preview graph with an installed local model; never approve')
    l.add_argument('--state',default='.gkif');l.add_argument('--model',required=True);l.add_argument('--mode',choices=['full','extract'],default='full')
    l.add_argument('--schema-id');l.add_argument('--max-passages',type=int,default=100);l.add_argument('--discovery-passages',type=int,default=24);l.add_argument('--ollama-port',type=int,default=11434)
    for label in ('governance-status','governance-audit','schemas','conjectures','learning-jobs'):
        z=sub.add_parser(label);z.add_argument('--state',default='.gkif')
    for label in ('schema-stage','extraction-stage'):
        z=sub.add_parser(label);z.add_argument('--state',default='.gkif');z.add_argument('--input',required=True);z.add_argument('--snapshot')
        if label=='extraction-stage':z.add_argument('--schema-id',required=True)
    for label in ('schema-review','claim-review'):
        z=sub.add_parser(label);z.add_argument('--state',default='.gkif');z.add_argument('--id',required=True)
        z.add_argument('--revision',type=int,required=True);z.add_argument('--reviewer',required=True);z.add_argument('--reason',required=True)
        z.add_argument('--decision',choices=['accept','reject','retire'] if label=='schema-review' else ['accept','reject','withdraw'],required=True)
        if label=='claim-review':
            z.add_argument('--subject-id');z.add_argument('--object-id');z.add_argument('--valid-from');z.add_argument('--valid-to')
    z=sub.add_parser('publish');z.add_argument('--state',default='.gkif');z.add_argument('--reviewer',required=True);z.add_argument('--expected-snapshot')
    z=sub.add_parser('investigate-reviewed');z.add_argument('--state',default='.gkif');z.add_argument('--contract',required=True);z.add_argument('--seed',required=True);z.add_argument('--as-of');z.add_argument('--limit',type=int,default=500)
    z=sub.add_parser('replay-reviewed');z.add_argument('--state',default='.gkif');z.add_argument('--run-id',required=True)
    z=sub.add_parser('evaluate');z.add_argument('--gold',required=True);z.add_argument('--predictions',required=True)
    z=sub.add_parser('claim-revise');z.add_argument('--state',default='.gkif');z.add_argument('--id',required=True);z.add_argument('--revision',type=int,required=True);z.add_argument('--reviewer',required=True);z.add_argument('--reason',required=True)
    a=p.parse_args()
    try:
        if a.command=='evaluate':
            from .evaluation import score
            print(json.dumps(score(read_json(a.gold),read_json(a.predictions)),indent=2,ensure_ascii=False));return 0
        if a.command=='workbench':
            from .workbench import serve_workbench
            state=a.state or (str(Path.home()/'.gkif'/digest(str(Path(a.kb).resolve()))[:16]) if a.kb else '.gkif')
            print(f'GKIF state: {Path(state).resolve()}',file=sys.stderr)
            serve_workbench(state,a.kb,a.port,not a.no_browser,a.model,a.ollama_port);return 0
        if a.command=='doctor':
            from .local_model import OllamaClient
            with sqlite3.connect(':memory:') as db:
                db.execute('CREATE VIRTUAL TABLE check_fts USING fts5(body)')
            out={'python':sys.version,'sqlite':sqlite3.sqlite_version,'fts5':True,'ollama':OllamaClient(port=a.ollama_port).doctor()}
            print(json.dumps(out,indent=2,ensure_ascii=False));return 0 if out['ollama'].get('ok') else 2
        if a.command=='learn':
            from .learning import run_learning
            out=run_learning(a.state,a.model,a.mode,a.schema_id,a.max_passages,a.discovery_passages,a.ollama_port)
            print(json.dumps(out,indent=2,ensure_ascii=False));return 0 if out.get('status') in ('completed','complete') else 2
        managed={'governance-status','governance-audit','schemas','conjectures','learning-jobs','schema-stage','extraction-stage',
                 'schema-review','claim-review','claim-revise','publish','investigate-reviewed','replay-reviewed'}
        if a.command in managed:
            from .governance import Governance
            with closing(Governance(a.state)) as g:
                if a.command=='governance-status':out=g.status()
                elif a.command=='governance-audit':out=g.audit()
                elif a.command=='schemas':out=g.schemas()
                elif a.command=='conjectures':out=g.candidates()
                elif a.command=='learning-jobs':
                    from .learning import jobs
                    out=jobs(a.state)
                elif a.command in ('schema-stage','extraction-stage'):
                    snapshot=a.snapshot or g.status()['snapshot']
                    extra={'schema_id':a.schema_id} if a.command=='extraction-stage' else {}
                    out=getattr(g,'stage_schema' if a.command=='schema-stage' else 'stage_extraction')(
                        payload=read_json(a.input),snapshot=snapshot,provenance={'producer':'local CLI import'},**extra)
                elif a.command=='schema-review':out=g.review_schema(a.id,a.revision,a.reviewer,a.decision,a.reason)
                elif a.command=='claim-review':out=g.review_candidate(a.id,a.revision,a.reviewer,a.decision,a.reason,a.subject_id,a.object_id,a.valid_from,a.valid_to)
                elif a.command=='claim-revise':out=g.revise_candidate(a.id,a.revision,a.reviewer,a.reason)
                elif a.command=='publish':out=g.publish(a.reviewer,a.expected_snapshot)
                elif a.command=='investigate-reviewed':out=g.investigate(a.contract,a.seed,a.as_of,a.limit)
                elif a.command=='replay-reviewed':out=g.replay(a.run_id)
                print(json.dumps(out,indent=2,ensure_ascii=False));return 0
        if a.command=='config':
            args=[str(Path(__file__).resolve().parents[1]/'gkif_server.py'),'serve','--state',str(Path(a.state).resolve())]
            if a.snapshot: args+=['--snapshot',a.snapshot]
            entry={'type':'stdio','command':sys.executable,'args':args}
            if a.format=='native': entry['tools']=['*']
            print(json.dumps({('mcpServers' if a.format=='native' else 'servers'):{'gkif':entry}},indent=2));return 0
        if a.command=='audit':
            out=verify(a.state);print(json.dumps(out,indent=2));return 0 if out['valid'] else 2
        if a.command=='review-export':
            from .review import export_overlay
            from .common import atomic_json
            if Path(a.output).exists():raise Invalid('Output exists; choose a new overlay path')
            with closing(Engine(a.state,a.snapshot)) as e:
                result=export_overlay(e,read_json(a.base),read_json(a.plan));atomic_json(a.output,result);print('New overlay written. Inspect it before explicitly re-indexing.')
            return 0
        if a.command=='studio':
            from .studio import serve_studio
            serve_studio(a.state,a.kb,a.overlay,a.manifest,a.port,not a.no_browser);return 0
        if a.command=='index':
            from .studio import progress_writer
            out=build(a.kb,a.state,a.overlay,a.manifest,progress=progress_writer(a.state))
            print(json.dumps(out,indent=2,ensure_ascii=False));return 2 if out['critical_issues'] else 0
        if a.command=='serve':
            serve(a.state,a.snapshot);return 0
        args=json.loads(Path(a.args[1:]).read_text(encoding='utf-8') if a.args.startswith('@') else a.args)
        validate(args,BY_NAME[a.tool]['inputSchema'])
        with closing(Engine(a.state,a.snapshot)) as e:
            out=dispatch(e,a.tool,args)
            append(e.state,e.snapshot,a.tool,args,out,'ok')
            print(json.dumps(out,indent=2,ensure_ascii=False))
        return 0
    except (Invalid,OSError,sqlite3.Error,ValueError,KeyError,TypeError) as e:
        print(f'GKIF: {e}',file=sys.stderr);return 2


if __name__=='__main__':
    sys.exit(main())
