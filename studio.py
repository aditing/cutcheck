#!/usr/bin/env python3
"""Serve the CutCheck UI on an ephemeral IPv4 loopback port (no internet)."""
import argparse, json, os, secrets, tempfile, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from cutcheck import probe_media, inspect_media
from clipmap import analyze
from audio_review import measure
from picture_review import measure_picture

ROOT=Path(__file__).resolve().parent
MAX_MEDIA=256*1024*1024
PICTURE_SLOT=threading.BoundedSemaphore(1)
FILES={'/':('web/hub.html','text/html; charset=utf-8'),'/cutcheck':('web/index.html','text/html; charset=utf-8'),'/app.js':('web/app.js','application/javascript; charset=utf-8'),'/style.css':('web/style.css','text/css; charset=utf-8'),'/hub.css':('web/hub.css','text/css; charset=utf-8')}
FILES['/vendor/qpdf/qpdf.wasm']=('web/vendor/qpdf/qpdf.wasm','application/wasm')
for filename in ('pdf-tools.js','pdf-worker.js','vendor/qpdf/qpdf.mjs','workspace-ux.js','hub.js','image-tools.js','caption-tools.js','cutcheck-lite.js','utility-tools.js'):
    FILES['/'+filename]=('web/'+filename,'application/javascript; charset=utf-8')

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def setup(self):
        super().setup()
        self.connection.settimeout(45)

    def reply(self,status,data,typ='application/json; charset=utf-8'):
        body=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        # Only the PDF worker, never a page, needs WebAssembly compilation.
        wasm=" 'wasm-unsafe-eval'" if self.path=='/pdf-worker.js' and status==200 else ''
        self.send_header('Content-Security-Policy',f"default-src 'none'; worker-src 'self'; script-src 'self'{wasm}; style-src 'self'; connect-src 'self'; img-src 'self' blob: data:; media-src blob:; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError): pass

    def valid_host(self):
        return self.headers.get('Host','')==self.server.address

    def do_GET(self):
        if not self.valid_host():return self.reply(403,{'error':'Open the local address printed in Terminal.'})
        if self.path not in FILES:return self.reply(404,{'error':'Not found.'})
        rel,typ=FILES[self.path]
        body=(ROOT/rel).read_bytes()
        if self.path=='/cutcheck':body=body.replace(b'__SESSION_TOKEN__',self.server.token.encode())
        self.reply(200,body,typ)

    def do_POST(self):
        if (not self.valid_host() or self.headers.get('Origin','')!='http://'+self.server.address or
            not secrets.compare_digest(self.headers.get('X-CutCheck',''),self.server.token)):
            return self.reply(403,{'error':'Reopen CutCheck from Terminal.'})
        if self.path not in ('/audit','/probe','/audio','/picture'):return self.reply(404,{'error':'Not found.'})
        limit=MAX_MEDIA if self.path in ('/probe','/audio','/picture') else 5*1024*1024
        try: n=int(self.headers.get('Content-Length',''))
        except ValueError: return self.reply(411,{'error':'Missing request length.'})
        if not 0<n<=limit:return self.reply(413,{'error':'File exceeds the interface limit or is empty. Use CLI for larger videos.'})
        try:
            if self.path=='/audit':
                if self.headers.get_content_type()!='application/json':
                    return self.reply(415,{'error':'Invalid input type.'})
                return self.reply(200,analyze(json.loads(self.rfile.read(n).decode('utf-8'))))
            if self.headers.get_content_type()!='application/octet-stream':
                return self.reply(415,{'error':'Expected a video file.'})
            # Close the staged file before FFmpeg reopens it (including on Windows).
            with tempfile.TemporaryDirectory(prefix='cutcheck-') as tmp:
                local=Path(tmp)/'export.media'
                with local.open('xb') as f:
                    left=n
                    while left:
                        chunk=self.rfile.read(min(left,1024*1024))
                        if not chunk:raise ValueError('Incomplete transfer. Please try again.')
                        f.write(chunk);left-=len(chunk)
                if self.path=='/picture':
                    if not PICTURE_SLOT.acquire(blocking=False):raise ValueError('Another picture scan is running. Retry after it finishes.')
                    try:result=measure_picture(local)
                    finally:PICTURE_SLOT.release()
                elif self.path=='/audio':result=measure(local)
                else:result=inspect_media(probe_media(local),SimpleNamespace(portrait=False,web_compat=False),lambda *x:None)
            return self.reply(200,result)
        except (ValueError,OSError,TimeoutError,TypeError,OverflowError) as exc:
            return self.reply(400,{'error':str(exc)[:280]})

def make_server():
    s=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    s.address='127.0.0.1:'+str(s.server_port)
    s.token=secrets.token_hex(20)
    return s

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--no-browser',action='store_true');o=p.parse_args()
    s=make_server()
    url='http://'+s.address
    print('CutCheck is running privately on this computer: '+url+'\nPress Ctrl+C to stop.',flush=True)
    if not o.no_browser:webbrowser.open(url)
    try:s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
if __name__=='__main__':main()
