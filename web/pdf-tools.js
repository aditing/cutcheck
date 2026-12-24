const LIMIT = 20 * 1024 * 1024;
const messages = {
  password: 'That password did not open the PDF. Check it and try again.',
  restricted: 'This PDF restricts copying, printing or changes. Enter its owner (permissions) password to export.',
  plain: 'This PDF already opens without password protection. Keep your original.',
  signed: 'This PDF has a signature field. To protect signatures, no copy was made.',
  invalid: 'This PDF is damaged or uses unsupported protection. No copy was made.',
  engine: 'The local PDF engine could not start. Reload the page and try again.'
};
function render(root) {
  root.innerHTML = `<form class="tool-form" autocomplete="off">
    <p>Choose a PDF you own or have permission to unlock. Original stays unchanged. A new copy has no password and should be stored securely.</p>
    <div class="tool-grid"><label class="field">PDF file (up to 20 MiB)<input type="file" accept=".pdf,application/pdf"></label>
    <label class="field">PDF password<input type="password" autocomplete="off" spellcheck="false" autocapitalize="none" maxlength="512"></label></div>
    <p class="drop-hint">For restricted documents, use the owner password. Do not use this tool for digitally signed PDFs: rewriting invalidates signatures.</p>
    <div class="actions"><button class="primary" type="submit" disabled>Create unlocked copy</button><button type="reset" class="secondary">Clear</button></div>
    <div class="result" role="status" aria-live="polite">Choose a local PDF to start.</div></form>`;
  const q = s=>root.querySelector(s), file=q('[type=file]'), pw=q('[type=password]'), result=q('.result'), run=q('[type=submit]'), form=q('form');
  let worker, timer, url, generation=0;
  const discard = () => {
    generation++; clearTimeout(timer); worker?.terminate(); worker=null;
    if (url) URL.revokeObjectURL(url); url=null;
  };
  function ready() {run.disabled=!!worker || !pw.value || !file.files[0]?.size || file.files[0].size>LIMIT;}
  function selection() {
    discard(); pw.value='';
    const f=file.files[0];
    result.textContent=!f?'Choose a local PDF to start.':(!f.size||f.size>LIMIT)?'Choose a nonempty PDF up to 20 MiB.':'File selected. Enter its password.';
    ready();
  }
  file.onchange=selection;
  pw.oninput=()=>{discard(); result.textContent='Password stays on this device.'; ready();};
  form.onreset=()=>{discard(); result.textContent='Cleared. Choose another local PDF.'; run.disabled=true;};
  form.onsubmit=async e=>{
    e.preventDefault(); const f=file.files[0]; if (!f?.size||f.size>LIMIT||!pw.value||worker)return;
    discard(); const id=generation; run.disabled=true; result.textContent='Opening PDF on this device…';
    const finish=(message)=>{if(id!==generation)return; discard(); pw.value=''; result.textContent=message; ready();};
    try {
      const bytes=await f.arrayBuffer(); if(id!==generation)return;
      if(new TextDecoder('latin1').decode(bytes.slice(0,1024)).indexOf('%PDF-')<0){finish(messages.invalid);return;}
      worker=new Worker(new URL('./pdf-worker.js',import.meta.url), {type:'module'});
      timer=setTimeout(()=>finish('This file took too long to process. No copy was made.'),45000);
      worker.onerror=e=>{e.preventDefault();finish(messages.engine);};
      worker.onmessage=({data})=>{
        if(id!==generation)return;
        if(!(data?.output instanceof ArrayBuffer)){finish(messages[data?.code]||messages.invalid);return;}
        discard();pw.value='';ready();
        url=URL.createObjectURL(new Blob([data.output],{type:'application/pdf'}));
        const a=document.createElement('a');a.download=(f.name.replace(/\.pdf$/i,'')||'document')+'-unlocked.pdf';a.href=url;a.textContent='Download unlocked PDF';
        result.replaceChildren('Your copy is ready. ',a);
      };
      worker.postMessage({bytes,password:pw.value},[bytes]);
    } catch {finish(messages.engine);}
  };
  return ()=>{discard();pw.value='';file.value='';};
}
export const pdfTools=[{id:'pdf-unlock',title:'Unlock PDF',category:'PDF',description:'Use a known password to save an unlocked copy. Your document never leaves this device.',render}];
