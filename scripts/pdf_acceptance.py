"""End-to-end local PDF acceptance. Requires Playwright, Chromium and PyMuPDF.
python scripts/pdf_acceptance.py http://127.0.0.1:8879/ /usr/bin/chromium
No real documents, keys, or credentials are used.
"""
from pathlib import Path
from sys import argv
from urllib.parse import urlsplit
from tempfile import TemporaryDirectory
import fitz
from playwright.sync_api import sync_playwright, expect
from hashlib import sha256

def fixture(enc, perm=-4, sig=False):
    with fitz.open() as doc:
        for n in range(2):
            page=doc.new_page(); page.insert_text((64,64),f'Test page {n+1}: local text')
        doc.set_metadata({'author':'CutCheck QA'})
        if sig:
            w=fitz.Widget();w.field_type=fitz.PDF_WIDGET_TYPE_SIGNATURE
            w.field_name='Approval';w.rect=fitz.Rect(100,100,240,140);page.add_widget(w)
        return doc.tobytes(encryption=enc,permissions=perm,owner_pw='qa-owner',user_pw='qa-opening')
def src(body):
    return {'name':'private-fixture.pdf','mimeType':'application/pdf','buffer':body}
with sync_playwright() as pw, TemporaryDirectory() as tmp:
    b=pw.chromium.launch(executable_path=argv[2],args=['--no-sandbox'])
    ctx=b.new_context(accept_downloads=True,viewport={'width':390,'height':844})
    page=ctx.new_page();page.goto(argv[1]);page.locator('.tool-card[href="#pdf-unlock"]').click()
    asset_names={'pdf-worker.js','qpdf.mjs','qpdf.wasm'}
    received=[]; rejected=[]; consoles=[]
    ctx.on('console',lambda msg:consoles.append(msg.text))
    def monitor(route):
        req=route.request;u=urlsplit(req.url)
        if (u.netloc!=urlsplit(argv[1]).netloc or req.method!='GET' or req.post_data is not None or u.query or u.path.split('/')[-1] not in asset_names):
            rejected.append((req.method,req.url));route.abort()
        else:
            received.append(u.path);route.continue_()
    ctx.route('**/*',monitor)
    file=page.locator('input[type=file]');password=page.get_by_label('PDF password')
    run=page.get_by_role('button',name='Create unlocked copy');status=page.locator('.result');link=status.locator('a[download]')
    def submit(blob,p):
        file.set_input_files(src(blob));password.fill(p);run.click()
    for width in (320,390,1280):
        page.set_viewport_size({'width':width,'height':800})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    expect(run).to_be_disabled()
    blob=fixture(fitz.PDF_ENCRYPT_AES_256);original=sha256(blob).hexdigest()
    # Drag and drop follows the same path as the picker without uploading.
    page.locator('.file-drop').evaluate('''(el,bytes)=>{const dt=new DataTransfer();dt.items.add(new File([Uint8Array.from(bytes)],'test.pdf',{type:'application/pdf'}));el.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}));}''',list(blob))
    assert file.evaluate("e=>e.files[0].name")=='test.pdf'
    submit(blob,'wrong');expect(status).to_contain_text('did not open',timeout=20000);expect(link).to_have_count(0)
    for enc,perm,p in [(fitz.PDF_ENCRYPT_RC4_128,-4,'qa-opening'),(fitz.PDF_ENCRYPT_AES_256,-4,'qa-opening'),(fitz.PDF_ENCRYPT_AES_128,-4,'qa-opening'),(fitz.PDF_ENCRYPT_AES_256,fitz.PDF_PERM_PRINT,'qa-owner')]:
        submit(fixture(enc,perm),p);expect(link).to_be_visible(timeout=20000)
        with page.expect_download() as capture:link.click()
        dl=capture.value;assert dl.suggested_filename=='private-fixture-unlocked.pdf'
        path=Path(tmp)/'output.pdf';dl.save_as(path)
        with fitz.open(path) as out:
            assert not out.needs_pass and out.xref_get_key(-1,'Encrypt')[0]=='null'
            assert out.page_count==2 and out.metadata['author']=='CutCheck QA'
            assert all(f'Test page {i+1}: local text' in page_.get_text() for i,page_ in enumerate(out))
        assert not password.input_value()
    submit(fixture(fitz.PDF_ENCRYPT_AES_256,fitz.PDF_PERM_PRINT),'qa-opening')
    expect(status).to_contain_text('owner (permissions) password');expect(link).to_have_count(0)
    submit(fixture(fitz.PDF_ENCRYPT_AES_128,sig=True),'qa-opening');expect(status).to_contain_text('signature field');expect(link).to_have_count(0)
    submit(fixture(fitz.PDF_ENCRYPT_NONE),'any');expect(status).to_contain_text('already opens')
    submit(b'%PDF-1.4\ninvalid','any');expect(status).to_contain_text('damaged')
    submit(b'not PDF','any');expect(status).to_contain_text('damaged')
    page.get_by_role('button',name='Clear').click();expect(run).to_be_disabled();assert not password.input_value()
    assert sha256(blob).hexdigest()==original and not rejected,rejected
    assert not any(any(secret in line for secret in ['qa-opening','qa-owner','private-fixture.pdf']) for line in consoles)
    assert {p.split('/')[-1] for p in received}==asset_names,received
    print('PASS: catalog, responsive layout, correct/wrong credentials, RC4-128/AES-128/256, owner-only restrictions, signature field refusal, clear/invalid/plain files, real downloads. PyMuPDF confirms unencrypted two-page selectable text and metadata. Only permitted static local engine requests; no console secrets.')
