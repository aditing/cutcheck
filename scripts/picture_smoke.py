"""Generated VP8 with one black frame and a black tail; validate in a real browser."""
import csv,io,json,os,subprocess,sys,tempfile,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from studio import make_server
from playwright.sync_api import sync_playwright
def wait_seek(p,goal):
    # Read the native element without executing string eval inside the CSP page.
    stop=time.monotonic()+8
    while time.monotonic()<stop:
        done=p.locator('#player').evaluate('(v,g)=>!v.seeking && Math.abs(v.currentTime-g)<.01',goal)
        if done:return
        time.sleep(.03)
    raise AssertionError('Browser did not finish the requested seek')
def main():
    srv=make_server();worker=threading.Thread(target=srv.serve_forever,daemon=True);worker.start()
    try:
        with tempfile.TemporaryDirectory() as temp,sync_playwright() as pw:
            v=Path(temp)/'newsroom-cut.webm'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=10:duration=3',
                            '-vf',"drawbox=color=black:t=fill:enable='eq(n,10)+gte(n,25)'",'-an','-c:v','libvpx','-b:v','350k',str(v)],check=True)
            raw=v.read_bytes()
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True)
            p=b.new_page(accept_downloads=True,viewport={'width':1280,'height':940});error=[];routes=[]
            p.on('pageerror',lambda e:error.append(str(e)));p.on('request',lambda q:routes.append(q.url))
            p.goto('http://'+srv.address+'/cutcheck')
            p.locator('#srt').set_input_files({'name':'example-news.srt','mimeType':'text/plain','buffer':b'1\n00:00:00,000 --> 00:00:02,000\nInvented-line-for-local-test\n'})
            p.locator('#video').set_input_files(v)
            p.get_by_text('Ready to review locally.',exact=True).wait_for()
            p.get_by_text('Original captions checked.',exact=False).wait_for()
            assert not any(q.endswith('/picture') for q in routes)
            p.locator('#options summary').click();p.locator('#picture').check()
            p.get_by_text('Check ending: 0.500s',exact=False).wait_for()
            p.get_by_text('Near-black picture for 0.100s',exact=False).wait_for()
            p.locator('#options summary').click()
            assert '00:00:00.000–00:00:03.000 (30 frames)' in p.locator('#mediaInfo').inner_text()
            target=p.get_by_role('button',name='Seek preview to 00:00:01.000')
            target.focus();p.keyboard.press('Enter')
            wait_seek(p,1)
            assert p.locator('#player').evaluate("v=>v.paused && v.videoWidth===320")
            # Seek slightly into a dynamic section for an honest screenshot of the local preview.
            p.locator('#player').evaluate("v=>{v.currentTime=.5}")
            wait_seek(p,.5)
            p.locator('#player').blur()
            if os.environ.get('PICTURE_PREVIEW'):p.screenshot(path=os.environ['PICTURE_PREVIEW'],full_page=True)
            target=p.get_by_role('button',name='Seek preview to 00:00:02.500');target.click()
            wait_seek(p,2.5)
            with p.expect_download() as d:p.locator('#saveCsv').click()
            assert d.value.suggested_filename=='cutcheck-checklist.csv'
            text=Path(d.value.path()).read_text();rows=list(csv.DictReader(io.StringIO(text)))
            tail=next(x for x in rows if x['code']=='trailing_black')
            assert tail['start_time']=='00:00:02.500' and tail['end_time']=='00:00:03.000' and tail['action']=='Check export ending'
            assert 'Invented-line' not in text and v.name not in text and '.srt' not in text
            with p.expect_download() as rep:p.locator('#saveReport').click()
            report=json.loads(Path(rep.value.path()).read_text());assert report['picture_check']['complete'] is True
            assert sum(q.endswith('/picture') for q in routes)==1 and v.read_bytes()==raw
            p.set_viewport_size({'width':390,'height':844});assert p.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            if os.environ.get('PICTURE_MOBILE'):p.screenshot(path=os.environ['PICTURE_MOBILE'],full_page=True)
            p.route('**/picture',lambda route:route.fulfill(status=400,content_type='application/json',body='{"error":"Fixture decoder unavailable."}'))
            p.locator('#video').set_input_files({'name':'second.webm','mimeType':'video/webm','buffer':raw})
            p.get_by_text('Picture check not completed:',exact=False).wait_for()
            assert 'picture scan ' not in p.locator('#mediaInfo').inner_text()
            # A broken media fixture exercises the native element's error path.
            p.locator('#video').set_input_files({'name':'invalid.mp4','mimeType':'video/mp4','buffer':b'Not video data'})
            p.get_by_text('This browser cannot play the selected export.',exact=False).wait_for()
            assert not error,error;b.close()
            print('PASS: generated playable VP8, no default picture scan, real full scan + span coverage, keyboard/mouse seek to 1.0 / 2.5s, metadata-only CSV/JSON, cached scan, missing scan not reported clean, bad media playback fallback, mobile fit, source unchanged.')
    finally:srv.shutdown();worker.join();srv.server_close()
if __name__=='__main__':main()
