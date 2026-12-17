"""Offline browser render using captured real API responses. No loopback navigation."""
import argparse, json, sys, re, shutil
from pathlib import Path
from contextlib import closing
from playwright.sync_api import sync_playwright
from gkif.engine import Engine
from gkif.studio import graph, run_graph, run_list, detail
from gkif.audit import verify
parser=argparse.ArgumentParser(description='Offline browser render of reviewed synthetic demo. Requires Playwright and Chromium (development only).')
parser.add_argument('--state',default='.gkif-demo-v02')
parser.add_argument('--output',default='studio-renders')
parser.add_argument('--chromium',default=shutil.which('chromium'))
args=parser.parse_args()
root=Path(args.output);root.mkdir(parents=True,exist_ok=True)
state=Path(args.state)
with closing(Engine(state)) as e:
    runs=run_list(state);catalog={**e.catalog(),'status':e.status()};snap=e.snapshot
    fixture={'status':{'version':'0.2.0','current':{'snapshot':snap},'progress':{'stage':'published','documents':7,'predicates':e.meta['discovery']['predicates']},'building':False,'mount_enabled':True,'runs':runs,'audit':verify(state)},'catalog':catalog,'snapshots':[snap],'domain':graph(e,'domain'),'evidence':graph(e,'evidence'),'run':run_graph(e,runs[0]['id']),'quality':e.quality(),'proposals':e.proposals(), 'activity':[]}
    fixture['detail']={n['id']:detail(e,n['id']) for n in fixture['domain']['nodes'] if n['id'].startswith('doc:')}
    fixture['detail'].update({x['id']:detail(e,x['id']) for x in fixture['domain']['edges']})
assets=Path('gkif/static');html=(assets/'index.html').read_text();html=re.sub(r'<link rel="stylesheet"[^>]*>|<script defer[^>]*></script>','',html)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=args.chromium,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':920},device_scale_factor=1);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(html);page.add_style_tag(content=(assets/'style.css').read_text())
    page.evaluate('''(f)=>{window.fetch=async (path,options)=>{let [p,q]=path.split('?');let params=new URLSearchParams(q);let k=p.split('/').pop();let obj=k==='graph'?f[params.get('layer')]:k==='detail'?(f.detail[params.get('id')]||{id:params.get('id')}):f[k];return {ok:true,json:async()=>obj||{}}}}''',fixture)
    page.add_script_tag(content=(assets/'app.js').read_text())
    page.wait_for_function("document.getElementById('doc-count').textContent === '7'",timeout=15000)
    page.wait_for_timeout(4700);print('domain',page.locator('#visible-count').inner_text(),page.locator('#edge-count').inner_text());page.screenshot(path=str(root/'domain.png'))
    page.locator('button[data-layer="evidence"]').click();page.wait_for_timeout(4500);print('evidence',page.locator('#visible-count').inner_text());page.screenshot(path=str(root/'evidence.png'))
    page.locator('button[data-layer="investigation"]').click();page.wait_for_timeout(4500);print('investigation',page.locator('#run-status').inner_text(),page.locator('#visible-count').inner_text());page.screenshot(path=str(root/'investigation.png'));page.locator('#play').click();page.wait_for_timeout(1100);assert 'hop' in page.locator('#graph-notice').inner_text();page.locator('#quality').click();page.wait_for_timeout(250);assert 'Data quality' in page.locator('#inspect-title').inner_text()
    print('browser errors',errors);assert not errors; b.close()
