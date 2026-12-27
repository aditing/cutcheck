// Local, dependency-free caption and timecode tools.
import {copyAction} from './workspace-ux.js';
const MAX_BYTES = 2 * 1024 * 1024;
const MAX_CUES = 10000;
const MAX_MS = 360000000 - 1; // 99:59:59,999
const TIMING = /^(\d{2}:[0-5]\d:[0-5]\d,\d{3})[ \t]+-->[ \t]+(\d{2}:[0-5]\d:[0-5]\d,\d{3})$/;
function check(ok, message) { if (!ok) throw new Error(message); }
function stampMs(s) {
  const [hh, mm, ss, ms] = s.split(/[:,]/).map(Number);
  return ((hh * 60 + mm) * 60 + ss) * 1000 + ms;
}
function digits(n, width = 2) { return String(n).padStart(width, '0'); }
function stamp(n, separator = ',') {
  return digits(Math.floor(n / 3600000)) + ':' + digits(Math.floor(n / 60000) % 60)
    + ':' + digits(Math.floor(n / 1000) % 60) + separator + digits(n % 1000, 3);
}
export function parseSrt(raw) {
  check(typeof raw === 'string' && raw.length > 0 && raw.length <= MAX_BYTES, 'Enter SRT captions, up to 2 MiB.');
  check(new TextEncoder().encode(raw).length <= MAX_BYTES, 'Captions must fit within 2 MiB.');
  check(!/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/u.test(raw), 'The input contains unsupported control characters. Use a UTF-8 SRT file.');
  const normalized = raw.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').trimStart();
  // Remove trailing blank lines, not intentional spaces on the final caption.
  const lastBreak = normalized.indexOf('\n', normalized.trimEnd().length);
  const content = lastBreak < 0 ? normalized : normalized.slice(0, lastBreak);
  check(content, 'Enter at least one cue.');
  const blocks = content.split(/\n[ \t]*\n(?:[ \t]*\n)*/);
  check(blocks.length <= MAX_CUES, 'Use up to 10,000 cues per file.');
  let lastStart = -1;
  return blocks.map((block, index) => {
    const lines = block.split('\n');
    const number = index + 1;
    // IDs are optional; when present they are preserved during retiming.
    const id = /^\d+$/.test(lines[0].trim()) ? lines.shift().trim() : null;
    const t = TIMING.exec((lines.shift() || '').trim());
    check(t, 'Block ' + number + ': use HH:MM:SS,mmm --> HH:MM:SS,mmm on its own line.');
    const start = stampMs(t[1]), end = stampMs(t[2]);
    check(end > start, 'Block ' + number + ': the end must be after the start.');
    check(start >= lastStart, 'Block ' + number + ': captions must be ordered by start time. Overlap is allowed.');
    lastStart = start;
    check(lines.some(line => line.trim()), 'Block ' + number + ': caption text is missing.');
    // Reject likely malformed/merged timing lines but permit dialogue such as "A --> B".
    check(!lines.some(line => /^\s*(?:\d+:){1,2}\d+[^\n]*--?>/.test(line)),
      'Block ' + number + ': possible timing line inside caption text. Separate each cue with a blank line.');
    return {id, start, end, text: lines.join('\n')};
  });
}
const STYLE_TAGS = /<\/?(?:i|b|u)>/gi;
function plain(s) {
  const text = s.replace(STYLE_TAGS, '');
  check(text.trim(), 'A cue contains only styling tags. Add caption text before exporting.');
  return text;
}
function escapeVtt(s) {
  return s.replace(/&|<|>/g, token => ({'&':'&amp;', '<':'&lt;', '>':'&gt;'}[token]));
}
export function srtToVtt(raw) {
  return 'WEBVTT\n\n' + parseSrt(raw).map(c =>
    stamp(c.start, '.') + ' --> ' + stamp(c.end, '.') + '\n'
    + escapeVtt(plain(c.text))).join('\n\n') + '\n';
}
export function srtToTranscript(raw) {
  return parseSrt(raw).map(c => plain(c.text).split('\n').map(l => l.trim()).join(' ')).join('\n') + '\n';
}
export function shiftSrt(raw, offset) {
  const cues = parseSrt(raw);
  const value = String(offset).trim();
  check(/^[+-]?\d+$/.test(value) && Number.isSafeInteger(Number(value)), 'Enter a signed whole number of milliseconds.');
  const delta = Number(value);
  return cues.map((c, i) => {
    const start = c.start + delta, end = c.end + delta;
    check(start >= 0 && end <= MAX_MS, 'Cue ' + (i + 1) + ' would fall outside 00:00:00,000–99:59:59,999. Choose a smaller offset. No cues were changed.');
    return (c.id === null ? '' : c.id + '\n') + stamp(start) + ' --> ' + stamp(end) + '\n' + c.text;
  }).join('\n\n') + '\n';
}

// IN is inclusive and OUT exclusive. Keep intentional silent gaps; never infer word timing.
export function excerptSrt(raw, inTime, outTime) {
  function parseBound(value, name) {
    const v = String(value).trim();
    check(/^\d{2}:[0-5]\d:[0-5]\d[.,]\d{3}$/.test(v), name + ': enter HH:MM:SS.mmm (elapsed time, not frames).');
    return stampMs(v.replace('.', ','));
  }
  const from = parseBound(inTime, 'Source IN'), to = parseBound(outTime, 'Source OUT');
  check(to > from, 'Source OUT must be later than source IN.');
  const cues = parseSrt(raw), blocks = [];
  let trimmed = 0, previousEnd = 0;
  for (const cue of cues) {
    if (cue.end <= from || cue.start >= to) continue;
    const start = Math.max(cue.start, from), end = Math.min(cue.end, to);
    check(start >= previousEnd, 'Captions overlap inside the excerpt. Review the source timings before downloading.');
    previousEnd = end;
    if (start !== cue.start || end !== cue.end) trimmed++;
    blocks.push((blocks.length + 1) + '\n' + stamp(start - from) + ' --> ' + stamp(end - from) + '\n' + cue.text);
  }
  check(blocks.length, 'No captions intersect this excerpt. Check your source IN and OUT.');
  return {srt: blocks.join('\n\n') + '\n', kept: blocks.length, trimmed, excluded: cues.length - blocks.length};
}

export const frameRates = Object.freeze({
  '23.976': [24000,1001], '24': [24,1], '25': [25,1], '29.97': [30000,1001],
  '30': [30,1], '50': [50,1], '59.94': [60000,1001], '60': [60,1]
});
function fps(rate) {
  check(Object.hasOwn(frameRates, rate), 'Choose a supported frame rate.');
  const [num, den] = frameRates[rate];
  return {num, den, nominal: Math.round(num / den)};
}
export function framesToTimecode(value, rate) {
  const {num, den, nominal} = fps(rate), input = String(value).trim();
  const frames = Number(input);
  check(/^\d+$/.test(input) && Number.isSafeInteger(frames) && frames < nominal * 360000,
    'Enter a nonnegative whole frame count below 100 timecode hours at this rate.');
  const seconds = Math.floor(frames / nominal);
  const timecode = [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60, frames % nominal].map(x => digits(x)).join(':');
  return {frames, timecode, elapsedSeconds: frames * den / num};
}
export function timecodeToFrames(input, rate) {
  const {nominal} = fps(rate), t = /^(\d{2}):([0-5]\d):([0-5]\d):(\d{2})$/.exec(String(input).trim());
  check(t, 'Use HH:MM:SS:FF. Drop-frame timecodes with semicolons are not supported.');
  const [hh, mm, ss, ff] = t.slice(1).map(Number);
  check(ff < nominal, 'Frame field must be between 00 and ' + digits(nominal - 1) + ' at this rate.');
  return framesToTimecode(((hh * 60 + mm) * 60 + ss) * nominal + ff, rate);
}

function el(tag, className = '', text = '') {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}
function field(parent, name, control) {
  const label = el('label', 'field');
  label.append(el('span', '', name), control); parent.append(label);
  return control;
}
function button(text, kind, type = 'button') {
  const b = el('button', kind, text); b.type = type; return b;
}
function options(choices) {
  const s = el('select');
  choices.forEach(([value,title]) => { const o = el('option', '', title); o.value = value; s.append(o); });
  return s;
}
function feedback() {
  const status = el('p'); status.setAttribute('role','status'); status.setAttribute('aria-live','polite');
  return status;
}
function renderCaptions(container, kind) {
  const isShift = kind === 'shift', isClip = kind === 'clip';
  const title = {vtt:'Convert to WebVTT', transcript:'Extract transcript', shift:'Shift captions', clip:'Preview excerpt'}[kind];
  const ext = {vtt:'vtt', transcript:'txt', shift:'srt', clip:'srt'}[kind];
  const form = el('form','tool-form'), picker = el('input'), input = el('textarea');
  picker.type = 'file'; picker.accept = '.srt,application/x-subrip,text/plain';
  field(form,'Choose an SRT file (optional)',picker);
  input.rows = 7; input.spellcheck = false;
  input.placeholder = '1\n00:00:01,000 --> 00:00:03,000\nYour caption here';
  field(form,'SRT captions',input);
  form.append(el('p','hint','Choose a UTF-8 .srt or paste captions. Use blank lines between cues. Maximum 2 MiB or 10,000 cues.'));
  let offset, start, end;
  if (isClip) {
    start = field(form, 'Source IN (inclusive)', el('input'));
    end = field(form, 'Source OUT (exclusive)', el('input'));
    start.value = '00:00:01.000'; end.value = '00:00:05.000';
    form.append(el('p','hint','One continuous excerpt at normal speed. Use elapsed HH:MM:SS.mmm from the source timeline. Clip edges trim timing, not words; review any boundary captions.'));
  } else if (isShift) {
    offset = el('input'); offset.type = 'text'; offset.value = '500'; offset.placeholder = 'e.g. -500';
    field(form,'Offset in milliseconds (+ later, − earlier)',offset);
    form.append(el('p','hint','If any cue would cross zero, nothing is changed.'));
  } else {
    form.append(el('p','hint',kind === 'vtt' ? 'Exports plain cue text with WebVTT timing. Simple bold, italic and underline tags are removed.' :
      'One caption per line, without timestamps, cue numbers or simple styling tags.'));
  }
  const actions = el('div','actions'), run = button(title,'primary','submit'), save = button('Download .' + ext,'secondary');
  save.disabled = true; actions.append(run,save); form.append(actions);
  const status = feedback(), output = el('pre','result');
  output.style.whiteSpace = 'pre-wrap'; output.style.overflowWrap = 'anywhere'; output.hidden = true;
  form.append(status,output); container.append(form);
  let result = '', base = 'captions', ticket = 0;
  const copy = copyAction('Copy '+(kind==='transcript'?'transcript':kind==='vtt'?'WebVTT':isClip?'excerpt SRT':'shifted SRT'),()=>result,msg=>{status.textContent=msg;});
  copy.disabled=true;actions.append(copy);
  function reset() { result = ''; copy.disabled=save.disabled = true; status.textContent = ''; output.hidden = true; output.textContent = ''; }
  input.addEventListener('input', () => { ticket++; run.disabled = false; base = 'captions'; picker.value = ''; reset(); });
  for (const control of [offset, start, end]) control?.addEventListener('input',reset);
  picker.addEventListener('change', async () => {
    const file = picker.files[0]; const epoch = ++ticket; reset(); run.disabled = false;
    if (!file) return;
    input.value = ''; base = 'captions'; run.disabled = true;
    try {
      check(file.size <= MAX_BYTES, 'Choose an SRT file under 2 MiB.');
      const data = await file.arrayBuffer();
      if (epoch !== ticket) return;
      try { input.value = new TextDecoder('utf-8',{fatal:true}).decode(data); }
      catch { throw new Error('This file is not UTF-8 text. Save it as UTF-8 SRT and try again.'); }
      base = file.name.replace(/\.srt$/i,'') || 'captions';
      status.textContent = 'File loaded. Review the captions, then choose ' + title + '.';
    } catch (err) { if (epoch === ticket) status.textContent = err.message; }
    finally { if (epoch === ticket) run.disabled = false; }
  });
  form.addEventListener('submit', event => {
    event.preventDefault(); if (run.disabled) return; reset();
    try {
      const excerpt = isClip ? excerptSrt(input.value, start.value, end.value) : null;
      result = excerpt ? excerpt.srt : isShift ? shiftSrt(input.value,offset.value) : kind === 'vtt' ? srtToVtt(input.value) : srtToTranscript(input.value);
      const limited = result.length > 5000;
      output.textContent = limited ? result.slice(0,5000) + '\n…' : result;
      output.hidden = false; copy.disabled=save.disabled = false;
      status.textContent = (excerpt ? 'Kept: ' + excerpt.kept + ' · Boundary-trimmed: ' + excerpt.trimmed + ' · Excluded: ' + excerpt.excluded + '.' : 'Ready to download.') + (limited ? ' Showing the first 5,000 characters; the download includes everything.' : '');
    } catch (err) { status.textContent = err.message; }
  });
  save.addEventListener('click', () => {
    if (!result) return;
    const url = URL.createObjectURL(new Blob([result], {type: kind === 'vtt' ? 'text/vtt;charset=utf-8' : 'text/plain;charset=utf-8'}));
    const a = el('a'); a.href = url; a.download = base + (isClip ? '-excerpt' : isShift ? '-shifted' : '') + '.' + ext;
    form.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 30000);
  });
}
function renderTimecode(container) {
  const form = el('form','tool-form');
  const mode = field(form,'Convert',options([['frames','Frames to timecode'],['timecode','Timecode to frames']]));
  const rate = field(form,'Timeline frame rate (fps)',options(['23.976','24','25','29.97','30','50','59.94','60'].map(r => [r,r]))); rate.value = '24';
  const input = el('input');
  field(form,'Frame count',input); const label = input.parentNode.firstChild;
  input.type = 'text'; input.inputMode = 'numeric'; input.value = '240';
  form.append(el('p','hint','Zero-based, non-drop-frame (HH:MM:SS:FF). For fractional frame rates, timecode and real elapsed time differ.'));
  const actions = el('div','actions'); actions.append(button('Calculate','primary','submit')); form.append(actions);
  const status = feedback(), output = el('pre','result'); output.hidden = true; form.append(status,output);
  let copyText='';
  const copy=copyAction('Copy result',()=>copyText,msg=>{status.textContent=msg;});
  copy.disabled=true;actions.append(copy);
  function clear() { copy.disabled=true;copyText='';status.textContent = ''; output.hidden = true; output.textContent = ''; }
  mode.addEventListener('change', () => {
    const fromFrames = mode.value === 'frames';
    label.textContent = fromFrames ? 'Frame count' : 'Non-drop-frame timecode';
    input.inputMode = fromFrames ? 'numeric' : 'text'; input.value = fromFrames ? '240' : '00:00:10:00'; clear();
  });
  input.addEventListener('input',clear); rate.addEventListener('change',clear);
  form.addEventListener('submit', e => {
    e.preventDefault(); clear();
    try {
      const r = mode.value === 'frames' ? framesToTimecode(input.value,rate.value) : timecodeToFrames(input.value,rate.value);
      output.textContent = 'Timecode: ' + r.timecode + '\nFrames: ' + r.frames + '\nElapsed: ' + r.elapsedSeconds.toFixed(3) + ' s';
      copyText=mode.value==='frames'?r.timecode:String(r.frames);copy.disabled=false;output.hidden = false; status.textContent = 'Calculation ready.';
    } catch (err) { status.textContent = err.message; }
  });
  container.append(form);
}
export const captionTools = [
  {id:'srt-to-vtt', title:'SRT to WebVTT', category:'Captions', description:'Turn subtitle cues into a browser-ready .vtt file.', render:c => renderCaptions(c,'vtt')},
  {id:'srt-transcript', title:'Subtitle transcript', category:'Captions', description:'Extract readable text from an SRT without its timestamps.', render:c => renderCaptions(c,'transcript')},
  {id:'srt-excerpt', title:'Clip subtitles to an excerpt', category:'Captions', description:'Keep one source range and retime its SRT captions for the shorter clip.', render:c => renderCaptions(c,'clip')},
  {id:'shift-subtitles', title:'Shift subtitle timing', category:'Captions', description:'Move every caption earlier or later by an exact offset.', render:c => renderCaptions(c,'shift')},
  {id:'frame-timecode', title:'Frame & timecode calculator', category:'Editor', description:'Convert frame counts to non-drop-frame timecode and back.', render:renderTimecode}
];
