"""Optional QA smoke test. Requires Playwright, local Chromium, and FFmpeg."""
import json,os,shutil,subprocess,sys,tempfile,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio import make_server
from playwright.sync_api import sync_playwright

def main():
    srv=make_server();worker=threading.Thread(target=srv.serve_forever,daemon=True);worker.start()
    try:
        with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True)
            pg=b.new_page(accept_downloads=True,viewport={'width':390,'height':844});errs=[]
            pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.goto('http://'+srv.address+'/cutcheck');t=time.monotonic()
            pg.get_by_role('button',name='Try a synthetic example').click()
            pg.get_by_text('Original captions checked.',exact=False).wait_for()
            pg.get_by_role('button',name='Preview new SRT').click()
            pg.get_by_text('1 kept and rebased · 2 trimmed at a boundary · 0 outside the clip.').wait_for()
            assert pg.locator('#saveSrt').is_enabled()
            if os.environ.get('CUTCHECK_PREVIEW'):
                pg.set_viewport_size({'width':1024,'height':1100})
                pg.screenshot(path=os.environ['CUTCHECK_PREVIEW'],full_page=True)
                pg.set_viewport_size({'width':390,'height':844})
            with pg.expect_download() as srt:
                pg.get_by_role('button',name='Download clip captions').click()
            assert srt.value.suggested_filename=='example.clip.srt'
            saved=Path(srt.value.path()).read_text()
            assert '00:00:00,000 --> 00:00:01,500' in saved and 'है।' in saved
            with pg.expect_download() as report:pg.locator('#saveReport').click()
            meta=json.loads(Path(report.value.path()).read_text())
            assert meta['errors']==0 and 'output' not in meta and 'This starts' not in str(meta)
            demo_seconds=round(time.monotonic()-t,2)
            pg.locator('#inpoint').fill('00:00:00:24');pg.locator('#preview').click()
            pg.locator('#status').filter(has_text='Use whole milliseconds').wait_for()
            assert pg.locator('#map').is_hidden()
            assert pg.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            pg.reload();source=ROOT/'examples'/'clean.srt';fingerprint=source.read_bytes()
            media=Path(td)/'synthetic.mp4'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=gray:size=90x160:rate=10','-t','8','-c:v','mpeg4',str(media)],check=True)
            t=time.monotonic();pg.locator('#srt').set_input_files(str(source));pg.locator('#video').set_input_files(str(media))
            pg.get_by_text('Export: 90×160 coded',exact=False).wait_for()
            assert 'no audio' in pg.locator('#mediaInfo').text_content()
            assert 'No audio track' in pg.locator('#issues').text_content()
            assert '00:00:08.000' in pg.locator('#mediaInfo').text_content()
            t2=round(time.monotonic()-t,2)
            pg.locator('#options summary').click()
            pg.locator('#audio').check()
            pg.get_by_text('Optional signal check unavailable:',exact=False).wait_for()
            assert pg.locator('#saveReport').is_visible()
            media2=Path(td)/'silent.mp4'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(media),'-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','8','-c:v','copy','-c:a','aac',str(media2)],check=True)
            pg.locator('#video').set_input_files(str(media2))
            pg.get_by_text('near-silence overlaps speech-like text',exact=False).wait_for()
            assert 'audio signal scan complete' in pg.locator('#mediaInfo').text_content()
            pg.locator('#clip summary').first.click();pg.locator('#inpoint').fill('0');pg.locator('#preview').click()
            pg.get_by_text('3 kept and rebased · 0 trimmed at a boundary · 0 outside the clip.').wait_for()
            assert source.read_bytes()==fingerprint
            pg.set_viewport_size({'width':1280,'height':840})
            assert pg.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert not errs,errs
            b.close()
            print(f'PASS: demo/reference clip mapping, two downloads, report privacy, invalid input, mobile/desktop layout, two-file real export audit, optional silence warning, missing-audio fallback, measured-duration rebase and unchanged SRT. Synthetic demo + two downloads: {demo_seconds}s; real two-file audit: {t2}s.')
    finally:srv.shutdown();worker.join();srv.server_close()

if __name__=='__main__':main()
