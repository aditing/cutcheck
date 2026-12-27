import {enhanceWorkspace} from './workspace-ux.js';
import {imageTools} from './image-tools.js';
import {captionTools} from './caption-tools.js';
import {cutcheckTools} from './cutcheck-lite.js';
import {utilityTools} from './utility-tools.js';
import {pdfTools} from "./pdf-tools.js";
const tools=[...cutcheckTools,...imageTools,...captionTools,...utilityTools,...pdfTools];
const $=id=>document.getElementById(id);
const categories=['All','Editor','Image','Captions','PDF'];
const iconMap={'srt-excerpt':'IN/OUT','pdf-unlock':'PDF','cutcheck':'QC','image-convert':'JPG','image-resize':'↔','image-compress':'KB','image-crop':'⊞','image-rotate':'90°','image-clean':'EXIF','image-inspect':'INFO','image-palette':'RGB','srt-to-vtt':'VTT','srt-transcript':'TXT','shift-subtitles':'±ms','frame-timecode':'FPS','color-code':'HEX','image-base64':'B64'};
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n;};
const keywords={
 'srt-excerpt':'subtitle subtitles captions excerpt trim crop cut clip split segment rebase podcast reels in out range',
 'pdf-unlock':'remove pdf password decrypt document local protected unlock',
 'cutcheck':'quality check preflight duration metadata qc video subtitles',
 'image-convert':'photo jpeg jpg png webp format change', 'image-resize':'photo scale pixels dimensions downsize',
 'image-compress':'photo reduce file size kb smaller optimize', 'image-crop':'photo trim region reframe square',
 'image-rotate':'photo orientation straighten flip mirror', 'image-clean':'photo privacy remove exif location gps strip metadata',
 'image-inspect':'photo properties aspect ratio resolution dimensions megapixels', 'image-palette':'photo swatch colours colors hex eyedropper',
 'srt-to-vtt':'subtitle subtitles captions webvtt convert', 'srt-transcript':'subtitle subtitles transcript export text txt',
 'shift-subtitles':'subtitle subtitles delay sync offset retime', 'frame-timecode':'timeline fps frames duration elapsed timecode',
 'color-code':'colour colors hex to rgb color picker codes', 'image-base64':'photo encoder data uri url embed base64'
};
let active='All',dispose=null,previousRoute='';
function draw(){
 const query=$('search').value.trim().toLowerCase();
 const visible=tools.filter(t=>(active==='All'||t.category===active)&&(!query||query.split(/\s+/).every(word=>[t.title,t.description,t.category,t.id,keywords[t.id]].join(' ').toLowerCase().includes(word))));
 $('categories').replaceChildren(...categories.map(c=>{const b=el('button','',c);b.type='button';b.setAttribute('aria-pressed',String(c===active));b.onclick=()=>{active=c;draw();[...$('categories').querySelectorAll('button')].find(x=>x.textContent===c)?.focus();};return b;}));
 const cards=visible.map(t=>{const a=el('a','tool-card');a.href='#'+t.id;a.dataset.category=t.category;const top=el('div','card-top');const icon=el('span','card-icon',iconMap[t.id]||'CC');icon.setAttribute('aria-hidden','true');top.append(icon,el('span','card-category',t.category));a.append(top,el('h3','',t.title),el('p','',t.description),el('span','card-open','Open tool'));return a;});
 $('cards').replaceChildren(...cards);$('noResults').hidden=visible.length>0;$('count').textContent=visible.length+' of '+tools.length+' tools';
}
function route(){
 const hash=location.hash.slice(1);const t=tools.find(x=>x.id===hash);
 if(dispose){try{dispose();}catch(e){console.error('Cleanup failed',e);}dispose=null;}
 $('toolContent').replaceChildren();
 $('workspace').hidden=!t;$('home').hidden=!!t;
 if(t)$('homeNav').removeAttribute('aria-current');else $('homeNav').setAttribute('aria-current','page');
 if(t){$('toolTitle').textContent=t.title;$('toolDescription').textContent=t.description;$('toolCategory').textContent=t.category+' utility';
  try{const d=t.render($('toolContent'));if(typeof d==='function')dispose=d;enhanceWorkspace($('toolContent'),t.id);}
  catch(e){$('toolContent').replaceChildren(el('p','result','Could not open this tool. Return to the catalog and try again.'));console.error(e);}
  document.title=t.title+' | CutCheck Tools';$('toolTitle').focus({preventScroll:true});scrollTo(0,0);
 }else{document.title='CutCheck Tools | Private creative utilities';draw();if(hash==='catalog'){const last=tools.some(x=>x.id===previousRoute)&&$('cards').querySelector('a[href="#'+previousRoute+'"]');if(last){last.focus({preventScroll:true});last.scrollIntoView({block:'nearest'});}else{$('toolsHeading').focus({preventScroll:true});$('catalog').scrollIntoView({block:'start'});}}else if(previousRoute)scrollTo(0,0);}
 previousRoute=hash;
}
$('search').addEventListener('input',draw);
$('reset').addEventListener('click',()=>{active='All';$('search').value='';draw();$('search').focus();});
document.querySelector('.skip').addEventListener('click',e=>{e.preventDefault();if(!$('workspace').hidden){$('toolTitle').focus();$('toolTitle').scrollIntoView({block:'start'});}else{$('toolsHeading').focus();$('catalog').scrollIntoView({block:'start'});}});
window.addEventListener('hashchange',route);route();
