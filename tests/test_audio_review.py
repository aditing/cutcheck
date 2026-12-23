import shutil,subprocess,tempfile,unittest
from pathlib import Path
from audio_review import intervals, speech_like_intersections,measure

class AudioTests(unittest.TestCase):
    def test_eof(self):
        self.assertEqual(intervals('[silencedetect @ xx] silence_start: 1.2',4000),[[1200,4000]])
    def test_no_near_silence(self):
        self.assertEqual(intervals('ordinary ffmpeg log',1000),[])
    def test_partial_and_nonverbal(self):
        raw='00:00:00,000 --> 00:00:01,000\n[Music]\n\n00:00:01,000 --> 00:00:03,900\nमैं बोल रहा हूँ'
        self.assertEqual(speech_like_intersections(raw,[[0,3800]]),[(0,3800,[2])])
        self.assertEqual(speech_like_intersections(raw,[[5000,7000]]),[])
        self.assertEqual(speech_like_intersections(raw,[[3900,6100]]),[])
    @unittest.skipUnless(shutil.which('ffprobe') and shutil.which('ffmpeg'),'requires FFmpeg')
    def test_real_audio(self):
        with tempfile.TemporaryDirectory() as td:
            fn=Path(td)/'silent.mov'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','3','-c:a','pcm_s16le',str(fn)],check=True)
            r=measure(fn);self.assertEqual(r['ranges'],[[0,3000]])
    @unittest.skipUnless(shutil.which('ffprobe') and shutil.which('ffmpeg'),'requires FFmpeg')
    def test_channel_carrying_signal(self):
        with tempfile.TemporaryDirectory() as td:
            fn=Path(td)/'one-side.mov'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','aevalsrc=0|0.5*sin(440*2*PI*t):s=48000:d=3','-c:a','pcm_s16le',str(fn)],check=True)
            self.assertEqual(measure(fn)['ranges'],[])
