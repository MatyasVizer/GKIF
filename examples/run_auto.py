"""Demonstrate the Markdown-only path; no reviewed overlay or upstream manifest."""
import argparse,json
from pathlib import Path
from contextlib import closing
from gkif.index import build
from gkif.engine import Engine
from gkif.audit import append

def main():
    p=argparse.ArgumentParser();p.add_argument('--state',default='.gkif-auto-v02');a=p.parse_args()
    r=build(Path(__file__).parent/'kb',a.state)
    with closing(Engine(a.state)) as e:
        args={'query':'Investigate INC-10001 settlement timeout'};run=e.assist(**args);append(e.state,e.snapshot,'assist',args,run,'ok')
        print(json.dumps({'index':r,'run':run,'quality':e.quality(),'replay':e.replay(run['run_id'])},indent=2))
        assert run['status']=='NAVIGATION_ONLY' and e.replay(run['run_id'])['replay_matches']
if __name__=='__main__':main()
