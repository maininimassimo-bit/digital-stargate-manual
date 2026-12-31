import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,writeFile,rm,readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
import {projectSessionPackage,projectCatalogPackages} from './session-package-transfer.mjs';
const id='2026-09-19_2026-09-20';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
async function fixture(t){
  const root=await mkdtemp(join(tmpdir(),'dsg-package-'));t.after(()=>rm(root,{recursive:true,force:true}));
  const directory=join(root,'data/sessions/2026/09',id);await mkdir(join(directory,'raw/nina'),{recursive:true});
  const bytes=Buffer.from('actual received evidence\r\n');await writeFile(join(directory,'raw/nina/log.txt'),bytes);
  const manifest={schema_version:'1.0',session_id:id,report_status:'COMPLETE',files:[{path:'raw/nina/log.txt',size_bytes:bytes.length,sha256:sha(bytes)}]};
  const save=(value=manifest)=>writeFile(join(directory,'manifest.json'),JSON.stringify(value));await save();return {root,directory,manifest,save};
}
test('complete received bytes match every manifest size and SHA',async t=>{const f=await fixture(t);const r=await projectSessionPackage(f.root,id);assert.equal(r.state,'VERIFIED');assert.equal(r.fileCount,1);assert.equal(r.verifiedFileCount,1);assert.equal(r.scope,'SESSION_DOCUMENT_PACKAGE');assert.deepEqual(Object.keys(r).sort(),['sessionId','scope','state','manifestRef','fileCount','verifiedFileCount'].sort());});
test('Windows separators preserve the same byte checks and public fields', async t=>{
  const f=await fixture(t);
  const original=await projectSessionPackage(f.root,id);
  f.manifest.files[0].path='raw\\nina\\log.txt';
  await f.save();
  assert.deepEqual(await projectSessionPackage(f.root,id),original);
  const file=join(f.directory,'raw/nina/log.txt');
  const bytes=await readFile(file);
  await writeFile(file,Buffer.alloc(bytes.length,65));
  assert.deepEqual(await projectSessionPackage(f.root,id),{...original,state:'INCOMPLETE',verifiedFileCount:0});
  await writeFile(file,bytes.subarray(0,bytes.length-1));
  assert.equal((await projectSessionPackage(f.root,id)).state,'INCOMPLETE');
  await writeFile(file,bytes);
  assert.deepEqual(await projectSessionPackage(f.root,id),original);
});
test('separator normalization cannot duplicate a file or extend the RAW scope',async t=>{
  const f=await fixture(t);
  const entry=f.manifest.files[0];
  const windows={...entry,path:'raw\\nina\\log.txt'};
  for(const path of ['raw\\..\\log.txt','raw\\nina\\..\\log.txt','raw\\\\nina\\log.txt',
      'raw\\.\\log.txt','C:\\raw\\log.txt','\\\\host\\raw\\log.txt','normalized\\session-metrics.json']){
    await f.save({...f.manifest,files:[{...entry,path}]});
    assert.equal((await projectSessionPackage(f.root,id)).state,'INVALID',path);
  }
  await f.save({...f.manifest,files:[{...windows,sha256:[entry.sha256]}]});
  assert.equal((await projectSessionPackage(f.root,id)).state,'INVALID');
  for(const files of [[windows,entry],[entry,windows],[windows,windows]]){
    await f.save({...f.manifest,files});
    assert.equal((await projectSessionPackage(f.root,id)).state,'INVALID');
  }
});
test('same-size modified bytes do not verify and recover after restoration',async t=>{const f=await fixture(t);const path=join(f.directory,'raw/nina/log.txt');const original=await readFile(path);await writeFile(path,Buffer.alloc(original.length,65));assert.equal((await projectSessionPackage(f.root,id)).state,'INCOMPLETE');await writeFile(path,original);assert.equal((await projectSessionPackage(f.root,id)).state,'VERIFIED');});
test('missing file remains incomplete and missing manifest is unavailable',async t=>{const f=await fixture(t);await rm(join(f.directory,'raw/nina/log.txt'));assert.equal((await projectSessionPackage(f.root,id)).verifiedFileCount,0);await rm(join(f.directory,'manifest.json'));assert.equal((await projectSessionPackage(f.root,id)).state,'UNAVAILABLE');});
test('cross-session identity, incomplete status, duplicate and traversal paths are rejected',async t=>{const f=await fixture(t);for(const change of [m=>m.session_id='another',m=>m.report_status='PARTIAL',m=>m.files.push({...m.files[0]}),m=>m.files[0].path='raw/../../secret']){const original=JSON.stringify(f.manifest);change(f.manifest);await f.save(f.manifest);assert.equal((await projectSessionPackage(f.root,id)).state,'INVALID');f.manifest=JSON.parse(original);await writeFile(join(f.directory,'manifest.json'),original);}});
test('empty manifest cannot attest a transfer',async t=>{const f=await fixture(t);f.manifest.files=[];await f.save();assert.equal((await projectSessionPackage(f.root,id)).state,'INVALID');});
test('null/array manifests and null inventory entries are invalid without aborting generation',async t=>{const f=await fixture(t);for(const value of [null,[],{...f.manifest,files:[null]}]){await writeFile(join(f.directory,'manifest.json'),JSON.stringify(value));assert.equal((await projectSessionPackage(f.root,id)).state,'INVALID');}await f.save();assert.equal((await projectSessionPackage(f.root,id)).state,'VERIFIED');});
const sandbox={window:{}};vm.runInNewContext(await readFile('docs/javascripts/scientific-session-transfer.js','utf8'),sandbox);const describe=sandbox.window.DSGSessionTransfer.describe;
const record={sessionId:id,scope:'SESSION_DOCUMENT_PACKAGE',state:'VERIFIED',fileCount:6,verifiedFileCount:6,manifestRef:`data/sessions/2026/09/${id}/manifest.json`};
test('view distinguishes session documents from RAW photographic transfer',()=>{const v=describe(id,{records:[record]});assert.equal(v.state,'represented');assert.match(v.detail,/6\/6.*SHA-256.*non RAW/);assert.match(v.manifestUrl,/github.com\/maininimassimo-bit/);});
test('fresh invalid/unavailable/other-session input removes prior positive claim',()=>{for(const state of ['INVALID','INCOMPLETE','UNAVAILABLE'])assert.notEqual(describe(id,{records:[{...record,state}]}).state,'represented');assert.equal(describe('2026-09-20_2026-09-21',{records:[record]}).manifestUrl,null);assert.equal(describe(id,null,'unavailable').state,'partial');});

async function reader(value,requests=[]){
  const url='https://portal.test/javascripts/scientific-data-engine.js';
  const context={window:{},document:{currentScript:{src:url}},location:{origin:'https://portal.test'},URL,AbortController,setTimeout,clearTimeout,TextDecoder,fetch:async(source,options)=>{requests.push(options);return {ok:true,url:source,body:new Response(JSON.stringify(value)).body};}};
  vm.runInNewContext(await readFile('docs/javascripts/scientific-data-engine.js','utf8'),context);
  return context.window.DSGScientificDataEngine.getSessionTransferCollection();
}
const collection={schemaVersion:'1.0',kind:'SESSION_PACKAGE_TRANSFER_PROJECTION',authority:'projection',scope:'SESSION_DOCUMENT_PACKAGE',records:[record]};
test('reader fetches fresh same-origin projection without credentials',async()=>{const requests=[];assert.equal((await reader(collection,requests)).records[0].state,'VERIFIED');assert.equal(requests[0].cache,'no-store');assert.equal(requests[0].credentials,'omit');assert.equal(requests[0].redirect,'error');});
test('reader rejects duplicate identities, contradictory verification, altered scope and unsafe links',async()=>{for(const value of [{...collection,records:[record,record]},{...collection,records:[{...record,verifiedFileCount:3}]},{...collection,scope:'RAW_IMAGES'},{...collection,records:[{...record,manifestRef:'https://evil.test'}]}])await assert.rejects(reader(value));});
test('reader accepts only counts consistent with the transfer state',async()=>{
  for(const [state,fileCount,verifiedFileCount,valid] of [
    ['VERIFIED',1,1,true],['INCOMPLETE',7,0,true],['INCOMPLETE',7,6,true],
    ['INVALID',8,0,true],['INVALID',0,0,true],['UNAVAILABLE',0,0,true],
    ['INCOMPLETE',0,0,false],['INCOMPLETE',7,7,false],['INVALID',8,1,false],
    ['UNAVAILABLE',7,0,false],['VERIFIED',0,0,false],['VERIFIED',1001,1001,false]
  ]){
    const value={...collection,records:[{...record,state,fileCount,verifiedFileCount}]};
    if(valid)assert.equal((await reader(value)).records[0].state,state);
    else await assert.rejects(reader(value),/TRANSFER_INVALID/);
  }
});
test('calendar errors invalidate a receipt even when the manifest path agrees',async()=>{
  for(const sessionId of ['2026-02-29_2026-03-01','2026-10-19_2026-10-18']){
    const manifestRef='data/sessions/'+sessionId.slice(0,4)+'/'+sessionId.slice(5,7)+'/'+sessionId+'/manifest.json';
    await assert.rejects(reader({...collection,records:[{...record,sessionId,manifestRef}]}),/TRANSFER_INVALID/);
    await assert.rejects(projectSessionPackage('.',sessionId),/Invalid session ID/);
  }
});
test('stalled gallery configuration is aborted and cannot hold a successful transfer indefinitely',async()=>{
  const context={window:{},document:{currentScript:{src:'https://portal.test/javascripts/scientific-photo-api.js'}},URL,AbortController,setTimeout:callback=>setTimeout(callback,1),clearTimeout,fetch:(_,options)=>new Promise((_,reject)=>options.signal.addEventListener('abort',()=>reject(new Error('configuration aborted')),{once:true}))};
  vm.runInNewContext(await readFile('docs/javascripts/scientific-photo-api.js','utf8'),context);
  const results=await Promise.allSettled([reader(collection),context.window.DSGPhotoApi.config()]);
  assert.equal(results[0].status,'fulfilled');assert.equal(results[0].value.records[0].state,'VERIFIED');assert.equal(results[1].status,'rejected');
});

test('catalog projection preserves incomplete packages and rejects missing or duplicate identities',async t=>{
  const f=await fixture(t);
  const session={sessionId:id};
  for(const sessions of [[],[session,session],Array(1001).fill(session)]){
    await assert.rejects(projectCatalogPackages(f.root,{sessions}));
  }
  await rm(join(f.directory,'raw/nina/log.txt'));
  const other={sessionId:'2026-09-20_2026-09-21'};
  const result=await projectCatalogPackages(f.root,{sessions:[other,session]});
  assert.deepEqual(result.records.map(r=>[r.sessionId,r.state]),[[id,'INCOMPLETE'],[other.sessionId,'UNAVAILABLE']]);
});

test('AP-014 binds history to the August package only',async t=>{
  const sid='2026-08-31_2026-09-01';
  const root=await mkdtemp(join(tmpdir(),'dsg-history-'));
  t.after(()=>rm(root,{recursive:true,force:true}));
  const folder=join('data/sessions/2026/08',sid);
  const manifest=JSON.parse(await readFile(join(folder,'manifest.json'),'utf8'));
  const [entry]=manifest.historical_derivatives;
  const receipt=await projectSessionPackage('.',sid);
  assert.equal(receipt.state,'VERIFIED');
  assert.equal(receipt.verifiedFileCount,7);
  assert.equal(receipt.fileCount,7);
  await mkdir(join(root,folder),{recursive:true});
  for(const history of [undefined,[],[entry,entry],[{...entry,revision:'wrong'}],
    [{...entry,declaration:{...entry.declaration,size_bytes:1}}]]){
    await writeFile(join(root,folder,'manifest.json'),JSON.stringify({...manifest,historical_derivatives:history}));
    assert.equal((await projectSessionPackage(root,sid)).state,'INVALID');
  }
  await mkdir(join(root,'data/sessions/2026/09',id),{recursive:true});
  await writeFile(join(root,'data/sessions/2026/09',id,'manifest.json'),JSON.stringify({...manifest,session_id:id}));
  assert.equal((await projectSessionPackage(root,id)).state,'INVALID');
});
