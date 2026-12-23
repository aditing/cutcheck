"""Interactive QA for the 0.2.1 workspace. Generated media only."""
import base64,os,sys,subprocess,tempfile,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from studio import make_server
from playwright.sync_api import sync_playwright

def main():
    s=make_server();t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
    try:
        with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True)
            p=b.new_page(viewport={'width':1280,'height':960},reduced_motion='reduce');errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)));p.goto('http://'+s.address+'/cutcheck')
            if os.getenv('START_PREVIEW'):p.screenshot(path=os.environ['START_PREVIEW'],full_page=True)
            p.keyboard.press('Tab');assert p.locator('.skip').evaluate("e=>e===document.activeElement")
            vid=Path(td)/'podcast-excerpt.mp4'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=black:size=90x160:rate=10','-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','8','-c:v','mpeg4','-c:a','aac',str(vid)],check=True)
            def drag(zone,name,body,mime):
                encoded=base64.b64encode(body).decode('ascii')
                p.evaluate("""([zone,name,b64,mime])=>{const dt=new DataTransfer(),raw=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));dt.items.add(new File([raw],name,{type:mime}));const tile=document.getElementById(zone+'Drop');tile.dispatchEvent(new DragEvent('dragenter',{bubbles:true,cancelable:true,dataTransfer:dt}));if(!tile.classList.contains('drag'))throw Error('Missing active drop highlight');tile.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}));if(tile.classList.contains('drag'))throw Error('Sticky drop highlight');}""",[zone,name,encoded,mime])
            drag('video','captions.srt',b'not a video','text/plain')
            p.get_by_text('Drop one MP4, MOV, M4V, MKV or WebM video in this area.').wait_for()
            assert p.locator('#videoBadge').inner_text()=='Not added'
            drag('video',vid.name,vid.read_bytes(),'video/mp4')
            p.get_by_text('Video export checked.',exact=False).wait_for()
            assert p.locator('#videoDesc').inner_text()==vid.name
            drag('srt','wrong.bin',b'bad','application/octet-stream')
            p.get_by_text('Drop one UTF-8 .srt file in this area.').wait_for()
            assert p.locator('#srtBadge').inner_text()=='Not added'
            drag('srt','podcast-excerpt.srt',(ROOT/'examples'/'needs-review.srt').read_bytes(),'text/plain')
            p.get_by_text('Original captions checked.',exact=False).wait_for()
            assert p.locator('#srtDesc').inner_text()=='podcast-excerpt.srt'
            assert p.locator('#srtBadge').inner_text()=='Loaded' and p.locator('#videoBadge').inner_text()=='Inspected'
            assert p.locator('.stamp, .seek',has_text='00:00:02.800').count()>0
            with p.expect_download() as download:p.locator('#saveReport').click()
            report=Path(download.value.path()).read_text();assert 'podcast-excerpt' not in report and 'This cue exceeds' not in report
            p.get_by_role('button',name='Warnings',exact=True).click();assert p.locator('#issues .level:not(.warning)').count()==0 and p.locator('#issues .warning').count()>0
            p.get_by_role('button',name='Errors',exact=True).click();assert p.locator('#issues .warning').count()==0 and p.locator('#issues .level.error').count()>0
            p.get_by_role('button',name='All',exact=True).click()
            if os.getenv('DESKTOP_PREVIEW'):p.screenshot(path=os.environ['DESKTOP_PREVIEW'],full_page=True)
            p.set_viewport_size({'width':390,'height':844})
            if os.getenv('MOBILE_PREVIEW'):p.screenshot(path=os.environ['MOBILE_PREVIEW'],full_page=True)
            for w in (320,390,760,820,1280):
                p.set_viewport_size({'width':w,'height':844})
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),w
            p.locator('#options summary').click()
            pending=[];p.route('**/audio',lambda route:pending.append(route))
            p.locator('#audio').check()
            p.get_by_text('Scanning the audio mix for near-silence…').wait_for()
            assert p.locator('#busy').is_visible() and not p.locator('#busy').get_attribute('value')
            assert len(pending)==1;pending[0].continue_()
            p.get_by_text('Original captions checked.',exact=False).wait_for()
            assert p.locator('#busy').is_hidden() and 'audio signal scan complete' in p.locator('#mediaInfo').inner_text()
            p.locator('#clearVideo').click();p.get_by_text('Subtitle only',exact=False).wait_for()
            assert p.locator('#videoBadge').inner_text()=='Optional'
            p.locator('#clearSrt').click();p.get_by_text('Waiting for a subtitle track or video.').wait_for()
            assert p.locator('#clearRow').is_hidden() and p.locator('#issues').is_hidden()
            p.locator('#srt').set_input_files({'name':'latin1.srt','mimeType':'text/plain','buffer':b'\xff'})
            p.get_by_text('This subtitle file is not UTF-8.',exact=False).wait_for()
            assert p.locator('#srtBadge').inner_text()=='Needs attention'
            assert not errors,errors;b.close()
            print('PASS: keyboard skip, video-first state, both drop zones highlighted, actual MP4 and SRT drops, wrong-type rejections in both zones, file status, timestamped severity filters, privacy-safe report, 320/390/760/820/1280px fit, true audio busy/progress and completion, clear/reset, UTF-8 error.')
    finally:s.shutdown();s.server_close();t.join()
if __name__=='__main__':main()
