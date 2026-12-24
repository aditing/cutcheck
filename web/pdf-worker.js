// Single-use worker. Fixed paths in volatile WASM memory; no names or passwords go in URLs or logs.
import createQpdf from './vendor/qpdf/qpdf.mjs';
self.onmessage = async ({data}) => {
  const fail=code=>self.postMessage({code});
  const {bytes,password}=data;
  if (!(bytes instanceof ArrayBuffer)||bytes.byteLength>20*1024*1024||typeof password!=='string'||!password||password.includes('\0'))return fail('invalid');
  let inspection='',wrong=false,inspectionMode=true,overflow=false;
  try {
    // Reuse compiled code, never reuse engine state between inspection and export.
    const response=await fetch(new URL('./vendor/qpdf/qpdf.wasm',import.meta.url),{credentials:'omit',referrerPolicy:'no-referrer'});
    if(!response.ok)return fail('engine');
    const compiled=await WebAssembly.compile(await response.arrayBuffer());
    async function instance(){
      let reject;
      const failed=new Promise((_,r)=>{reject=r;});
      return Promise.race([failed,createQpdf({thisProgram:'qpdf',
        instantiateWasm(imports,ready){WebAssembly.instantiate(compiled,imports).then(i=>ready(i,compiled),reject);return {};},
      print:line=>{if(!inspectionMode||overflow)return;if(inspection.length+line.length>500000){overflow=true;return;}inspection+=line+'\n';},
      printErr:line=>{if(/invalid password/i.test(line))wrong=true;}})]);
    }
    function invoke(q,args){try{return q.callMain(args)??0;}catch(e){if(typeof e?.status==='number')return e.status;throw e;}}
    let q=await instance();
    q.FS.writeFile('/input.pdf',new Uint8Array(bytes));
    const auth=['--suppress-password-recovery','--password='+password];
    const status=invoke(q,[...auth,'--json','--json-key=encrypt','--json-key=acroform','/input.pdf']);
    if (status!==0||overflow) return fail(wrong?'password':'invalid');
    const state=JSON.parse(inspection); inspection='';inspectionMode=false;
    const enc=state.encrypt;
    if(enc?.encrypted===false)return fail('plain');
    if(enc?.encrypted!==true || (enc.ownerpasswordmatched!==true && enc.userpasswordmatched!==true))return fail('invalid');
    const expected=['accessibility','extract','modify','modifyannotations','modifyassembly','modifyforms','modifyother','printhigh','printlow'];
    if(!enc.ownerpasswordmatched && !expected.every(k=>enc.capabilities?.[k]===true))return fail('restricted');
    if(!Array.isArray(state.acroform?.fields))return fail('invalid');
    if(state.acroform.fields.some(f=>f.fieldtype==='/Sig'))return fail('signed');
    q=null; q=await instance();q.FS.writeFile('/input.pdf',new Uint8Array(bytes));
    if(invoke(q,[...auth,'--decrypt','/input.pdf','/output.pdf'])!==0)return fail('invalid');
    const output=q.FS.readFile('/output.pdf');self.postMessage({output:output.buffer},[output.buffer]);
  }catch{fail(wrong?'password':'invalid');}
};
