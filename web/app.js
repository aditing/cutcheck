'use strict';
const $=id=>document.getElementById(id);
const ids=['srt','video','demo','duration','cps','mincue','portrait','codec','audio','inpoint','length','preview','status','result','stats','mediaInfo','issues','saveReport','map','counts','mapping','saveSrt','clip','filters','busy','empty','clearSrt','clearVideo','clearRow','picture','saveCsv','player','playerCard','playState','delivery','fps','maxlines','linechars','captionTools','saveVtt','saveText'];
const ui=Object.fromEntries(ids.map(k=>[k,$(k)]));
const token=document.querySelector('meta[name="cutcheck-token"]').content;
const example='1\n00:00:10,000 --> 00:00:12,500\nThis starts before the clip.\n\n2\n00:00:13,000 --> 00:00:15,000\nअब यह सही समय पर है।\n\n3\n00:00:18,500 --> 00:00:21,000\nThis ends after the clip.\n';
const state={report:null,name:'captions',generation:0,demo:null,mediaFile:null,mediaPromise:null,audioFile:null,audioPromise:null,filter:'all'};
function el(tag,cls,txt){const x=document.createElement(tag);if(cls)x.className=cls;if(txt!=null)x.textContent=txt;return x;}
function show(msg,tone='idle'){
 ui.status.textContent=msg;ui.status.parentElement.dataset.tone=tone;
 ui.busy.hidden=tone!=='busy';ui.result.setAttribute('aria-busy',String(tone==='busy'));
}
function invalidate(){state.generation++;state.report=null;ui.map.hidden=true;ui.result.hidden=true;ui.empty.hidden=true;state.filter='all';return state.generation;}
function displayName(kind,override){
 const file=ui[kind].files[0],demo=kind==='srt'&&state.demo;
 const drop=$(kind+'Drop');$(kind+'Action').textContent=(file||demo)?'Replace file':'Choose file';
 drop.classList.toggle('selected',!!(file||demo));drop.classList.toggle('invalid',['Needs attention','Not added'].includes(override));
 $(kind+'Desc').textContent=file?file.name:(demo?'Example episode.srt':(kind==='srt'?'Drop a subtitle file here':'Drop an exported video here'));
 $(kind+'Badge').textContent=override||(file?'Selected':(demo?'Demo loaded':'Optional'));
 ui.clearSrt.hidden=!(ui.srt.files[0]||state.demo);ui.clearVideo.hidden=!ui.video.files[0];ui.clearRow.hidden=ui.clearSrt.hidden&&ui.clearVideo.hidden;
}
function clearDemo(){if(state.demo){state.demo=null;ui.duration.value='';ui.inpoint.value='';ui.length.value='';}}
async function post(path,body,type){
 const resp=await fetch(path,{method:'POST',headers:{'Content-Type':type,'X-CutCheck':token},body});
 const r=await resp.json();if(!resp.ok)throw Error(r.error||'Could not process the selected files.');return r;
}
function mediaDetails(f){
 if(!f){state.mediaFile=null;state.mediaPromise=null;return null;}
 if(f.size>256*1024*1024)throw Error('This video exceeds 256 MiB. Remove it or use the CLI for larger exports.');
 if(f!==state.mediaFile||!state.mediaPromise){state.mediaFile=f;state.mediaPromise=post('/probe',f,'application/octet-stream').catch(e=>{if(state.mediaFile===f)state.mediaPromise=null;throw e;});}
 return state.mediaPromise;
}
function audioDetails(f){
 if(!f||!ui.audio.checked)return null;
 if(f!==state.audioFile||!state.audioPromise){state.audioFile=f;state.audioPromise=post('/audio',f,'application/octet-stream').catch(e=>{if(state.audioFile===f)state.audioPromise=null;throw e;});}
 return state.audioPromise;
}
let pictureFile=null,picturePromise=null;
function pictureDetails(f){
 if(!f||!ui.picture.checked)return null;
 if(pictureFile!==f||!picturePromise){pictureFile=f;picturePromise=post('/picture',f,'application/octet-stream').catch(e=>{if(pictureFile===f)picturePromise=null;throw e;});}
 return picturePromise;
}
let localFile=null,localUrl=null,canPreview=false;
function refreshPlayer(file){
 if(file===localFile)return;
 ui.player.pause();ui.player.removeAttribute('src');ui.player.load();
 if(localUrl)URL.revokeObjectURL(localUrl);localUrl=null;localFile=file||null;canPreview=false;ui.playerCard.hidden=!file;
 if(file){ui.playState.textContent='Checking local playback support…';localUrl=URL.createObjectURL(file);ui.player.src=localUrl;ui.player.load();}
}
ui.player.addEventListener('loadedmetadata',()=>{if(!localUrl||ui.player.currentSrc!==localUrl)return;canPreview=Number.isFinite(ui.player.duration)&&ui.player.duration>0;ui.playState.textContent=canPreview?'Ready to review locally.':'Duration unavailable. Use the timestamps in your editor.';if(state.report)findings();});
ui.player.addEventListener('error',()=>{if(!localUrl||ui.player.currentSrc!==localUrl)return;canPreview=false;ui.playState.textContent='This browser cannot play the selected export. Use the timestamps or CSV checklist in your editor; the file is unchanged.';if(state.report)findings();});
ui.player.addEventListener('seeked',()=>{if(canPreview&&localUrl===ui.player.currentSrc)ui.playState.textContent='Reviewing '+time(Math.round(ui.player.currentTime*1000))+'.';});
function seekTo(ms){
 if(!canPreview||ms<0||ms>=ui.player.duration*1000)return;
 try{ui.player.pause();ui.player.currentTime=ms/1000;ui.playState.textContent='Reviewing '+time(ms)+'. Press play to listen and watch.';
 ui.player.scrollIntoView({block:'nearest'});ui.player.focus({preventScroll:true});}
 catch{ui.playState.textContent='This browser could not seek here. Use '+time(ms)+' in your editor.';}
}
window.addEventListener('pagehide',()=>{if(localUrl)URL.revokeObjectURL(localUrl);});
function time(n){if(n==null)return 'unknown';let ms=n%1000,t=Math.floor(n/1000),s=t%60,m=Math.floor(t/60)%60,h=Math.floor(t/3600);return [h,m,s].map(k=>String(k).padStart(2,'0')).join(':')+'.'+String(ms).padStart(3,'0');}
function findings(){
 const data=state.report;if(!data)return;
 for(const b of ui.filters.querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.level===state.filter));
 const items=data.findings.filter(f=>state.filter==='all'||f.level===state.filter);
 const nodes=items.slice(0,50).map(f=>{
  const row=el('li','finding'),top=el('div','issue-labels');
  top.append(el('span','level '+f.level,f.level==='error'?'Error':'Warning'),el('span','location',f.cue?'Cue '+f.cue:'Export'));
  if(Number.isFinite(f.at_ms)){
    if(canPreview&&f.at_ms>=0&&f.at_ms<ui.player.duration*1000){
     const b=el('button','seek',time(f.at_ms));b.type='button';b.setAttribute('aria-label','Seek preview to '+time(f.at_ms));b.onclick=()=>seekTo(f.at_ms);top.append(b);
    }else{top.append(el('span','stamp',time(f.at_ms)));if(canPreview&&f.at_ms>=ui.player.duration*1000)top.append(el('span','stamp-note','Outside export'));}
    if(Number.isFinite(f.end_ms))top.append(el('span','stamp','to '+time(f.end_ms)));
  }
  row.append(top,el('p','',f.message));return row;
 });
 if(!nodes.length)nodes.push(el('li','none',state.filter==='all'?'No findings in the enabled checks.':('No '+state.filter+' findings.')));
 if(items.length>50)nodes.push(el('li','none','Showing 50; all findings are in the downloadable report.'));
 ui.issues.replaceChildren(...nodes);
}
ui.filters.addEventListener('click',e=>{const b=e.target.closest('button');if(b){state.filter=b.dataset.level;findings();}});
function render(data,isClip){
 state.report=data;ui.result.hidden=false;ui.empty.hidden=true;
 ui.stats.replaceChildren(...[[data.caption_checked?data.valid_cues:'—',data.caption_checked?'Timed cues':'Captions not checked','idle'],[data.errors,'Errors','error'],[data.warnings,'Warnings','warning']].map(([n,label,tone])=>{const div=el('div','stat');div.dataset.tone=n?tone:'idle';div.append(el('strong','',n),document.createTextNode(label));return div;}));
 let m=data.media;
 ui.mediaInfo.textContent=m?('Export: '+m.width+'×'+m.height+' coded · '+m.orientation+' display · '+(m.video_codec||'no video')+' / '+(m.audio_codec||'no audio')+' · '+time(m.duration_ms)):('Subtitle only'+(data.duration_ms?' · timeline '+time(data.duration_ms):' · bounds not checked without export duration'));
 if(m?.display_width&&m?.display_height)ui.mediaInfo.textContent+=' · '+m.display_width+'×'+m.display_height+' display dimensions';
 if(m?.avg_fps)ui.mediaInfo.textContent+=' · average '+m.avg_fps.toFixed(3)+' fps';
 if(m?.audio_sample_rate)ui.mediaInfo.textContent+=' · '+m.audio_sample_rate+' Hz';
 if(m?.audio_channels)ui.mediaInfo.textContent+=' · '+m.audio_channels+' audio channel(s)';
 ui.captionTools.hidden=!data.caption_exports||data.errors>0;
 if(data.picture_check){const c=data.picture_check;ui.mediaInfo.textContent+=' · picture scan '+time(c.start_ms)+'–'+time(c.end_ms)+' ('+c.frames+' frames)';}
 if(data.audio_checked)ui.mediaInfo.textContent+=' · audio signal scan complete (not a speech check)';
 findings();
 show((isClip?'New clip captions':data.caption_checked?'Original captions':'Video export')+' checked. '+(data.errors?'Review the errors before delivery.':(data.warnings?'Review the warnings.':'No issues found in these checks.')),data.errors?'error':data.warnings?'warning':'good');
 if(isClip){
  ui.map.hidden=false;const c=data.counts;ui.counts.textContent=c.kept+' kept and rebased · '+c.clipped+' trimmed at a boundary · '+c.excluded+' outside the clip.';
  const lines=data.details.slice(0,100).map(x=>'Cue '+x.source_cue+' · '+x.action+' · '+time(x.old_start)+' to '+time(x.old_end)+(x.new_start==null?'':' → '+time(x.new_start)+' to '+time(x.new_end)));
  if(data.details.length>100)lines.push('Showing the first 100; full mapping is in the QA report.');
  ui.mapping.replaceChildren(...lines.map(t=>el('li','',t)));ui.saveSrt.disabled=!data.output||data.errors>0;
  if(data.errors)ui.counts.textContent+=' Download is disabled until the remaining errors are resolved.';
 }
}
function problem(k,f){
 if(!f)return '';
 const suffix=k==='srt'?/\.srt$/i:/\.(mp4|m4v|mov|mkv|webm)$/i;
 if(!suffix.test(f.name))return k==='srt'?'Choose a UTF-8 .srt subtitle file.':'Choose an MP4, MOV, M4V, MKV or WebM video.';
 if(!f.size)return 'This file is empty. Choose another file.';
 if(f.size>(k==='srt'?2:256)*1024*1024)return k==='srt'?'Use a subtitle file no larger than 2 MiB.':'This video exceeds 256 MiB. Use the CLI for larger videos.';
 return '';
}
async function audit(rebase=false){
 const gen=invalidate(),f=ui.srt.files[0],video=ui.video.files[0];
 displayName('srt');displayName('video');refreshPlayer(video||null);
 for(const [k,file] of [['srt',f],['video',video]]){const msg=problem(k,file);if(msg){displayName(k,'Needs attention');$(k+'Desc').textContent=file.name+' · '+msg;show(msg,'error');return;}}
 if(!f&&!state.demo&&!video){ui.empty.hidden=false;show('Waiting for a subtitle track or video.');return;}
 if(rebase&&!f&&!state.demo){ui.empty.hidden=false;show('Choose a subtitle track before using clip timing.','error');return;}
 let phase='srt';
 try{
  if(f&&f.size>2*1024*1024)throw Error('Choose a subtitle file no larger than 2 MiB.');
  if(f||state.demo){show('Reading the subtitle track…','busy');displayName('srt','Reading…');}
  let srt=state.demo;if(f){let buf=await f.arrayBuffer();try{srt=new TextDecoder('utf-8',{fatal:true}).decode(buf);}catch{throw Error('This subtitle file is not UTF-8. Save a UTF-8 copy and choose it again.');}}
  if(gen!==state.generation)return;
  if(f||state.demo)displayName('srt',state.demo?'Demo loaded':'Loaded');phase='video';
  if(video){show('Inspecting the exported video…','busy');displayName('video','Checking…');}
  let media=await mediaDetails(video);if(gen!==state.generation)return;
  if(video)displayName('video','Inspected');
  let sound=null,audioNotice=null;
  if(ui.audio.checked&&video){
   show('Scanning the audio mix for near-silence…','busy');
   try{sound=await audioDetails(video);}catch(e){audioNotice=e.message;}
  }
  if(gen!==state.generation)return;
  let pictureData=null,pictureNotice=null;
  if(ui.picture.checked&&video){show('Checking every video frame for black and frozen intervals…','busy');try{pictureData=await pictureDetails(video);}catch(e){pictureNotice=e.message;}}
  if(gen!==state.generation)return;phase='audit';
  show(rebase?'Checking the new clip timeline…':srt!==null?'Checking caption timing…':'Checking delivery metadata…','busy');
  state.name=f?f.name.replace(/\.srt$/i,''):state.demo?'example':video.name.replace(/\.[^.]+$/,'');
  let duration=rebase?(ui.length.value.trim()||media?.duration_ms||ui.duration.value.trim()):(media?.duration_ms||ui.duration.value.trim());
  let payload={srt,sound,mode:rebase?'rebase':'audit',duration,media,inpoint:ui.inpoint.value.trim(),max_cps:ui.cps.value,min_cue_ms:ui.mincue.value,portrait:ui.portrait.checked,web_compat:ui.codec.checked,max_lines:ui.maxlines.value,max_line_chars:ui.linechars.value,delivery_profile:ui.delivery.value,delivery_fps:ui.fps.value,export_captions:true};
  let data=await post('/audit',JSON.stringify(payload),'application/json');
  if(pictureData){data.picture_check=pictureData.coverage;data.findings.push(...pictureData.findings);data.warnings+=pictureData.findings.length;}
  if(ui.picture.checked&&!video)pictureNotice='Select a video to run this check.';
  if(pictureNotice){data.findings.push({level:'warning',code:'picture_check_unavailable',message:'Picture check not completed: '+pictureNotice});data.warnings++;}
  if(ui.audio.checked&&!video)audioNotice='Select a video to run this check.';
  if(audioNotice){data.findings.push({level:'warning',code:'audio_check_unavailable',message:'Optional signal check unavailable: '+audioNotice});data.warnings++;}
  if(gen===state.generation)render(data,rebase);
 }catch(e){if(gen===state.generation){if(phase==='srt'||phase==='video')displayName(phase,'Needs attention');show(e.message,'error');}}
}
ui.srt.addEventListener('change',()=>{clearDemo();audit();});
for(const x of ['video','duration','cps','mincue','portrait','codec','audio','picture','delivery','fps','maxlines','linechars'])ui[x].addEventListener('change',()=>audit());
ui.clearSrt.addEventListener('click',()=>{ui.srt.value='';clearDemo();audit();ui.srt.focus();});
ui.clearVideo.addEventListener('click',()=>{ui.video.value='';state.audioFile=null;state.audioPromise=null;audit();ui.video.focus();});
for(const k of ['srt','video']){
 const zone=$(k+'Drop');for(const t of ['dragenter','dragover'])zone.addEventListener(t,e=>{e.preventDefault();zone.classList.add('drag');});
 zone.addEventListener('dragleave',()=>zone.classList.remove('drag'));
 zone.addEventListener('drop',e=>{
  e.preventDefault();zone.classList.remove('drag');
  const fs=e.dataTransfer?.files;
  if(!fs?.length)return;
  if(fs.length!==1||!(k==='srt'?/\.srt$/i:/\.(mp4|m4v|mov|mkv|webm)$/i).test(fs[0].name)){
    invalidate();const msg='Drop one '+(k==='srt'?'UTF-8 .srt file':'MP4, MOV, M4V, MKV or WebM video')+' in this area.';displayName(k,'Not added');$(k+'Desc').textContent='Not added: '+fs[0].name;show(msg,'error');return;
  }
  try{ui[k].files=fs;ui[k].dispatchEvent(new Event('change',{bubbles:true}));}
  catch{invalidate();show('This browser cannot drop the file here. Choose it with the file picker instead.','error');}
 });
}
for(const x of ['inpoint','length'])ui[x].addEventListener('input',()=>{invalidate();show('Clip settings changed. Preview to check the new captions.');});
ui.preview.addEventListener('click',()=>audit(true));
ui.demo.addEventListener('click',()=>{ui.srt.value='';ui.video.value='';ui.audio.checked=false;ui.picture.checked=false;ui.duration.value='8000';ui.inpoint.value='00:00:11.000';ui.length.value='8000';state.demo=example;ui.clip.open=true;audit();});
function save(text,type,name){const u=URL.createObjectURL(new Blob([text],{type}));const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);}
ui.saveReport.addEventListener('click',()=>{if(state.report){const {output,caption_exports,...meta}=state.report;save(JSON.stringify(meta,null,2)+'\n','application/json',state.name+'.qa.json');}});
ui.saveVtt.addEventListener('click',()=>{if(state.report?.caption_exports&&!state.report.errors)save(state.report.caption_exports.vtt,'text/vtt;charset=utf-8',state.name+'.vtt');});
ui.saveText.addEventListener('click',()=>{if(state.report?.caption_exports&&!state.report.errors)save(state.report.caption_exports.transcript,'text/plain;charset=utf-8',state.name+'.transcript.txt');});
ui.saveSrt.addEventListener('click',()=>{if(state.report?.output&&!state.report.errors)save(state.report.output,'application/x-subrip;charset=utf-8',state.name+'.clip.srt');});

const steps={black_interval:'Inspect cut or fade',trailing_black:'Check export ending',leading_black:'Check export opening',all_black_picture:'Review whole picture',frozen_picture:'Check still or freeze',quiet_during_caption:'Listen to indicated mix',past_video_end:'Check caption bounds',reading_pace:'Review reading pace',short_cue:'Review display time',too_many_lines:'Review caption layout',long_caption_line:'Review caption line length',delivery_dimensions:'Check export dimensions',delivery_fps:'Check average frame rate',delivery_dimensions_unknown:'Verify dimensions in editor',delivery_fps_unknown:'Verify frame rate in editor',quiet_audio:'Listen to indicated mix',picture_check_unavailable:'Review picture in editor',audio_check_unavailable:'Review audio in editor'};
function checklist(data){
 const rows=[['severity','code','start_time','end_time','cue','action']];
 for(const f of data.findings){
  const code=/^[a-z][a-z0-9_]{0,63}$/.test(f.code)?f.code:'review';
  rows.push([f.level==='error'?'error':'warning',code,Number.isInteger(f.at_ms)&&f.at_ms>=0?time(f.at_ms):'',Number.isInteger(f.end_ms)&&f.end_ms>=0?time(f.end_ms):'',Number.isInteger(f.cue)&&f.cue>0?String(f.cue):'',steps[code]||'Review in editor']);
 }
 return rows.map(r=>r.join(',')).join('\r\n')+'\r\n';
}
ui.saveCsv.addEventListener('click',()=>{if(state.report)save(checklist(state.report),'text/csv;charset=utf-8','cutcheck-checklist.csv');});
