import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cutcheck import inspect_media


class CLITest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name)/'clip.srt'

    def check(self, data, *args):
        self.file.write_bytes(data.encode() if isinstance(data,str) else data)
        return subprocess.run([sys.executable, str(ROOT/'cutcheck.py'), str(self.file), '--json', *args],
                              capture_output=True, text=True)

    def test_good(self):
        p = self.check((ROOT/'examples'/'clean.srt').read_bytes(), '--duration-ms', '8000', '--strict')
        self.assertEqual(p.returncode, 0, p.stderr+p.stdout)
        self.assertEqual(json.loads(p.stdout)['valid_cues'], 3)

    def test_problems(self):
        p = self.check((ROOT/'examples'/'needs-review.srt').read_bytes(), '--duration-ms', '8000')
        self.assertEqual(p.returncode, 1)
        codes = {f['code'] for f in json.loads(p.stdout)['findings']}
        self.assertTrue({'overlap','short_cue','reading_pace','past_video_end'} <= codes)

    def test_bad_timestamp(self):
        p = self.check('1\n00:99:00,000 --> tomorrow\nx')
        self.assertEqual(json.loads(p.stdout)['findings'][0]['code'], 'bad_timing')

    def test_empty(self):
        self.assertEqual(self.check('  ').returncode, 1)

    def test_negative_span(self):
        self.assertIn('bad_interval', self.check('00:00:03,000 --> 00:00:02,000\nx').stdout)

    def test_no_text(self):
        self.assertIn('empty_cue', self.check('00:00:03,000 --> 00:00:04,000\n<i></i>').stdout)

    def test_nested_overlap(self):
        p=self.check('1\n00:00:00,000 --> 00:00:05,000\na\n\n2\n00:00:01,000 --> 00:00:02,000\nb\n\n3\n00:00:03,000 --> 00:00:04,000\nc')
        self.assertEqual(sum(f['code']=='overlap' for f in json.loads(p.stdout)['findings']),2)

    def test_bom_crlf_multilingual(self):
        self.assertEqual(self.check('\ufeff1\r\n00:00:00,000 --> 00:00:02,000\r\nनमस्ते Hello\r\n').returncode,0)

    def test_warning_only_strict(self):
        s='00:00:00,000 --> 00:00:00,200\nHi'
        self.assertEqual(self.check(s).returncode,0)
        self.assertEqual(self.check(s,'--strict').returncode,1)

    def test_tail_tolerance(self):
        s='00:00:00,000 --> 00:00:01,010\nx'
        self.assertEqual(self.check(s,'--duration-ms','1000','--tail-tolerance-ms','10').returncode,0)

    def test_invalid_encoding(self):
        self.assertEqual(self.check(b'\xff\xfe\xfa').returncode,2)

    def test_bad_argument(self):
        self.assertEqual(self.check('','--max-cps','nan').returncode,2)

    def test_report_omits_caption_text(self):
        self.assertNotIn('private phrase',self.check('00:00:00,000 --> 00:00:00,010\nprivate phrase').stdout)

    def test_rotation(self):
        f=[]
        data={'streams':[{'codec_type':'video','width':1920,'height':1080,'codec_name':'h264',
              'side_data_list':[{'rotation':-90}],'duration':'1.23'},{'codec_type':'audio','codec_name':'aac'}]}
        m=inspect_media(data,argparse.Namespace(portrait=True,web_compat=True),lambda *a:f.append(a))
        self.assertEqual((m['orientation'],m['duration_ms'],f),('portrait',1230,[]))

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requires ffmpeg + ffprobe')
    def test_real_media(self):
        mp4=Path(self.tmp.name)/'synthetic.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=gray:size=90x160:rate=10',
                        '-t','1','-c:v','mpeg4',str(mp4)],check=True)
        p=self.check('00:00:00,000 --> 00:00:01,500\nSample', '--media',str(mp4),'--portrait','--web-compat')
        m=json.loads(p.stdout)
        self.assertEqual(p.returncode,1)
        self.assertEqual(m['media']['orientation'],'portrait')
        self.assertTrue({'past_video_end','no_audio','video_codec'}<={f['code'] for f in m['findings']})

if __name__=='__main__':
    unittest.main()
