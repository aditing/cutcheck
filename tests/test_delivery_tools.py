import unittest
from clipmap import analyze, caption_exports
from cutcheck import inspect_media
from types import SimpleNamespace

MEDIA=dict(duration_ms=3000,width=1920,height=1080,rotation_deg=90,
           sample_aspect_ratio='1:1',orientation='portrait',video_codec='h264',
           audio_codec='aac',audio_tracks=1,display_width=1080,display_height=1920,
           avg_fps=29.970030,audio_sample_rate=48000,audio_channels=2)
SRT='1\n00:00:00,000 --> 00:00:02,000\n<i>नमस्ते & hello</i>\nA < B\nthird\n'

class DeliveryToolsTests(unittest.TestCase):
    def test_video_only_does_not_claim_caption_check(self):
        r=analyze({'srt':None,'media':MEDIA})
        self.assertFalse(r['caption_checked']);self.assertEqual(r['valid_cues'],0)
        self.assertNotIn('empty_srt',[f['code'] for f in r['findings']])
        self.assertEqual(r['errors'],0);self.assertIsNone(r['caption_exports'])
    def test_no_inputs_and_clip_without_srt_fail(self):
        for p in ({'srt':None},{'media':MEDIA,'mode':'rebase'}):
            with self.assertRaises(ValueError):analyze(p)
    def test_delivery_profile_and_fractional_frame_rate(self):
        r=analyze({'media':MEDIA,'delivery_profile':'vertical_1080','delivery_fps':'29.97'})
        self.assertEqual(r['warnings'],0)
        r=analyze({'media':MEDIA,'delivery_profile':'horizontal_1080','delivery_fps':'30'})
        self.assertEqual({f['code'] for f in r['findings']},{'delivery_dimensions','delivery_fps'})
    def test_unknown_metadata(self):
        m=dict(MEDIA,display_width=None,display_height=None,avg_fps=None)
        r=analyze({'media':m,'delivery_profile':'vertical_1080','delivery_fps':'30'})
        self.assertEqual({f['code'] for f in r['findings']},{'delivery_dimensions_unknown','delivery_fps_unknown'})
    def test_delivery_input_validation(self):
        for p in ({'delivery_profile':'bogus'},{'delivery_fps':['30']},{'media':dict(MEDIA,avg_fps=float('nan'))}):
            with self.assertRaises(ValueError):analyze(dict({'srt':SRT,'media':MEDIA},**p))
    def test_rotated_metadata(self):
        p={'streams':[{'codec_type':'video','width':1920,'height':1080,'codec_name':'h264',
                       'sample_aspect_ratio':'1:1','side_data_list':[{'rotation':-90}],
                       'duration':'3','avg_frame_rate':'30000/1001'},
                      {'codec_type':'audio','codec_name':'aac','sample_rate':'48000','channels':2}]}
        m=inspect_media(p,SimpleNamespace(portrait=False,web_compat=False),lambda *a:None)
        self.assertEqual((m['display_width'],m['display_height']),(1080,1920))
        self.assertAlmostEqual(m['avg_fps'],30000/1001,places=5)
        self.assertEqual((m['audio_sample_rate'],m['audio_channels']),(48000,2))
    def test_line_limits_not_enabled_by_default(self):
        r=analyze({'srt':SRT})
        self.assertFalse({'too_many_lines','long_caption_line'} & {f['code'] for f in r['findings']})
        r=analyze({'srt':SRT,'max_lines':2,'max_line_chars':5})
        self.assertTrue({'too_many_lines','long_caption_line'} <= {f['code'] for f in r['findings']})
    def test_vtt_transcript_unicode_escaped_and_plain_text(self):
        r=analyze({'srt':SRT,'export_captions':True})
        v=r['caption_exports']['vtt']
        self.assertTrue(v.startswith('WEBVTT\n\n00:00:00.000 --> 00:00:02.000'))
        self.assertIn('नमस्ते &amp; hello\nA &lt; B',v)
        self.assertIn('नमस्ते & hello\nA < B',r['caption_exports']['transcript'])
        self.assertNotIn('<i>',v)
    def test_invalid_srt_no_export(self):
        self.assertIsNone(analyze({'srt':'bad','export_captions':True})['caption_exports'])
        self.assertIsNone(analyze({'srt':SRT})['caption_exports'])
        self.assertIsNone(caption_exports('00:00:00,000 --> 00:00:01,000\nx\n00:00:01,000 --> 00:00:02,000\ny'))
    def test_clip_conversion_is_relative(self):
        r=analyze({'srt':SRT,'mode':'rebase','inpoint':1000,'duration':1000,'export_captions':True})
        self.assertIn('00:00:00.000 --> 00:00:01.000',r['caption_exports']['vtt'])
    def test_video_only_signal_ranges_are_advisory(self):
        r=analyze({'media':MEDIA,'sound':{'ranges':[[0,2000]]}})
        a=next(f for f in r['findings'] if f['code']=='quiet_audio')
        self.assertEqual((a['level'],a['at_ms'],a['end_ms']),('warning',0,2000))
        self.assertFalse(r['caption_checked'])
