import http.client,json,threading,unittest
from pathlib import Path
from unittest.mock import patch
from studio import make_server

class LoopbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server()
        cls.t=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.t.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.t.join();cls.server.server_close()
    def req(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        try:
            c.request(method,path,body,headers or {})
            r=c.getresponse();return r.status,r.read()
        finally:c.close()
    def test_home(self):
        st,b=self.req('GET','/')
        self.assertEqual(st,200);self.assertIn(b'Find your next tool',b)
        st,b=self.req('GET','/cutcheck')
        self.assertEqual(st,200);self.assertIn(b'Source files',b)
        self.assertIn(self.server.token.encode(),b)
        for path in ('/hub.js','/image-tools.js','/caption-tools.js','/cutcheck-lite.js','/utility-tools.js','/hub.css','/pdf-tools.js','/pdf-worker.js','/vendor/qpdf/qpdf.mjs','/vendor/qpdf/qpdf.wasm'):
            self.assertEqual(self.req('GET',path)[0],200)
    def test_audit(self):
        h={'Origin':'http://'+self.server.address,'X-CutCheck':self.server.token,'Content-Type':'application/json'}
        st,b=self.req('POST','/audit',json.dumps({'srt':'00:00:00,000 --> 00:00:01,000\nx'}),h)
        self.assertEqual(st,200);self.assertEqual(json.loads(b)['valid_cues'],1)
    def test_invalid_json(self):
        h={'Origin':'http://'+self.server.address,'X-CutCheck':self.server.token,'Content-Type':'application/json'}
        self.assertEqual(self.req('POST','/audit',b'[',h)[0],400)
    def test_foreign_origin_rejected(self):
        self.assertEqual(self.req('POST','/audit',b'{}',{'Origin':'https://example.org'})[0],403)
    def test_unknown_route(self):
        self.assertEqual(self.req('GET','/unlisted.txt')[0],404)

    def _stage_check(self, fails):
        seen=[]
        def read_synthetic(path):
            path=Path(path);seen.append(path);self.assertEqual(path.read_bytes(),b'synthetic-media')
            if fails:raise ValueError('Unreadable fixture')
            return {'ranges':[]}
        heads={'Origin':'http://'+self.server.address,'X-CutCheck':self.server.token,
               'Content-Type':'application/octet-stream'}
        with patch('studio.measure',side_effect=read_synthetic):
            status,_=self.req('POST','/audio',b'synthetic-media',heads)
        self.assertEqual(status,400 if fails else 200)
        self.assertEqual(len(seen),1)
        self.assertFalse(seen[0].exists());self.assertFalse(seen[0].parent.exists())
    def test_local_stage_removed_after_review(self):
        self._stage_check(False)
    def test_local_stage_removed_after_decoder_error(self):
        self._stage_check(True)
