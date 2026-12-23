import {test} from 'node:test';
import assert from 'node:assert/strict';
import {hexToRgb,rgbToHex,utilityTools} from '../web/utility-tools.js';
test('color conversions including shorthand',()=>{assert.deepEqual(hexToRgb('#f80'),[255,136,0]);assert.equal(rgbToHex([0,15,255]),'#000FFF');assert.deepEqual(hexToRgb('#000FFF'),[0,15,255]);});
test('invalid color values reject',()=>{for(const h of ['#1234','tomato','javascript:','##000000'])assert.throws(()=>hexToRgb(h));for(const v of [[-1,0,0],[1,2,999],[0,2,1.5],[1,2]])assert.throws(()=>rgbToHex(v));});
test('two local utility registrations',()=>assert.deepEqual(utilityTools.map(t=>t.id),['color-code','image-base64']));
