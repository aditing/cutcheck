"""Point at a separately served copy of the site. Synthetic fixtures only.
python toolkit_acceptance.py http://127.0.0.1:8000/ [--engine chromium|webkit|firefox] [--executable PATH]
Requires Python, Playwright's Python bindings and matching installed browser.
"""
import argparse, base64, io, json, struct, zlib
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

p=argparse.ArgumentParser(); p.add_argument('url'); p.add_argument('--engine', choices=('chromium','webkit','firefox'),default='chromium'); p.add_argument('--executable'); p.add_argument('--shots', type=Path); o=p.parse_args()
def packet(tag, body):
    return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body)&0xffffffff)
png=b'\x89PNG\r\n\x1a\n'+packet(b'IHDR',struct.pack('>IIBBBBB',10,8,8,2,0,0,0))+packet(b'IDAT',zlib.compress((b'\x00'+(b'\xff\x00\x00'*5+b'\x00\xff\x00'*5))*8))+packet(b'IEND',b'')
srt=b'1\n00:00:00,100 --> 00:00:02,100\nSynthetic caption.\n'
source={'name':'synthetic.png','mimeType':'image/png','buffer':png}; captions={'name':'synthetic.srt','mimeType':'application/x-subrip','buffer':srt}
ids='cutcheck image-convert image-resize image-compress image-crop image-rotate image-clean image-inspect image-palette srt-to-vtt srt-transcript shift-subtitles srt-excerpt frame-timecode color-code image-base64 pdf-unlock'.split()
# Image encoding can be slow on CPU-only CI runners.
expect.set_options(timeout=30000)
with sync_playwright() as runner:
    browser=getattr(runner,o.engine).launch(headless=True, **({'executable_path':o.executable} if o.executable else {}))
    ctx=browser.new_context(accept_downloads=True,viewport={'width':1280,'height':800})
    page=ctx.new_page(); page.set_default_timeout(8000); net=[]; errors=[]
    page.on('pageerror',lambda error:errors.append(str(error))); page.on('request',lambda req:net.append((req.method,req.url)))
    page.goto(o.url, wait_until='networkidle'); page.locator('.tool-card').first.wait_for()
    expect(page.locator('.tool-card')).to_have_count(17)
    assert set(page.locator('.tool-card').evaluate_all("(aa) => aa.map(a => a.hash.slice(1))"))==set(ids)
    split=urlsplit(page.url); allowed=(split.scheme,split.netloc)
    def external(u):
        loc=urlsplit(u); return loc.scheme in ('http','https') and (loc.scheme,loc.netloc)!=allowed
    assert not any(external(u) for _,u in net),net
    # File-processing operations must not make HTTP(s) requests, even to same origin.
    startup=list(net); net.clear()
    def go(i):
        page.locator('.tool-card[href="#'+i+'"]').click(); expect(page.locator('#workspace')).to_be_visible(); expect(page.locator('#toolContent form')).to_be_visible()
    def back():
        page.locator('#back').click(); expect(page.locator('#home')).to_be_visible()
    def fit():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), 'Horizontal overflow: '+page.url
    def dl(loc):
        with page.expect_download() as d: loc.click()
        x=d.value; assert x.failure() is None,x.failure(); return Path(x.path()).read_bytes()
    for width in (1280,390,320):
        page.set_viewport_size({'width':width,'height':800}); fit()
        if o.shots: o.shots.mkdir(parents=True,exist_ok=True);page.evaluate('scrollTo(0,0)');page.screenshot(path=str(o.shots/f'home-{width}.png'))
        for i in ids: go(i); fit(); back()
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#search').fill('zzzz'); expect(page.locator('#noResults')).to_be_visible();page.locator('#reset').click()
    page.get_by_role('button',name='Captions',exact=True).click(); expect(page.locator('.tool-card')).to_have_count(4)
    page.get_by_role('button',name='All',exact=True).click();expect(page.locator('.tool-card')).to_have_count(17)
    print('PASS: all 17 routes, visible forms, search/clear/categories, overflow checks at 1280/390/320 px.')
    for op in ('convert','resize','compress','crop','rotate','clean','inspect','palette'):
        go('image-'+op)
        file=page.locator('input[type=file]'); file.set_input_files(source);run=page.locator('button[type=submit]');expect(run).to_be_enabled()
        if op=='resize': page.get_by_label('Width (px)',exact=True).fill('5')
        if op=='crop': page.get_by_label('Crop width (px)').fill('3');page.get_by_label('Crop height (px)').fill('2')
        run.click(); link=page.locator('.result a[download]');expect(link).to_be_visible();buf=dl(link)
        if op in ('convert','compress'): assert buf.startswith(b'\xff\xd8') and buf.endswith(b'\xff\xd9'),op
        elif op in ('resize','rotate','clean','crop'):
            assert buf[:8]==png[:8] and struct.unpack('>II',buf[16:24])=={'resize':(5,4),'rotate':(8,10),'clean':(10,8),'crop':(3,2)}[op],op
        elif op=='inspect': assert b'10' in buf and b'8 px' in buf and b'PNG' in buf,buf
        elif op=='palette': assert b'#FF0000' in buf and b'#00FF00' in buf,buf
        file.set_input_files({'name':'invalid.png','mimeType':'image/png','buffer':b'not an image'})
        expect(run).to_be_disabled();expect(link).to_have_count(0);back()
    print('PASS: 8 image utilities, synthetic valid/corrupt selections, stale download removed, real downloaded sizes/content.')
    for i,needle in [('srt-to-vtt',b'WEBVTT'),('srt-transcript',b'Synthetic caption.'),('shift-subtitles',b'00:00:00,600')]:
        go(i);page.locator('input[type=file]').set_input_files(captions);run=page.locator('button[type=submit]');expect(run).to_be_enabled();run.click();save=page.get_by_role('button',name='Download');buf=dl(save);assert needle in buf,buf;page.locator('textarea').fill('invalid');expect(save).to_be_disabled();run.click();expect(save).to_be_disabled();back()
    go('srt-excerpt')
    page.locator('input[type=file]').set_input_files(captions)
    page.get_by_label('Source IN').fill('00:00:01.000');page.get_by_label('Source OUT').fill('00:00:02.000')
    page.get_by_role('button',name='Preview excerpt').click()
    expect(page.get_by_text('Kept: 1 · Boundary-trimmed: 1 · Excluded: 0.')).to_be_visible()
    save=page.get_by_role('button',name='Download .srt')
    assert dl(save)==b'1\n00:00:00,000 --> 00:00:01,000\nSynthetic caption.\n'
    page.get_by_label('Source OUT').fill('00:00:00.000');expect(save).to_be_disabled()
    page.get_by_role('button',name='Preview excerpt').click();expect(save).to_be_disabled();back()
    go('cutcheck');page.locator('input[type=file]').first.set_input_files(captions);page.get_by_role('button',name='Run preflight').click();save=page.get_by_role('button',name='Download report');raw=dl(save);report=json.loads(raw);assert report['captions']['validTimeRanges']==1 and not report['findings'] and b'Synthetic caption' not in raw and b'synthetic.srt' not in raw
    page.locator('.skip').focus();page.keyboard.press('Enter');assert page.url.endswith('#cutcheck');expect(save).to_be_enabled()
    page.locator('input[type=file]').first.set_input_files({'name':'bad.srt','mimeType':'text/plain','buffer':b''});expect(save).to_be_disabled();back()
    go('frame-timecode');page.get_by_role('button',name='Calculate').click();expect(page.locator('pre.result')).to_contain_text('00:00:10:00');back()
    go('color-code');page.get_by_label('HEX code').fill('#abc');page.get_by_role('button',name='Convert color').click();expect(page.locator('.result')).to_contain_text('#AABBCC');page.get_by_label('HEX code').fill('bad data');expect(page.get_by_role('button',name='Copy result')).to_be_disabled();back()
    go('image-base64');page.locator('input[type=file]').set_input_files(source);page.get_by_role('button',name='Convert to Base64').click();txt=dl(page.get_by_role('button',name='Download text'));assert base64.b64decode(txt.partition(b',')[2])==png;back()
    print('PASS: SRT/VTT/shift/transcript, redacted report, skip preserves selection, color, timecode, Base64 round-trip.')
    # Exercise the quick-start path without a real file, as a first-time editor would.
    for i in ids:
        go(i)
        if i not in ('color-code','frame-timecode','pdf-unlock'):
            demo=page.locator('.sample-button');demo.focus();page.keyboard.press('Enter');expect(demo).to_be_hidden();expect(page.locator('input[type=file]').first).to_be_focused()
            run=page.locator('button[type=submit]');expect(run).to_be_enabled();run.click()
            if i.startswith('image-') and i!='image-base64': expect(page.locator('.result a[download]')).to_be_visible()
            elif i=='cutcheck': expect(page.get_by_role('button',name='Download report')).to_be_enabled()
            else: expect(page.get_by_role('button',name='Download')).to_be_enabled()
        back()
        assert page.locator(':focus').get_attribute('href')=='#'+i
    page.locator('#search').fill('remove gps');expect(page.locator('.tool-card')).to_have_count(1);expect(page.locator('.tool-card')).to_contain_text('Metadata cleaner')
    page.locator('#search').fill('')
    go('image-crop');page.locator('.sample-button').click();outline=page.locator('.crop-box');expect(outline).to_be_visible()
    page.get_by_label('Crop width (px)').fill('240')
    assert outline.evaluate("e=>e.style.width")=='50%'
    page.get_by_label('Left edge (px)').fill('300');expect(outline).to_be_hidden()
    assert page.locator('input[type=file]').evaluate("e=>e.files[0].name")=='cutcheck-landscape.png'
    field=page.locator('.file-drop')
    def drop(file_name,mime,body):
        field.evaluate('''(e,[name,mime,text])=>{const dt=new DataTransfer();dt.items.add(new File([text],name,{type:mime}));
          e.dispatchEvent(new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:dt}));
          if(!e.classList.contains('over'))throw Error('No drop indication');
          e.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}));
          if(e.classList.contains('over'))throw Error('Drop indication left active');}''',[file_name,mime,body])
    drop('wrong.srt','text/plain','not a photo');expect(page.locator('.quick-status')).to_contain_text('selection has not changed')
    assert page.locator('input[type=file]').evaluate("e=>e.files[0].name")=='cutcheck-landscape.png'
    back();go('srt-transcript');field=page.locator('.file-drop');drop('drop.srt','text/plain',srt.decode())
    page.get_by_role('button',name='Extract transcript').click();expect(page.locator('pre.result')).to_contain_text('Synthetic caption.')
    if o.engine=='chromium':
        ctx.grant_permissions(['clipboard-read','clipboard-write'])
        page.get_by_role('button',name='Copy transcript').click()
        assert 'Synthetic caption.' in page.evaluate("navigator.clipboard.readText()")
        page.locator('textarea').fill('different input');expect(page.get_by_role('button',name='Copy transcript')).to_be_disabled()
        back();go('frame-timecode');page.get_by_role('button',name='Calculate').click();page.get_by_role('button',name='Copy result').click();assert page.evaluate("navigator.clipboard.readText()")=='00:00:10:00'
        back();go('color-code');page.get_by_label('HEX code').fill('#123abc');page.get_by_role('button',name='Convert color').click();page.get_by_role('button',name='Copy result').click();assert page.evaluate("navigator.clipboard.readText()")=='rgb(18, 58, 188)'
        page.evaluate("() => { window.copyOriginal=navigator.clipboard.writeText.bind(navigator.clipboard);navigator.clipboard.writeText=()=>new Promise((_, reject)=>window.failCopy=reject) }")
        page.get_by_role('button',name='Copy result').click();page.get_by_label('HEX code').fill('#fff');page.evaluate("() => { window.failCopy(new Error('denied')) }");expect(page.locator('.result')).to_contain_text('Select Convert color to update the result.');page.evaluate("() => { navigator.clipboard.writeText=window.copyOriginal }")
        back();go('image-base64');page.locator('.sample-button').click();page.get_by_role('button',name='Convert to Base64').click();page.get_by_role('button',name='Copy data URL').click();assert page.evaluate("navigator.clipboard.readText()").startswith('data:image/png;base64,')
    back()
    print('PASS: 14 generated examples, all 17 return-focus routes, multiword alias search, crop frame, drop recovery and clipboard workflows.')
    assert not errors,errors
    assert not [(m,u) for m,u in net if urlsplit(u).scheme in ('http','https')],net
    print('PASS: no runtime page errors or HTTP(S) requests during tool use; startup requests all same-origin. Browser '+browser.version)
    ctx.close();browser.close()
