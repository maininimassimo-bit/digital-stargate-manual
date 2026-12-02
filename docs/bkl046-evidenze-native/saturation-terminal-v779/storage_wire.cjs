'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
const limit=1048576;
const header=/^[\x20-\x7e]+$/;
const digest=/^[a-f0-9]{64}$/;
const bindingKeys=['requestId','reservation','subjectSha256','admissionBindingSha256'];

function fields(value,keys) {
  return value&&typeof value==='object'&&!Array.isArray(value)&&
    Object.keys(value).length===keys.length&&keys.every(k=>Object.hasOwn(value,k));
}

function createStorageProtocol(storage,binding) {
  const fixed=Object.freeze(Object.fromEntries(bindingKeys.map(k=>[k,binding[k]])));
  let seq=0, state='NEW';
  return function handle(line) {
    if (state==='FAILED'||state==='SEALED') throw Error('IGAPS_SUPERVISOR_STREAM_TERMINAL');
    try {
      assert(typeof line==='string'&&line.length<=limit&&header.test(line),'IGAPS_SUPERVISOR_FRAME');
      const request=JSON.parse(line);
      assert(fields(request,['seq','action','arguments'])&&request.seq===++seq,
        'IGAPS_SUPERVISOR_SEQUENCE');
      const value=request.arguments;
      let result;
      if (request.action==='OPEN') {
        assert(state==='NEW'&&fields(value,bindingKeys)&&bindingKeys.every(k=>value[k]===fixed[k]),
          'IGAPS_SUPERVISOR_STREAM_BINDING');
        state='BOUND';
        result=fixed;
      } else if (request.action==='RESOLVE') {
        assert((state==='BOUND'||state==='OPEN')&&fields(value,['name'])&&typeof value.name==='string',
          'IGAPS_SUPERVISOR_RESOLVE');
        result=storage.resolveReadOnlyInput(value.name);
        assert(path.isAbsolute(result),'IGAPS_SUPERVISOR_ABSOLUTE_PATH');
      } else if (request.action==='BEGIN') {
        assert(state==='BOUND'&&fields(value,[]),'IGAPS_SUPERVISOR_BEGIN');
        storage.beginExclusive();
        state='OPEN';
      } else if (request.action==='STAGE'||request.action==='SEAL') {
        assert(state==='OPEN'&&fields(value,['name','sha256','base64'])&&
          typeof value.base64==='string'&&typeof value.name==='string'&&
          typeof value.sha256==='string'&&digest.test(value.sha256),'IGAPS_SUPERVISOR_PAYLOAD');
        const raw=Buffer.from(value.base64,'base64');
        assert(raw.length>0&&raw.toString('base64')===value.base64,'IGAPS_SUPERVISOR_BASE64');
        if (request.action==='STAGE') {
          assert(raw.length===15376,'IGAPS_SUPERVISOR_PLANE_SIZE');
          result=storage.stageExclusive(value.name,raw,value.sha256);
        } else {
          result=storage.sealExclusive(value.name,raw,value.sha256);
          state='SEALED';
        }
      } else throw Error('IGAPS_SUPERVISOR_ACTION');
      return JSON.stringify({seq,ok:true,value:result})
        .replace(/[^\x20-\x7e]/g,char=>'\\u'+char.charCodeAt(0).toString(16).padStart(4,'0'));
    } catch (error) {
      state='FAILED';
      throw error;
    }
  };
}

module.exports={createStorageProtocol};
