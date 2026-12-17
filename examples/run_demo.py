"""One-command local smoke demonstration. Uses synthetic data only."""
import argparse
import json
from contextlib import closing
from pathlib import Path

from gkif.audit import append, verify
from gkif.common import read_json
from gkif.engine import Engine
from gkif.index import build


def main():
    p=argparse.ArgumentParser();p.add_argument('--state',default='.gkif-demo');a=p.parse_args()
    root=Path(__file__).resolve().parent
    index=build(root/'kb',a.state,root/'overlay.json',root/'manifest.json')
    with closing(Engine(a.state)) as e:
        def call(name,**args):
            value=getattr(e,name)(**args);append(e.state,e.snapshot,name,args,value,'ok');return value
        run=call('investigate',**read_json(root/'investigate.json'))
        evidence=[call('evidence',passage_id=id) for id in sorted({edge['passage_id'] for edge in run['edges']})]
        replay=call('replay',run_id=run['run_id'])
        report=call('submit',run_id=run['run_id'],findings=[{'edge_id':edge['id'],'quote':edge['quote']} for edge in run['edges']],hypotheses=['The recent change may be relevant. Root cause is not established.'])
        out={'index':index,'investigation':run,'evidence':evidence,'replay':replay,'report':report,'audit':verify(a.state)}
        print(json.dumps(out,indent=2,ensure_ascii=False))
        assert run['status']=='READY_FOR_HUMAN_REVIEW' and replay['replay_matches'] and report['status']=='STRUCTURALLY_VALID_FOR_HUMAN_REVIEW'

if __name__=='__main__':main()
