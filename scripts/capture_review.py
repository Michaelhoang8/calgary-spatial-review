"""Exercise real map interactions and retain automated visual evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--browser',default='msedge');parser.add_argument('--no-record',action='store_true');args=parser.parse_args()
screens=ROOT/'docs/screenshots';screens.mkdir(parents=True,exist_ok=True)
recordings=ROOT/'docs/recordings';recordings.mkdir(parents=True,exist_ok=True)
runtime=ROOT/'runtime';runtime.mkdir(exist_ok=True)
base='http://127.0.0.1:8798'
log=(runtime/'browser-server.log').open('w',encoding='utf-8')
server=subprocess.Popen([sys.executable,'-m','spatial_review.serve','--port','8798'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
try:
    for _ in range(80):
        try:
            with urllib.request.urlopen(base+'/web/',timeout=1) as response:
                if response.status==200:break
        except Exception:time.sleep(.1)
    else:raise RuntimeError('Preview failed to start')
    with sync_playwright() as p:
        browser=p.chromium.launch(**({'channel':args.browser} if args.browser!='chromium' else {}))
        options={'viewport':{'width':1440,'height':1000},'device_scale_factor':1,'reduced_motion':'reduce'}
        if not args.no_record:options.update(record_video_dir=str(runtime/'video'),record_video_size={'width':1440,'height':1000})
        context=browser.new_context(**options);page=context.new_page();errors=[];requests=[]
        page.on('pageerror',lambda error:errors.append(str(error)));page.on('request',lambda request:requests.append(request.url))
        page.goto(base+'/web/');page.locator('body[data-ready=true]').wait_for(timeout=30000)
        check('Accepted park cohort displayed','3,213' in page.locator('#source-date').inner_text())
        check('Map canvas renders',page.locator('.leaflet-overlay-pane canvas').count()>0)
        page.wait_for_timeout(1500);page.screenshot(path=str(screens/'city-overview.png'))
        page.locator('#search').fill('Bowness');page.locator('.park-row').filter(has_text='Bowness Park').first.click()
        check('Search selects exact park','BOWNESS PARK' in page.locator('#detail-title').inner_text().upper())
        page.locator('#details summary').click()
        check('Selected park has source lineage','row-' in page.locator('#source-id').inner_text())
        check('Selected park encoded in URL','park=' in page.url)
        page.wait_for_timeout(1600);page.screenshot(path=str(screens/'bowness-detail.png'))
        page.locator('#paths-layer').uncheck();check('Pathway layer control updates',not page.locator('#paths-layer').is_checked())
        page.locator('#paths-layer').check();page.locator('#natural-layer').uncheck();page.locator('#natural-layer').check()
        check('Natural-area layer toggles',page.locator('#natural-layer').is_checked())
        with page.expect_download() as download_info:page.locator('#export-park').click()
        download=download_info.value;destination=runtime/'exported-park.json';download.save_as(str(destination))
        exported=json.loads(destination.read_text());check('Actual downloaded record matches selected source',exported['source_row_id'] in page.locator('#source-id').inner_text())
        check('Downloaded record identifies measurement CRS',exported['measurement_crs']=='EPSG:32611')
        saved=page.url;page.reload();page.locator('body[data-ready=true]').wait_for();check('Selection survives URL reload','BOWNESS PARK' in page.locator('#detail-title').inner_text().upper())
        page.locator('#quality-tab').click();check('Quality dialog reports exclusions','13 invalid source geometries' in page.locator('#quality-content').inner_text())
        check('Union measurement explanation visible','503.8' in page.locator('#quality-content').inner_text());page.wait_for_timeout(1800);page.screenshot(path=str(screens/'source-quality.png'))
        page.keyboard.press('Escape');check('Keyboard Escape dismisses dialog',not page.locator('#quality-dialog').is_visible())
        page.locator('#search').fill('not-a-real-park-000');check('Empty search has clear result','No matching' in page.locator('#park-list').inner_text())
        page.locator('#search').fill('');page.locator('#cohort').select_option('natural');check('Natural overlap filter has646 records including tiny contacts','646 parks'==page.locator('#result-count').inner_text())
        page.locator('#reset-map').click();page.wait_for_timeout(1500);page.screenshot(path=str(screens/'natural-area-filter.png'))
        page.locator('#search').fill('SCE347');page.locator('.park-row').first.click()
        check('Tiny positive contact is distinguished from rounded zero','below the 0.001' in page.locator('#overlap-note').inner_text())
        page.wait_for_timeout(600);page.screenshot(path=str(screens/'subprecision-contact.png'))
        check('Desktop has no horizontal overflow',page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        for path in ['/.venv/pyvenv.cfg','/data/source-manifest.json']:
            response=page.request.get(base+path);check('Server denies '+path,response.status==404)
            response=page.request.head(base+path);check('Server denies HEAD '+path,response.status==404)
        check('No external runtime requests',all(url.startswith(base) or url.startswith('blob:') for url in requests))
        check('No desktop JavaScript errors',not errors)
        video=page.video
        context.close()
        mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,reduced_motion='reduce')
        page=mobile.new_page();page.goto(saved);page.locator('body[data-ready=true]').wait_for();page.wait_for_timeout(350)
        check('Mobile has no horizontal overflow',page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        page.screenshot(path=str(screens/'mobile-map.png'));page.locator('#show-details').click()
        check('Mobile park detail can open',not 'hidden' in page.locator('#details').get_attribute('class'));page.screenshot(path=str(screens/'mobile-detail.png'))
        mobile.close();browser.close()
        if video and not args.no_record:
            subprocess.run(['ffmpeg','-y','-i',video.path(),'-an','-c:v','libx264','-preset','fast','-crf','26','-pix_fmt','yuv420p','-movflags','+faststart',str(recordings/'walkthrough.mp4')],check=True,capture_output=True)
    evidence={'browser':args.browser,'checks_passed':len(checks),'checks':checks,'javascript_errors':errors,
              'screenshots':{file.name:hashlib.sha256(file.read_bytes()).hexdigest() for file in sorted(screens.glob('*.png'))},
              'recording_kind':'Actual automated browser interactions; not manual development footage'}
    (ROOT/'tests/browser-validation.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'checks_passed':len(checks),'screenshots':len(evidence['screenshots'])}))
finally:
    server.terminate();server.wait(timeout=10);log.close()
