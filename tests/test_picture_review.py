import shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from picture_review import parse_output,measure_picture
class PictureTests(unittest.TestCase):
    def test_missing_end_duration(self):
        row='[Parsed_showinfo_1 @ x] n: 0 pts: 0 pts_time:0 duration:0 duration_time:0'
        with self.assertRaisesRegex(ValueError,'last frame duration'):parse_output(row)
        self.assertEqual(parse_output(row,90)['coverage']['end_ms'],90)
    def test_mismatch_and_size_limits(self):
        row='[Parsed_showinfo_1 @ x] n: 0 pts: 0 pts_time:0 duration:1 duration_time:0.04'
        with self.assertRaisesRegex(ValueError,'differs'):parse_output(row,9000)
        with self.assertRaisesRegex(ValueError,'timeline'):parse_output('no decoder output',1000)
    def test_missing_optional_tool(self):
        with patch('picture_review.shutil.which',return_value=None),self.assertRaisesRegex(ValueError,'FFmpeg'):measure_picture('unused')

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requires FFmpeg')
class GeneratedPicture(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
    def make(self,flt=None,color=False):
        f=Path(self.t.name)/'synthetic.mp4'
        cmd=['ffmpeg','-y','-nostdin','-v','error','-f','lavfi','-i',('color=white' if color else 'testsrc2')+':size=128x96:rate=10:duration=3' if color else 'testsrc2=size=128x96:rate=10:duration=3']
        if flt:cmd+=['-vf',flt]
        subprocess.run(cmd+['-fps_mode','vfr','-c:v','mpeg4','-bf','0',str(f)],check=True)
        before=f.read_bytes();r=measure_picture(f);self.assertEqual(before,f.read_bytes());return r
    def test_dynamic(self):
        r=self.make();self.assertEqual(r['findings'],[]);self.assertEqual(r['coverage']['end_ms'],3000);self.assertEqual(r['coverage']['frames'],30)
    def test_single_frame(self):
        f=self.make("drawbox=color=black:t=fill:enable='eq(n,10)'")['findings']
        self.assertEqual([(i['code'],i['at_ms'],i['end_ms']) for i in f],[('black_interval',1000,1100)])
    def test_tail(self):
        f=self.make("drawbox=color=black:t=fill:enable='gte(n,20)'")['findings'][0]
        self.assertEqual((f['code'],f['at_ms'],f['end_ms']),('trailing_black',2000,3000));self.assertIn('Check ending',f['message'])
    def test_whole_black(self):
        f=self.make('drawbox=color=black:t=fill')['findings'];self.assertEqual([x['code'] for x in f],['all_black_picture'])
    def test_static_through_eof(self):
        f=self.make(color=True)['findings'];self.assertEqual([x['code'] for x in f],['frozen_picture']);self.assertEqual(f[0]['end_ms'],3000)
    def test_variable_frame_timing(self):
        r=self.make("drawbox=color=black:t=fill:enable='eq(n,12)',select='not(eq(n,13)+eq(n,14)+eq(n,15))'")
        f=r['findings'][0];self.assertEqual((f['at_ms'],f['end_ms']),(1200,1600));self.assertEqual(r['coverage']['frames'],27)
