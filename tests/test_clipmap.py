import unittest
from clipmap import rebase,analyze,time_value
S='1\n00:00:00,000 --> 00:00:01,000\nzero\n\n2\n00:00:01,000 --> 00:00:03,000\nहिंदी words\n\n3\n00:00:03,000 --> 00:00:04,000\nlast\n'

class MapTests(unittest.TestCase):
    def test_intersection(self):
        out,c,m=rebase(S,1500,1900)
        self.assertEqual(c,{'kept':0,'clipped':2,'excluded':1})
        self.assertIn('00:00:00,000 --> 00:00:01,500\nहिंदी words',out)
        self.assertIn('2\n00:00:01,500 --> 00:00:01,900',out)
        self.assertEqual(m[1]['source_cue'],2)
    def test_exact_bounds(self):
        out,c,_=rebase(S,1000,2000)
        self.assertEqual(c,{'kept':1,'clipped':0,'excluded':2})
        self.assertTrue(out.startswith('1\n'))
    def test_outside_all(self):
        out,c,_=rebase(S,8000,1000)
        self.assertEqual(out,'')
        self.assertEqual(c['excluded'],3)
    def test_malformed(self):
        for x in ['wrong','00:00:00,000 --> 00:00:00,000\nx',S+'00:00:04,000 --> 00:00:05,000\ny']:
            with self.subTest(x=x), self.assertRaises(ValueError):rebase(x,0,9000)
    def test_no_guess(self):
        for bad in ['','00:00:00:24',True,-10,'1.5']:
            with self.subTest(bad=bad),self.assertRaises(ValueError):rebase(S,bad,100)
    def test_bad_length(self):
        for x in [-3,0,'12s']:
            with self.subTest(x=x),self.assertRaises(ValueError):rebase(S,0,x)
    def test_measured(self):
        m={'duration_ms':2000,'width':90,'height':160,'orientation':'portrait','audio_tracks':1,'audio_codec':'aac','video_codec':'h264'}
        r=analyze({'srt':S,'inpoint':1000,'mode':'rebase','media':m})
        self.assertEqual(r['clip_length_ms'],2000)
        self.assertEqual(r['errors'],0)
    def test_nonzero_measured_precedence(self):
        m={'duration_ms':900,'width':90,'height':160,'orientation':'portrait','audio_tracks':1,'audio_codec':'aac','video_codec':'h264'}
        r=analyze({'srt':S,'inpoint':1000,'duration':1900,'mode':'rebase','media':m})
        self.assertTrue({'duration_mismatch','past_video_end'}<={f['code'] for f in r['findings']})
    def test_preserve_overlap(self):
        raw='00:00:01,000 --> 00:00:04,000\none\n\n00:00:02,000 --> 00:00:05,000\ntwo'
        r=analyze({'srt':raw,'inpoint':1000,'duration':4000,'mode':'rebase'})
        self.assertIn('overlap',{f['code'] for f in r['findings']})
        self.assertIn('00:00:01,000 --> 00:00:04,000',raw)
    def test_clipped_both_edges(self):
        s='00:00:00,000 --> 00:01:00,000\n<i>Preserve me</i>\nsecond line'
        o,c,_=rebase(s,12000,'00:00:02.350')
        self.assertEqual(c['clipped'],1)
        self.assertEqual(o,'1\n00:00:00,000 --> 00:00:02,350\n<i>Preserve me</i>\nsecond line\n')
    def test_no_empty_export(self):
        r=analyze({'srt':S,'inpoint':8000,'duration':100,'mode':'rebase'})
        self.assertIsNone(r['output'])
        self.assertEqual(r['errors'],1)
    def test_max_reading_speed(self):
        with self.assertRaises(ValueError):analyze({'srt':S,'max_cps':'inf'})
