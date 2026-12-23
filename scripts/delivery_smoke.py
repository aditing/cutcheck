"""Optional real Chromium tests for video-only, delivery targets and caption exports."""
import json,os,subprocess,sys,tempfile,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio import make_server
from playwright.sync_api import sync_playwright

def main():
    srv=make_server();t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
    try:
        with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True)
            p=b.new_page(accept_downloads=True,viewport={'width':390,'height':844});errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)));p.goto('http://'+srv.address+'/cutcheck')
            media=Path(td)/'test.mp4'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=gray:size=90x160:rate=10','-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','3','-c:v','mpeg4','-c:a','aac',str(media)],check=True)
            original=media.read_bytes()
            p.locator('#video').set_input_files(str(media))
            p.get_by_text('Video export checked.',exact=False).wait_for()
            assert 'Captions not checked' in p.locator('#stats').inner_text()
            assert 'average 10.000 fps' in p.locator('#mediaInfo').inner_text()
            p.locator('#options summary').click()
            p.locator('#delivery').select_option('vertical_1080')
            p.get_by_text('selected target is 1080×1920',exact=False).wait_for()
            p.locator('#fps').select_option('30')
            p.get_by_text('selected target is 30 fps',exact=False).wait_for()
            p.locator('#audio').check()
            p.get_by_text('near-silence in the export',exact=False).wait_for()
            assert p.locator('#captionTools').is_hidden()
            with p.expect_download() as d:p.locator('#saveReport').click()
            report=json.loads(Path(d.value.path()).read_text())
            assert not report['caption_checked'] and 'caption_exports' not in report
            raw='1\n00:00:00,000 --> 00:00:02,500\n<i>नमस्ते & hello</i>\nsecond line\n'
            p.locator('#srt').set_input_files({'name':'synthetic.srt','mimeType':'text/plain','buffer':raw.encode()})
            p.get_by_text('Original captions checked.',exact=False).wait_for()
            p.locator('#maxlines').fill('1');p.locator('#maxlines').press('Tab')
            p.get_by_text('2 visible lines',exact=False).wait_for()
            p.locator('#linechars').fill('5');p.locator('#linechars').press('Tab')
            p.get_by_text('Longest line:',exact=False).wait_for()
            with p.expect_download() as d:p.locator('#saveVtt').click()
            vtt=Path(d.value.path()).read_text();assert 'WEBVTT' in vtt and 'नमस्ते &amp; hello' in vtt
            with p.expect_download() as d:p.locator('#saveText').click()
            assert 'नमस्ते & hello' in Path(d.value.path()).read_text()
            with p.expect_download() as d:p.locator('#saveReport').click()
            report=Path(d.value.path()).read_text();assert 'नमस्ते' not in report and 'caption_exports' not in report
            p.locator('#srt').set_input_files({'name':'broken.srt','mimeType':'text/plain','buffer':b'bad'})
            p.get_by_text('Review the errors before delivery.',exact=False).wait_for();assert p.locator('#captionTools').is_hidden()
            assert media.read_bytes()==original
            for w in (320,390,760,1280):
                p.set_viewport_size({'width':w,'height':844})
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
            assert not errors,errors
            b.close()
            print('PASS: video-only preflight, FPS/dimension warnings, signal-only review, line checks, VTT/TXT downloads, report privacy, malformed-input gating, responsive layout and unchanged media.')
    finally:srv.shutdown();t.join();srv.server_close()
if __name__=='__main__':main()
