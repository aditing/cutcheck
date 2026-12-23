// Local-only export preflight. Report fields are allowlisted: no filenames or cue text.
const MAX_BYTES = 2 * 1024 * 1024;
const MAX_BLOCKS = 5000;
const TIMING = /^(\d{2,}:[0-5]\d:[0-5]\d,\d{3})\s+-->\s+(\d{2,}:[0-5]\d:[0-5]\d,\d{3})$/;
const messages = {
  invalid: 'Expected a valid SRT start and end time.',
  end: 'End time must be after start time.',
  order: 'Starts before a preceding cue in the file.',
  overlap: 'Overlaps another cue.',
  outside: 'Ends after the selected video.',
  empty: 'No visible caption text.',
  pace: 'Reading speed exceeds the selected guide.',
  line: 'A line exceeds the selected character guide.'
};
function millis(stamp) {
  const [h, m, s, ms] = stamp.split(/[:,]/).map(Number);
  const n = ((h * 60 + m) * 60 + s) * 1000 + ms;
  return Number.isSafeInteger(n) ? n : NaN;
}
function bounds(value, fallback, max) {
  if (value === undefined) return fallback;
  if (!Number.isInteger(value) || value < 0 || value > max) throw new Error('Choose a whole-number guide within the shown range.');
  return value;
}
function metadata(source) {
  if (!source) return null;
  const { width, height, durationMs } = source;
  if (![width, height, durationMs].every(n => Number.isSafeInteger(n) && n > 0)) {
    throw new Error('The browser did not return usable video dimensions and duration.');
  }
  return { width, height, durationMs };
}
/** null = no SRT provided. Empty SRT is an error, not a clean scan. */
export function auditLite(srt, video = null, options = {}) {
  const media = metadata(video);
  if (srt == null && !media) throw new Error('Choose an SRT caption file, a video, or both.');
  const guides = { charsPerSecond: bounds(options.charsPerSecond, 20, 100), charsPerLine: bounds(options.charsPerLine, 42, 500) };
  const report = { tool: 'CutCheck Lite', version: 1, media, captions: null, findings: [],
    scope: 'Browser metadata and SRT only. No codec, frame, audio signal or playback scan.' };
  if (srt == null) return report;
  if (typeof srt !== 'string' || srt.length > MAX_BYTES) throw new Error('Use a UTF-8 SRT file no larger than 2 MiB.');
  const input = srt.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').trim();
  if (!input) throw new Error('The SRT is empty.');
  const blocks = input.split(/\n[\t ]*\n(?:[\t ]*\n)*/);
  if (blocks.length > MAX_BLOCKS) throw new Error('This preflight supports up to 5,000 caption blocks.');
  const timings = [];
  let latestStart = -1;
  function add(cue, code) { report.findings.push({ cue, code }); }
  for (let pos = 0; pos < blocks.length; pos++) {
    const cue = pos + 1; // report physical block number, never an untrusted identifier
    const lines = blocks[pos].split('\n');
    const t = /^\d+$/.test(lines[0].trim()) ? 1 : 0;
    const match = TIMING.exec((lines[t] || '').trim());
    const body = lines.slice(t + 1);
    if (!match || body.some(line => /^\s*\d+:\d{2}:\d{2}[,.]\d+\s*-->/.test(line))) {
      add(cue, 'invalid'); continue;
    }
    const start = millis(match[1]), end = millis(match[2]);
    if (![start, end].every(Number.isFinite)) { add(cue, 'invalid'); continue; }
    if (end <= start) { add(cue, 'end'); continue; }
    if (start < latestStart) add(cue, 'order');
    latestStart = Math.max(latestStart, start);
    timings.push({start, end, cue});
    if (media && end > media.durationMs) add(cue, 'outside');
    const visible = body.map(line => line.replace(/<\/?(?:b|i|u)>/gi, '').replace(/<\/?font(?:\s[^>]{0,250})?>/gi, '').trim());
    const length = Array.from(visible.join(' ').replace(/\s+/g, ' ').trim()).length;
    if (!length) add(cue, 'empty');
    if (guides.charsPerSecond && length * 1000 / (end - start) > guides.charsPerSecond) add(cue, 'pace');
    if (guides.charsPerLine && visible.some(line => Array.from(line).length > guides.charsPerLine)) add(cue, 'line');
  }
  timings.sort((a, b) => a.start - b.start || a.cue - b.cue);
  let furthestEnd = -1, furthestCue = -1;
  const overlapped = new Set();
  for (const { start, end, cue } of timings) {
    if (start < furthestEnd) { overlapped.add(cue); overlapped.add(furthestCue); }
    if (end > furthestEnd) { furthestEnd = end; furthestCue = cue; }
  }
  for (const cue of overlapped) add(cue, 'overlap');
  report.findings.sort((a, b) => a.cue - b.cue || a.code.localeCompare(b.code));
  report.captions = { blocks: blocks.length, validTimeRanges: timings.length, guides };
  return report;
}

export function readVideoMetadata(file, signal) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) { reject(new Error('Check cancelled.')); return; }
    const video = document.createElement('video');
    const url = URL.createObjectURL(file);
    let timer;
    function finish(error, data) {
      clearTimeout(timer);
      video.onloadedmetadata = video.onerror = null;
      signal?.removeEventListener('abort', cancel);
      video.removeAttribute('src');
      video.load();
      URL.revokeObjectURL(url);
      if (error) reject(error); else resolve(data);
    }
    function cancel() { finish(new Error('Check cancelled.')); }
    video.preload = 'metadata';
    video.muted = true;
    video.onloadedmetadata = () => {
      try {
        const data = metadata({width: video.videoWidth, height: video.videoHeight, durationMs: Math.round(video.duration * 1000)});
        finish(null, data);
      } catch { finish(new Error('The browser could not read video dimensions or duration.')); }
    };
    video.onerror = () => finish(new Error('The browser could not read this video format.'));
    timer = setTimeout(() => finish(new Error('Reading video metadata timed out.')), 12000);
    signal?.addEventListener('abort', cancel, {once:true});
    video.src = url;
  });
}
function element(tag, text, cls) {
  const item = document.createElement(tag);
  if (text != null) item.textContent = text;
  if (cls) item.className = cls;
  return item;
}
function control(caption, type, attrs) {
  const field = element('label', null, 'field');
  const input = element('input');
  input.type = type;
  Object.assign(input, attrs);
  field.append(element('span', caption), input);
  return [field, input];
}
function download(report) {
  const blob = new Blob([JSON.stringify(report, null, 2) + '\n'], {type: 'application/json'});
  const url = URL.createObjectURL(blob);
  const anchor = element('a');
  anchor.href = url; anchor.download = 'cutcheck-lite-report.json';
  document.body.append(anchor); anchor.click(); anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function render(container) {
  const form = element('form', null, 'tool-form');
  const intro = element('p', 'Choose captions, a video, or both. Adding a video also checks whether captions run past its end.');
  const [srtField, srt] = control('Captions · SRT, up to 2 MiB', 'file', {accept:'.srt,application/x-subrip,text/plain'});
  const [videoField, video] = control('Video · browser-supported format', 'file', {accept:'video/*,.mov,.mkv'});
  const guides = element('details');
  guides.append(element('summary', 'Reading guides'));
  const [cpsField, cps] = control('Characters per second (0–100)', 'number', {value:'20', min:0, max:100, step:1});
  const [cplField, cpl] = control('Characters per line (0–500)', 'number', {value:'42', min:0, max:500, step:1});
  guides.append(element('p', 'These are adjustable editorial guides, not delivery requirements. Set a guide to 0 to turn it off.'), cpsField, cplField);
  const actions = element('div', null, 'actions');
  const run = element('button', 'Run preflight', 'primary'); run.type = 'submit';
  const save = element('button', 'Download report', 'secondary'); save.type = 'button'; save.disabled = true;
  actions.append(run, save);
  const result = element('div', 'Your check results will appear here.', 'result');
  result.setAttribute('aria-live','polite');
  const aside = element('p', 'Lite reads browser-reported dimensions and duration. It does not inspect codecs, black or frozen frames, or audio silence. ');
  const local = ['localhost','127.0.0.1','[::1]','::1'].includes(location.hostname);
  const full = element('a', local ? 'Open full local CutCheck' : 'Get the full local CutCheck app');
  full.href = local ? '/cutcheck' : 'https://github.com/aditing/cutcheck/releases/latest';
  aside.append(full);
  form.append(intro, srtField, videoField, guides, actions, result, aside);
  container.replaceChildren(form);
  let generation = 0, controller, current = null;
  function invalidate() {
    generation++; controller?.abort(); current = null;
    save.disabled = true; run.disabled = false;
    result.textContent = 'Ready when you are. Run preflight to check this selection.';
  }
  form.addEventListener('input', invalidate);
  form.addEventListener('change', invalidate);
  save.onclick = () => { if (current) download(current); };
  form.onsubmit = async event => {
    event.preventDefault(); invalidate();
    const which = generation; controller = new AbortController();
    const sf = srt.files[0], vf = video.files[0];
    try {
      if (!sf && !vf) throw new Error('Choose an SRT caption file, a video, or both.');
      if (sf && sf.size > MAX_BYTES) throw new Error('Use an SRT file no larger than 2 MiB.');
      run.disabled = true; result.textContent = 'Reading local files…';
      let videoData = null, mediaWarning = '';
      if (vf) {
        try { videoData = await readVideoMetadata(vf, controller.signal); }
        catch (error) { mediaWarning = error.message; }
      }
      if (generation !== which) return;
      if (mediaWarning && !sf) throw new Error(mediaWarning + ' No media checks were completed.');
      let source = null;
      if (sf) {
        try { source = new TextDecoder('utf-8', {fatal:true}).decode(await sf.arrayBuffer()); }
        catch { throw new Error('Could not read UTF-8 captions. Export or save the file as UTF-8 SRT.'); }
      }
      if (generation !== which) return;
      const report = auditLite(source, videoData, {charsPerSecond: cps.valueAsNumber, charsPerLine: cpl.valueAsNumber});
      if (mediaWarning) report.videoStatus = 'Selected video could not be read; video and duration-bound checks were skipped.';
      result.replaceChildren(element('strong', mediaWarning ? 'Partial check' : report.findings.length ? 'Review suggested' : 'Check complete'));
      if (mediaWarning) result.append(element('p', mediaWarning + ' Caption-only results follow. Video bounds were not checked.'));
      if (report.media) result.append(element('p', videoData.width + ' × ' + videoData.height + ' px · ' + (videoData.durationMs / 1000).toFixed(3) + ' s'));
      if (report.captions) {
        result.append(element('p', report.captions.blocks + (report.captions.blocks===1?' caption block':' caption blocks') + ' · ' + report.findings.length + (report.findings.length===1?' finding':' findings')));
        if (report.findings.length) {
          const list = element('ul');
          for (const f of report.findings.slice(0, 40)) list.append(element('li', 'Block ' + f.cue + ': ' + messages[f.code]));
          result.append(list);
          if (report.findings.length > 40) result.append(element('p', 'Showing the first 40 findings; the downloaded report includes all findings.'));
        }
      } else result.append(element('p', 'Metadata only. Add an SRT file to check captions.'));
      current = report; save.disabled = false;
    } catch (error) {
      if (generation === which) result.textContent = error.message;
    } finally { if (generation === which) run.disabled = false; }
  };
  return () => { generation++; controller?.abort(); current = null; };
}
export const cutcheckTools = [{id:'cutcheck', title:'CutCheck Lite', category:'Editor', description:'Preflight caption timing, reading speed and video dimensions before you deliver.', render}];
