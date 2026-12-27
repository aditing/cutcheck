import test from 'node:test';
import assert from 'node:assert/strict';
import {excerptSrt,parseSrt} from '../web/caption-tools.js';
const cues='7\r\n00:00:01,000 --> 00:00:04,000\r\n<i>हाय</i>\r\nthere\r\n\r\n12\r\n00:00:07,000 --> 00:00:09,000\r\nEnd.\r\n';
test('clips both boundaries, preserves gaps and words, renumbers and reports',()=>{
  const x=excerptSrt(cues,'00:00:02.500','00:00:08,500');
  assert.deepEqual([x.kept,x.trimmed,x.excluded],[2,2,0]);
  assert.deepEqual(parseSrt(x.srt),[{id:'1',start:0,end:1500,text:'<i>हाय</i>\nthere'},{id:'2',start:4500,end:6000,text:'End.'}]);
});
test('preserves opening silence and counts exact edges as outside',()=>{
  const x=excerptSrt(cues,'00:00:04.000','00:00:10.000');
  assert.deepEqual([x.kept,x.trimmed,x.excluded],[1,0,1]);assert.equal(parseSrt(x.srt)[0].start,3000);
  assert.throws(()=>excerptSrt(cues,'00:00:04.000','00:00:07.000'),/No captions/);
});
test('fails closed for bad, reversed or empty source intervals',()=>{
  for(const t of ['00:00:00:12','NaN','00:60:00.000','100:00:00.000']) assert.throws(()=>excerptSrt(cues,t,'00:00:10.000'),/Source IN/);
  for(const t of ['00:00:03.000','00:00:02.999'])assert.throws(()=>excerptSrt(cues,'00:00:03.000',t),/later/);
});
test('rejects overlap inside the excerpt and malformed SRT',()=>{
  const overlap=cues.replace('00:00:07,000','00:00:03,500');
  assert.throws(()=>excerptSrt(overlap,'00:00:00.000','00:00:08.000'),/overlap/);
  assert.equal(excerptSrt(overlap,'00:00:05.000','00:00:08.000').kept,1);
  assert.throws(()=>excerptSrt('garbage','00:00:00.000','00:00:08.000'),/Block/);
});
