import test from 'node:test';
import assert from 'node:assert/strict';
import {parseSrt,srtToVtt,srtToTranscript,shiftSrt,framesToTimecode,timecodeToFrames,frameRates,captionTools} from '../web/caption-tools.js';

const src = '\ufeff7\r\n00:00:01,250 --> 00:00:02,750\r\n<i>नमस्ते</i> & 朋友\r\nSecond line\r\n\r\n9\r\n00:00:02,750 --> 00:00:04,000\r\n🎬 <3\r\n';

test('four independent catalogue tools', () => {
  assert.equal(captionTools.length,4);
  assert.equal(new Set(captionTools.map(t => t.id)).size,4);
  assert.ok(captionTools.every(t => t.title && t.description && typeof t.render === 'function'));
});
test('BOM, CRLF and Unicode to playable VTT', () => {
  assert.equal(srtToVtt(src),'WEBVTT\n\n00:00:01.250 --> 00:00:02.750\nनमस्ते &amp; 朋友\nSecond line\n\n00:00:02.750 --> 00:00:04.000\n🎬 &lt;3\n');
});
test('plain transcript retains Hindi and other Unicode and folds only intra-cue breaks', () => {
  assert.equal(srtToTranscript(src),'नमस्ते & 朋友 Second line\n🎬 <3\n');
});
test('preserves spoken HTML-looking text as literals in VTT', () => {
  assert.match(srtToVtt('00:00:00,000 --> 00:00:01,000\n<script>A --> B</script>'),/&lt;script&gt;A --&gt; B&lt;\/script&gt;/);
});
test('shift retains cue IDs, cue payload, relative spacing and duration', () => {
  const a = parseSrt(src), b = parseSrt(shiftSrt(src,'-1250'));
  assert.deepEqual(b,a.map(c => ({...c,start:c.start-1250,end:c.end-1250})));
  assert.equal(b[0].start,0);
  assert.equal(parseSrt(shiftSrt('00:00:00,000 --> 00:00:01,000\n  spaced  \n\n ',0))[0].text,'  spaced  ');
  assert.equal(parseSrt(shiftSrt(src,'+1000'))[1].end,5000);
});
test('reject offset crossing zero or maximum without partial output', () => {
  assert.throws(() => shiftSrt(src,-1251),/No cues were changed/);
  assert.throws(() => shiftSrt(src,359998749),/No cues were changed/);
});
test('shift rejects decimal, empty, exponent and unsafe integers', () => {
  for (const v of ['0.5','','1e3','99999999999999999999999']) assert.throws(() => shiftSrt(src,v),/whole number/);
});
test('prevents truncation on full blocks, bad time values, missing blank separator, and empty text', () => {
  for (const s of ['', '  \n ', '1\nnot a time\ntext', '1\n00:60:00,000 --> 00:61:00,000\nnope',
    '00:00:01,000 --> 00:00:00,000\nnegative duration',
    '00:00:00,000 --> 00:00:00,000\nzero duration',
    '00:00:00,000 --> 00:00:01,000\n\nloose text',
    '00:00:00,000 --> 00:00:01,000\nfirst\n2\n00:00:01,000 --> 00:00:02,000\nsecond',
    '00:00:00,000 --> 00:00:01,000\nmissing\u0000']) assert.throws(() => parseSrt(s));
});
test('accepts ordered overlaps, rejects out of order', () => {
  const a = '00:00:01,000 --> 00:00:03,000\nfirst', b = '00:00:02,000 --> 00:00:04,000\nsecond';
  assert.equal(parseSrt(a+'\n \t\n'+b)[1].start,2000);
  assert.throws(() => parseSrt(b+'\n\n'+a),/ordered/);
});
test('preserves optional cue numbering and boundary timestamp across hours', () => {
  assert.equal(shiftSrt('00:59:59,998 --> 00:59:59,999\nhi',2),'01:00:00,000 --> 01:00:00,001\nhi\n');
});
test('size and cue caps also apply to pasted text', () => {
  assert.throws(() => parseSrt('🗓'.repeat(524289)),/2 MiB/);
  assert.throws(() => parseSrt(('00:00:00,000 --> 00:00:01,000\nx\n\n').repeat(10001)),/10,000/);
});
test('non-drop fractional timeline separates timecode from wall time', () => {
  assert.deepEqual(timecodeToFrames('01:00:00:00','29.97'),{timecode:'01:00:00:00',frames:108000,elapsedSeconds:3603.6});
  assert.equal(framesToTimecode(24,'23.976').elapsedSeconds,1.001);
});
test('boundary frames round trip at all exposed rates', () => {
  for (const [r,[num,den]] of Object.entries(frameRates)) {
    const n = Math.round(num/den);
    for (const f of [0,1,n-1,n,240,n*360000-1]) assert.equal(timecodeToFrames(framesToTimecode(f,r).timecode,r).frames,f);
    assert.throws(() => framesToTimecode(n*360000,r));
    assert.throws(() => timecodeToFrames('00:00:01:'+n,r));
  }
});
test('rejects drop frame, nonsense seconds, unknown fps, negative and noninteger frames', () => {
  for (const t of ['00:01:00;02','01:60:01:00','01:01:60:00','1:1:1:0']) assert.throws(() => timecodeToFrames(t,'29.97'));
  for (const n of [-1, 1.4, '22.1', '', '3e4']) assert.throws(() => framesToTimecode(n,'30'));
  assert.throws(() => framesToTimecode(5,'toString'));
});
