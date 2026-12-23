import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {matchesInput} from '../web/workspace-ux.js';
test('a single drop target recognizes expected type, extension and wildcard',()=>{
 assert.ok(matchesInput({name:'CLIP.MOV',type:''},'video/*,.mov'));
 assert.ok(matchesInput({name:'clip.webm',type:'video/webm'},'video/*,.mov'));
 assert.ok(matchesInput({name:'file',type:'image/png'},'image/jpeg,image/png'));
 assert.equal(matchesInput({name:'audio.mp3',type:'audio/mpeg'},'video/*,.mov'),false);
 assert.equal(matchesInput(null,'video/*'),false);
});
test('downloadable app and static site ship the same workspace enhancements',()=>{
 const source=readFileSync(new URL('../web/workspace-ux.js',import.meta.url));
 assert.deepEqual(readFileSync(new URL('../docs/workspace-ux.js',import.meta.url)),source);
 assert.match(readFileSync(new URL('../studio.py',import.meta.url),'utf8'),/for filename in \([^\n]*'workspace-ux.js'/);
});
