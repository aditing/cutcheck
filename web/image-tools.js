// Local still-image workspace. No network requests, persistent storage or third-party code.
const formats = {jpeg:'JPG', png:'PNG', webp:'WebP'};
const maxBytes = 32 * 1024 * 1024, maxPixels = 24_000_000, maxSide = 16384;
const fail = message => { throw new Error(message); };
function dimensions(w, h) {
  if (![w,h].every(n=>Number.isInteger(n) && n>0 && n<=maxSide) || w*h>maxPixels)
    fail('Choose dimensions up to 24 megapixels and 16,384 pixels per side.');
  return {w,h};
}
// Peek at size before decoding. A bounded header read avoids decoding huge canvases.
export function imageHeader(bytes) {
  const u = bytes, d = new DataView(u.buffer,u.byteOffset,u.byteLength);
  const s = (i,n)=>String.fromCharCode(...u.subarray(i,i+n));
  const result=(kind,w,h)=>({kind,...dimensions(w,h)});
  if (u.length >= 24 && u[0]===137 && s(1,7)==='PNG\r\n\x1a\n' && s(12,4)==='IHDR')
    return result('png',d.getUint32(16),d.getUint32(20));
  if (u.length >= 30 && s(0,4)==='RIFF' && s(8,4)==='WEBP') {
    const type=s(12,4);
    if(type==='VP8X') return result('webp',1+u[24]+256*u[25]+65536*u[26],1+u[27]+256*u[28]+65536*u[29]);
    if(type==='VP8L' && u[20]===47) {
      const n=d.getUint32(21,true); return result('webp',1+(n&16383),1+((n>>>14)&16383));
    }
    if(type==='VP8 ' && u[23]===157 && u[24]===1 && u[25]===42)
      return result('webp',d.getUint16(26,true)&16383,d.getUint16(28,true)&16383);
  }
  if (u.length>4 && u[0]===255 && u[1]===216) {
    for(let i=2;i+3<u.length;) {
      if(u[i++]!==255) break; while(u[i]===255) i++;
      const tag=u[i++]; if(tag===0xda || tag===0xd9 || i+2>u.length) break;
      if(tag===1 || (tag>=0xd0 && tag<=0xd7)) continue;
      const len=d.getUint16(i); if(len<2 || i+len>u.length) break;
      if(tag>=0xc0 && tag<=0xcf && ![0xc4,0xc8,0xcc].includes(tag) && len>=8)
        return result('jpeg',d.getUint16(i+5),d.getUint16(i+3));
      i+=len;
    }
  }
  fail('Cannot read this image header. Choose a standard JPG, PNG or WebP.');
}
export function samplePalette(rgba, count) {
  const bins=new Map();
  for(let i=0;i<rgba.length;i+=4) {
    const [r,g,b,a]=[rgba[i],rgba[i+1],rgba[i+2],rgba[i+3]];
    if(a<32) continue;
    const k=(r>>5)*64+(g>>5)*8+(b>>5), v=bins.get(k)||[0,0,0,0];
    v[0]+=a; v[1]+=a*r; v[2]+=a*g; v[3]+=a*b; bins.set(k,v);
  }
  return [...bins.values()].sort((a,b)=>b[0]-a[0]).slice(0,count)
    .map(([n,...rgb])=>'#'+rgb.map(x=>Math.round(x/n).toString(16).padStart(2,'0')).join('').toUpperCase());
}
function el(tag,txt,cls) {const n=document.createElement(tag); if(txt!=null)n.textContent=txt;if(cls)n.className=cls;return n;}
function select(entries) {const n=el('select');for(const [v,l] of entries){const o=el('option',l);o.value=v;n.append(o);}return n;}
function number(min,max,value) {const n=el('input');Object.assign(n,{type:'number',min,max,step:1,required:true,value});return n;}
const size = n => n>=1048576?(n/1048576).toFixed(2)+' MiB':n>=1024?(n/1024).toFixed(1)+' KiB':n+' bytes';
const ext = k=>k==='jpeg'?'jpg':k;
function makeCanvas(w,h) {dimensions(w,h);const c=el('canvas');c.width=w;c.height=h;const ctx=c.getContext('2d');if(!ctx)fail('Not enough memory to create this image. Try a smaller size.');return [c,ctx];}
function encode(c,kind,q) {
  return new Promise((resolve,reject)=>c.toBlob(blob=>{
    if(!blob || blob.type!=='image/'+kind)reject(new Error('This browser cannot export '+formats[kind]+' at this size. Try another format or a smaller image.'));
    else resolve(blob);
  },'image/'+kind,q));
}
const configs=[
  ['image-convert','Image converter','Convert JPG, PNG and WebP without uploading your photo.','Convert image'],
  ['image-resize','Image resizer','Resize by pixel dimensions, with an optional aspect-ratio lock.','Resize image'],
  ['image-compress','Image compressor','Choose a quality level and compare the actual file sizes.','Compress image'],
  ['image-crop','Image cropper','Cut a precise rectangle using pixel coordinates.','Crop image'],
  ['image-rotate','Rotate & flip','Turn an image or mirror it horizontally or vertically.','Apply transform'],
  ['image-clean','Metadata cleaner','Create a fresh pixel-only copy without copying source metadata blocks.','Create clean copy'],
  ['image-inspect','Image inspector','Check format, dimensions, aspect ratio and file size.','Inspect image'],
  ['image-palette','Color palette','Sample the dominant colors and save their hex values.','Extract palette']
];
export const imageTools=configs.map(([id,title,description,action])=>({id,title,category:'Image',description,
  render(container){return renderImage(container,id.slice(6),action);}
}));
function renderImage(container, op, action) {
  const form=el('form',null,'tool-form'), fields=el('div',null,'tool-fields');
  const field=(box,label,control)=>{const l=el('label',null,'field');l.append(el('span',label),control);box.append(l);return control;};
  const file=el('input'); Object.assign(file,{type:'file',accept:'.jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp',required:true});
  field(form,'Source image',file);
  form.append(el('small','JPG, PNG or WebP · up to 32 MiB and 24 MP. Exports are still images.'));
  const info=el('p','Choose an image to begin.','source-info');info.setAttribute('role','status');
  const thumb=el('img',null,'preview');thumb.alt='Source image preview';thumb.hidden=true;
  const frame=el('div',null,'source-frame'), cropBox=el('div',null,'crop-box');
  cropBox.setAttribute('aria-hidden','true');cropBox.hidden=true;
  frame.hidden=true;frame.append(thumb,cropBox);form.append(info,frame,fields);
  const opts={}; const add=(key,label,node)=>opts[key]=field(fields,label,node);
  if(!['inspect','palette'].includes(op)){
    add('format','Output format',select(Object.entries(formats).filter(([k])=>op!=='compress'||k!=='png')));
    opts.format.value=op==='convert'||op==='compress'?'jpeg':'png';
    add('quality','JPG / WebP quality (%)',number(1,100,op==='compress'?75:90));
    fields.append(el('small',op==='clean'?'Original EXIF, GPS and text blocks are not copied. Browser encoding may add standard color or resolution information. Visible details and the filename can still identify you.':'PNG preserves transparency; JPG replaces transparent pixels with white. WebP support depends on your browser.'));
  }
  if(op==='resize') {
    const lock=el('input');Object.assign(lock,{type:'checkbox',checked:true});
    add('lock','Keep aspect ratio',lock);
    add('w','Width (px)',number(1,maxSide,''));add('h','Height (px)',number(1,maxSide,''));
  }
  if(op==='crop'){
    fields.append(el('small','The outlined area will be kept. Coordinates start at the top-left of the source.'));
    add('x','Left edge (px)',number(0,maxSide,0));add('y','Top edge (px)',number(0,maxSide,0));
    add('w','Crop width (px)',number(1,maxSide,''));add('h','Crop height (px)',number(1,maxSide,''));
  }
  if(op==='rotate'){
    add('angle','Clockwise rotation',select([[0,'None'],[90,'90°'],[180,'180°'],[270,'270°']]));
    add('flip','Mirror after rotating',select([['none','None'],['h','Horizontal'],['v','Vertical']]));
    opts.angle.value='90';
  }
  if(op==='palette')add('count','Maximum colors',number(2,12,6));
  const actions=el('div',null,'actions'), btn=el('button',action,'primary');
  btn.type='submit';btn.disabled=true;actions.append(btn);form.append(actions);
  const out=el('div',null,'result');out.setAttribute('role','status');
  container.replaceChildren(form,out);
  let src=null, srcUrl='', outUrl='', revision=0, loading=0, disposed=false;
  const clearOut=()=>{if(outUrl)URL.revokeObjectURL(outUrl);outUrl='';out.replaceChildren();};
  const release=()=>{thumb.removeAttribute('src');thumb.hidden=frame.hidden=true;cropBox.hidden=true;if(srcUrl)URL.revokeObjectURL(srcUrl);srcUrl='';src=null;};
  const setReady=()=>{btn.disabled=!src;btn.textContent=action;};
  const formatState=()=>{if(opts.format){const off=opts.format.value==='png';opts.quality.disabled=off;opts.quality.parentElement.hidden=off;}};
  function updateCrop(){
    if(op!=='crop'||!src)return;
    const x=opts.x.valueAsNumber,y=opts.y.valueAsNumber,w=opts.w.valueAsNumber,h=opts.h.valueAsNumber;
    if (![x,y,w,h].every(Number.isInteger)||x<0||y<0||w<=0||h<=0||x+w>src.w||y+h>src.h){cropBox.hidden=true;return;}
    cropBox.hidden=false;
    Object.assign(cropBox.style,{left:100*x/src.w+'%',top:100*y/src.h+'%',width:100*w/src.w+'%',height:100*h/src.h+'%'});
  }
  formatState();
  fields.addEventListener('input',e=>{
    ++revision;clearOut();setReady();formatState();updateCrop();
    if(op==='resize' && src && opts.lock.checked){
      if(e.target===opts.h && Number(opts.h.value)>0)opts.w.value=Math.max(1,Math.round(opts.h.value*src.w/src.h));
      else if((e.target===opts.w || e.target===opts.lock) && Number(opts.w.value)>0)opts.h.value=Math.max(1,Math.round(opts.w.value*src.h/src.w));
    }
  });
  file.addEventListener('change',async()=>{
    const token=++loading;++revision;release();clearOut();setReady();
    const f=file.files[0];if(!f){info.textContent='Choose an image to begin.';return;}
    info.textContent='Reading image on this device…';
    let url='';
    try{
      if(f.size>maxBytes || !f.size)fail('Choose a nonempty file no larger than 32 MiB.');
      const header=imageHeader(new Uint8Array(await f.slice(0,2*1024*1024).arrayBuffer()));
      if(disposed || token!==loading)return;
      url=URL.createObjectURL(f);const img=new Image();
      await new Promise((ok,no)=>{img.onload=ok;img.onerror=()=>no(new Error('The browser could not decode this image.'));img.src=url;});
      if(disposed || token!==loading)return;
      const {w,h}=dimensions(img.naturalWidth,img.naturalHeight);
      src={img,w,h,file:f,kind:header.kind};srcUrl=url;url='';thumb.src=srcUrl;thumb.hidden=frame.hidden=false;
      info.textContent=f.name+' · '+formats[header.kind]+' · '+w+' × '+h+' px · '+size(f.size);
      if(opts.w){opts.w.value=w;opts.h.value=h;}
      if(opts.x){opts.x.value=0;opts.y.value=0;}
      if(opts.format && !['compress','convert','clean'].includes(op))opts.format.value=header.kind;
      formatState();updateCrop();setReady();
    }catch(e){if(!disposed && token===loading)info.textContent=e.message;}
    finally{if(url)URL.revokeObjectURL(url);}
  });
  function download(blob,name,label){
    outUrl=URL.createObjectURL(blob);const link=el('a',label,'secondary');link.href=outUrl;link.download=name;out.append(link);
  }
  form.addEventListener('submit',async e=>{
    e.preventDefault();if(!src || !form.reportValidity())return;
    const token=++revision,S=src;const current=()=>!disposed && token===revision;
    clearOut();btn.disabled=true;btn.textContent='Working…';
    const stem=(S.file.name.replace(/\.[^.]*$/,'')||'image').slice(0,100);
    const value=k=>Number(opts[k].value);
    let c;
    try{
      if(op==='inspect'){
        const gcd=(a,b)=>b?gcd(b,a%b):a, g=gcd(S.w,S.h);
        const rows=['Detected format: '+formats[S.kind],'Displayed dimensions: '+S.w+' × '+S.h+' px','Aspect ratio: '+S.w/g+':'+S.h/g,'Orientation: '+(S.w===S.h?'square':S.w>S.h?'landscape':'portrait'),'File size: '+size(S.file.size)+' ('+S.file.size+' bytes)'];
        const list=el('ul');rows.forEach(x=>list.append(el('li',x)));out.append(list);
        download(new Blob([rows.join('\n')+'\n'],{type:'text/plain'}),stem+'-info.txt','Save image details');return;
      }
      if(op==='palette'){
        const scale=Math.min(1,160/Math.max(S.w,S.h));let ctx;
        [c,ctx]=makeCanvas(Math.max(1,Math.round(S.w*scale)),Math.max(1,Math.round(S.h*scale)));
        ctx.drawImage(S.img,0,0,c.width,c.height);
        const colors=samplePalette(ctx.getImageData(0,0,c.width,c.height).data,value('count'));
        if(!colors.length)fail('No sufficiently visible pixels to sample.');
        out.append(el('p','Dominant colors from a small, alpha-weighted sample:'));
        const list=el('ul',null,'swatches');for(const color of colors){const item=el('li'),dot=el('span','●');dot.style.color=color;dot.setAttribute('aria-hidden','true');item.append(dot,' '+color);list.append(item);}out.append(list);
        download(new Blob([colors.join('\n')+'\n'],{type:'text/plain'}),stem+'-palette.txt','Save hex palette');return;
      }
      const kind=opts.format.value,angle=opts.angle?value('angle'):0,flip=opts.flip?.value;
      let w=S.w,h=S.h,sx=0,sy=0,sw=S.w,sh=S.h;
      if(op==='crop'){sx=value('x');sy=value('y');sw=value('w');sh=value('h');if(sx+sw>S.w || sy+sh>S.h)fail('The crop must fit inside the source image.');w=sw;h=sh;}
      if(op==='resize'){w=value('w');h=value('h');}
      if(angle===90||angle===270)[w,h]=[h,w];
      let ctx;[c,ctx]=makeCanvas(w,h);
      if(kind==='jpeg'){ctx.fillStyle='#fff';ctx.fillRect(0,0,w,h);}
      ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
      if(op==='rotate'){ctx.translate(w/2,h/2);ctx.scale(flip==='h'?-1:1,flip==='v'?-1:1);ctx.rotate(angle*Math.PI/180);ctx.drawImage(S.img,-S.w/2,-S.h/2,S.w,S.h);}
      else ctx.drawImage(S.img,sx,sy,sw,sh,0,0,w,h);
      const blob=await encode(c,kind,value('quality')/100); if(!current())return;
      const delta=S.file.size-blob.size;
      out.append(el('p',w+' × '+h+' px · '+formats[kind]+' · '+size(blob.size)+' ('+(delta===0?'same size':(100*Math.abs(delta)/S.file.size).toFixed(1)+'% '+(delta>0?'smaller':'larger')+' than source')+').'));
      if(op==='compress' && delta<=0)out.append(el('p','This export is not smaller. Keep your original or try lower quality.'));
      download(blob,(op==='clean'?'clean-image':stem+'-'+op)+'.'+ext(kind),'Download '+formats[kind]);
      const preview=el('img',null,'preview');preview.alt='Exported image preview';preview.src=outUrl;out.append(preview);
    }catch(err){if(current()){clearOut();out.textContent=err.message || 'The browser could not process this image.';}}
    finally{if(c){c.width=1;c.height=1;}if(current())setReady();}
  });
  return ()=>{disposed=true;++revision;++loading;release();clearOut();};
}
