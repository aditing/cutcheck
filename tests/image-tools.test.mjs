// Run: node --test tests/image-tools.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {imageTools, imageHeader, samplePalette} from '../web/image-tools.js';

const png=(w,h)=>{
  const b=Buffer.alloc(24);Buffer.from('89504e470d0a1a0a0000000d49484452','hex').copy(b);
  b.writeUInt32BE(w,16);b.writeUInt32BE(h,20);return b;
};
test('8 distinct tools satisfy the hub contract',()=>{
  assert.equal(imageTools.length,8);assert.equal(new Set(imageTools.map(t=>t.id)).size,8);
  for(const t of imageTools){assert.equal(t.category,'Image');assert.ok(t.title && t.description && typeof t.render==='function');}
});
test('PNG and baseline/progressive JPEG headers',()=>{
  assert.deepEqual(imageHeader(png(1920,1080)),{kind:'png',w:1920,h:1080});
  for(const marker of ['c0','c2']){
    const b=Buffer.from('ffd8ffe000040000ff'+marker+'000b0800f0014001011100','hex');
    assert.deepEqual(imageHeader(b),{kind:'jpeg',w:320,h:240});
  }
});
test('WebP VP8, VP8L and extended dimension headers',()=>{
  for(const type of ['VP8 ','VP8L','VP8X']){
    const b=Buffer.alloc(30);b.write('RIFF');b.write('WEBP'+type,8);
    if(type==='VP8 '){b.writeUIntBE(0x9d012a,23,3);b.writeUInt16LE(321,26);b.writeUInt16LE(123,28);}
    if(type==='VP8L'){b[20]=47;b.writeUInt32LE(320+(122<<14),21);}
    if(type==='VP8X'){b.writeUIntLE(320,24,3);b.writeUIntLE(122,27,3);}
    assert.deepEqual(imageHeader(b),{kind:'webp',w:321,h:123});
  }
});
test('rejects SVG/spoofed files, truncated headers and excessive decoded sizes',()=>{
  for(const b of [Buffer.from('<svg/>'),Buffer.from([255,216,255]),png(0,1),png(20000,100),png(8000,6000)])assert.throws(()=>imageHeader(b));
});
test('samples visible colors in frequency order; ignores transparent pixels',()=>{
  const rgba=[255,0,0,255, 0,0,255,255, 252,4,0,255, 0,240,0,0];
  assert.deepEqual(samplePalette(rgba,4),['#FE0200','#0000FF']);
  assert.deepEqual(samplePalette(rgba,1),['#FE0200']);
  assert.deepEqual(samplePalette([245,30,40,0],3),[]);
});
