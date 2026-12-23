import {test} from 'node:test';
import assert from 'node:assert/strict';
import {auditLite, readVideoMetadata, cutcheckTools} from '../web/cutcheck-lite.js';

const cue = (id, times, body='OK') => [id, times, body].join('\n');
const A = '00:00:00,000 --> 00:00:01,000';
const B = '00:00:01,000 --> 00:00:03,000';
const vid = {width:1920, height:1080, durationMs:3000};
const codes = (report, code) => report.findings.filter(x => x.code === code).map(x => x.cue);

test('registry and valid BOM/CRLF SRT, adjacent boundaries match', () => {
  assert.equal(cutcheckTools[0].id, 'cutcheck');
  assert.equal(cutcheckTools[0].category, 'Editor');
  const input = '\ufeff' + [cue(1,A), cue(2,B)].join('\n\n').replaceAll('\n','\r\n');
  const report = auditLite(input, vid);
  assert.deepEqual(report.findings, []);
  assert.equal(report.captions.validTimeRanges, 2);
  assert.equal(report.media.durationMs, 3000);
});
test('rejects unsupported timestamps, missing block separators, empty and inverted ranges', () => {
  const input = [cue(1, '00:00:00,000 --> 00:60:01,000'), cue(2, A, 'missing separator\n3\n' + B + '\nmore'), cue(4,'00:00:00,000 --> 00:00:00,000'), cue(5,'00:00:02,000 --> 00:00:01,000')].join('\n\n');
  const r = auditLite(input);
  assert.deepEqual(codes(r,'invalid'), [1,2]); assert.deepEqual(codes(r,'end'), [3,4]);
  assert.equal(r.captions.validTimeRanges, 0);
});
test('flags nested, unordered, overrun and non-overlapping adjacent ranges correctly', () => {
  const input = [cue(9,'00:00:01,000 --> 00:00:04,000'),cue(10,A),cue(11,'00:00:02,000 --> 00:00:03,000'),cue(12,'00:00:03,000 --> 00:00:04,000')].join('\n\n');
  const r = auditLite(input,vid);
  assert.deepEqual(codes(r,'overlap'), [1,3,4]); assert.deepEqual(codes(r,'outside'), [1,4]); assert.deepEqual(codes(r,'order'),[2]);
});
test('unicode, formatting and switchable guides', () => {
  const input = [cue(1,A,'<i>💚💚</i>'),cue(2,B,'<i></i>')].join('\n\n');
  const r = auditLite(input, null, {charsPerSecond:2,charsPerLine:1});
  assert.deepEqual(codes(r,'pace'), []); assert.deepEqual(codes(r,'line'), [1]); assert.deepEqual(codes(r,'empty'), [2]);
  assert.deepEqual(codes(auditLite(input,null,{charsPerSecond:0,charsPerLine:0}),'line'), []);
  assert.deepEqual(codes(auditLite(cue(1,A,'Long phrase here'),null,{charsPerSecond:3}),'pace'), [1]);
});
test('JSON only contains allowed metadata, no source text, filename, path, URL or cue identifier', () => {
  const secret = 'private_transcript_secret';
  const r = auditLite(cue('99999', A, secret),{...vid, path:'/something-secret.mov', name:'secret_name', src:'blob:private'}, {charsPerSecond:1});
  assert.doesNotMatch(JSON.stringify(r), /private|something-secret|secret_name|99999/);
  assert.deepEqual(r.media, vid);
});
test('video-only is a useful result; reject no files, empty SRT, invalid media and massive inputs', () => {
  assert.equal(auditLite(null,vid).captions, null);
  assert.throws(() => auditLite(null), /Choose/);
  assert.throws(() => auditLite(' \r\n'), /empty/);
  assert.throws(() => auditLite(null,{...vid, durationMs:Infinity}), /dimensions/);
  assert.throws(() => auditLite('A'.repeat(2*1024*1024+1)), /2 MiB/);
  assert.throws(() => auditLite(Array(5001).fill('a').join('\n\n')), /5,000/);
  assert.throws(() => auditLite(cue(1,A), null, {charsPerLine: -1}), /whole-number/);
});
test('cancelled metadata reads are rejected before allocating DOM resources', async () => {
  const ctrl = new AbortController(); ctrl.abort();
  await assert.rejects(readVideoMetadata(new Blob(['invalid']),ctrl.signal), /cancelled/);
});
test('metadata success and error both unload media and release temporary URLs', async () => {
  const origDoc = globalThis.document;
  const revoke = URL.revokeObjectURL;
  const calls = [];
  URL.revokeObjectURL = url => {calls.push('revoke'); revoke(url);};
  let fail = false;
  globalThis.document = {createElement: () => ({
    videoWidth:1280, videoHeight:720, duration:3.5,
    set src(value) { assert.match(value,/^blob:/); queueMicrotask(()=>fail?this.onerror():this.onloadedmetadata()); },
    removeAttribute(key) { assert.equal(key,'src'); calls.push('remove'); }, load() {calls.push('load');}
  })};
  try {
    assert.deepEqual(await readVideoMetadata(new Blob(['a'])),{width:1280,height:720,durationMs:3500});
    fail = true;
    await assert.rejects(readVideoMetadata(new Blob(['b'])), /could not read/);
    assert.deepEqual(calls, ['remove','load','revoke','remove','load','revoke']);
  } finally {
    if (origDoc === undefined) delete globalThis.document; else globalThis.document = origDoc;
    URL.revokeObjectURL = revoke;
  }
});
