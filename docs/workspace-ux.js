// An example is generated on demand. No assets, samples or user content are fetched or stored.
const demoCaptions = '1\n00:00:01,000 --> 00:00:03,000\nMeet CutCheck.\n\n2\n00:00:03,250 --> 00:00:05,750\nPrepare your next export.\n';
const make = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};
async function sampleImage() {
  const c = make('canvas'); c.width = 480; c.height = 270;
  const g = c.getContext('2d');
  if (!g) throw Error('This browser cannot generate the example. Choose a local image instead.');
  g.fillStyle = '#e3bfaa'; g.fillRect(0, 0, 480, 270);
  g.fillStyle = '#ffe8c4'; g.beginPath(); g.arc(340, 79, 36, 0, 2*Math.PI); g.fill();
  [[-100, 169, '#556c6b'], [133, 362, '#b36b55']].forEach(([x, peak, color]) => {
    g.fillStyle = color; g.beginPath(); g.moveTo(x,270); g.lineTo(peak,104); g.lineTo(peak+230,270); g.fill();
  });
  const blob = await new Promise(resolve => c.toBlob(resolve, 'image/png'));
  if (!blob) throw Error('Could not generate the example. Choose a local image instead.');
  return new File([blob], 'cutcheck-landscape.png', {type:'image/png'});
}
const hints = {
 'srt-excerpt':'Set where the clip starts and ends in the original recording, then preview its rebased captions.',
 'pdf-unlock':'Choose a PDF, enter its known password, then download a new copy.',
 'image-convert':'Select an output format, then convert and compare the result.',
 'image-resize':'Set a width or height. Keep the aspect ratio on to avoid stretching.',
 'image-compress':'Start at 75% quality, then compare the actual file size.',
 'image-crop':'Set the crop edges in pixels and check the frame on the source preview.',
 'image-rotate':'Choose a rotation or mirror direction before exporting.',
 'image-clean':'Export a fresh copy, then share that copy instead of the original.',
 'image-inspect':'Inspect the image to see its dimensions, format and aspect ratio.',
 'image-palette':'Choose a color count, then extract HEX values from the image.',
 'image-base64':'Convert a small image into a data URL, then copy or download the text.',
 'srt-to-vtt':'Review the cues, then convert them to a WebVTT file.',
 'srt-transcript':'Extract readable text, then copy it or save a transcript.',
 'shift-subtitles':'Positive offsets move captions later; negative offsets move them earlier.',
 'cutcheck':'Start with one file. Add a video and SRT together to check captions against the ending.'
};
function installFile(input, file) {
  const transfer = new DataTransfer();
  transfer.items.add(file); input.files = transfer.files;
  input.dispatchEvent(new Event('change', {bubbles:true}));
}
export function matchesInput(file, accept) {
  if (!file) return false;
  const name = file.name.toLowerCase(), type = file.type.toLowerCase();
  return accept.split(',').some(part => {
    const s = part.trim().toLowerCase();
    return s.startsWith('.') ? name.endsWith(s) : s.endsWith('/*') ? type.startsWith(s.slice(0,-1)) : type === s;
  });
}
export function enhanceWorkspace(root, id) {
  const files = [...root.querySelectorAll('input[type=file]')];
  if (!files.length) return;
  const form = root.querySelector('form');
  const header = make('div','quickstart');
  header.append(make('div','quick-label','Quick start'), make('p','',hints[id]));
  const feedback = make('p','quick-status'); feedback.setAttribute('role','status');
  header.append(feedback);
  form.before(header);
  let changing = 0;
  if (typeof DataTransfer === 'function') {
    const demo = make('button','sample-button',id === 'cutcheck' ? 'Try example captions' : 'Try an example');
    demo.type = 'button'; if(id !== 'pdf-unlock') header.insertBefore(demo,feedback);
    const input = files[0], textField = root.querySelector('textarea:not([readonly])');
    // Once real inputs are selected, never replace them with a demo accidentally (including during async image generation).
    function refresh() {
      changing++; demo.hidden = files.some(f => f.files.length) || !!textField?.value.trim();
      feedback.textContent = '';
    }
    form.addEventListener('input',refresh); form.addEventListener('change',refresh);
    demo.onclick = async () => {
      const token = changing, hadFocus = document.activeElement === demo; demo.disabled = true;
      try {
        const file = input.accept.includes('.srt') ? new File([demoCaptions], 'cutcheck-example.srt', {type:'application/x-subrip'}) : await sampleImage();
        if (token !== changing || !root.contains(form)) return;
        const restoreFocus = hadFocus && (document.activeElement === demo || document.activeElement === document.body);
        installFile(input,file); if (restoreFocus) input.focus(); feedback.textContent = 'Example loaded. You can change the settings or choose your own file.';
      } catch {feedback.textContent = 'The example is unavailable here. Choose a local file instead.';}
      finally {demo.disabled = false;}
    };
    for (const input of files) {
      const field = input.closest('label'); if (!field) continue;
      field.classList.add('file-drop');
      const note = make('span','drop-hint','Or drop one file here'); field.append(note);
      const cancel = event => { if (!event.dataTransfer?.types.includes('Files')) return false; event.preventDefault(); return true; };
      field.addEventListener('dragover',event => {if(cancel(event)) field.classList.add('over');});
      field.addEventListener('dragleave',event => {if(!field.contains(event.relatedTarget)) field.classList.remove('over');});
      field.addEventListener('drop',event => {
        if (!cancel(event)) return;
        field.classList.remove('over');
        const [file] = event.dataTransfer.files;
        if (event.dataTransfer.files.length !== 1 || !matchesInput(file,input.accept)) {
          feedback.textContent = 'Choose one matching file for this field. Your existing selection has not changed.'; return;
        }
        try { installFile(input,file); }
        catch {feedback.textContent = 'Drop is unavailable here. Use the file picker instead.';}
      });
    }
  }
}
export function copyAction(label, getValue, announce) {
  const b = make('button','secondary',label); b.type = 'button';
  b.onclick = async () => {
    const value = getValue(); if (!value) return;
    try {await navigator.clipboard.writeText(value); if (getValue() === value) announce('Copied to clipboard.');}
    catch {if (getValue() === value) announce('Copy is unavailable here. Select the result and copy it, or use the download when available.');}
  };
  return b;
}
