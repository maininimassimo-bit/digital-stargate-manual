'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const crypto=require('node:crypto');
const [file,out]=process.argv.slice(2);
const bytes=fs.readFileSync(file);
const sandbox=vm.createContext({});
vm.runInContext(bytes.toString(),sandbox);
const open=sandbox.openIgapsStorageStream;
const binding={requestId:'10000000-1000-4000-9000-000000000001',
  reservation:'20000000-2000-4000-9000-000000000001',subjectSha256:'a'.repeat(64),
  admissionBindingSha256:'b'.repeat(64)};
function fake(fault='') {
  const received=[];
  let chunks=[];
  return {
    received,isRunning:true,
    set stdin(raw) {
      assert(raw.endsWith('\n'));
      const request=JSON.parse(raw);
      received.push(request);
      const answer={seq:request.seq,ok:true,value:{}};
      if (request.action==='OPEN') {
        answer.value={...binding};
        if (fault==='binding') answer.value.reservation='other';
      } else if (request.action==='RESOLVE') answer.value='O:/fixture/input.f32';
      else if (request.action==='STAGE'||request.action==='SEAL') {
        const {name,sha256,base64}=request.arguments;
        const payload=Buffer.from(base64,'base64');
        answer.value={name,sha256,bytes:payload.length};
      }
      if (fault==='sequence'&&request.seq===2) answer.seq--;
      const line=JSON.stringify(answer)+'\n';
      chunks=[line.slice(0,5),line.slice(5)];
      if (fault==='trailing'&&request.seq===2) chunks[1]+='{}\n';
      if (fault==='nonAscii'&&request.seq===2) chunks[1]+='ñ';
      if (fault==='timeout'&&request.seq===2) chunks=[];
      if (fault==='limit'&&request.seq===2) chunks=['x'.repeat(1048577)];
    },
    get stdout() {
      const chunk=chunks.shift()||'';
      return {length:chunk.length,toString:()=>chunk};
    },
    waitForDataAvailable(ms) {assert(ms>0&&ms<=5000);return chunks.length>0;}
  };
}
const test=fake();
const channel=open(test,binding);
assert.equal(channel.resolveReadOnlyInput('input.f32'),'O:/fixture/input.f32');
channel.beginExclusive();
const body=Buffer.alloc(15376);
const digest=crypto.createHash('sha256').update(body).digest('hex');
assert.equal(channel.stageExclusive('output.f32',{toBase64:()=>body.toString('base64')},digest).bytes,body.length);
const manifest=Buffer.alloc(650000,65);
const manifestSha=crypto.createHash('sha256').update(manifest).digest('hex');
assert.equal(channel.sealExclusive('uscite.json',{toBase64:()=>manifest.toString('base64')},manifestSha).bytes,manifest.length);
assert.equal(test.received.length,5);
const negatives={binding:'IGAPS_STORAGE_STREAM_BINDING',sequence:'IGAPS_STORAGE_STREAM_REPLY',
  trailing:'IGAPS_STORAGE_STREAM_TRAILING_DATA',nonAscii:'IGAPS_STORAGE_STREAM_NON_ASCII',
  timeout:'IGAPS_STORAGE_STREAM_TIMEOUT_OR_EXIT',limit:'IGAPS_STORAGE_STREAM_RESPONSE_LIMIT'};
for (const [fault,code] of Object.entries(negatives)) {
  const peer=fake(fault);
  if (fault==='binding') assert.throws(()=>open(peer,binding),new RegExp(code));
  else {
    const io=open(peer,binding);
    assert.throws(()=>io.beginExclusive(),new RegExp(code));
    assert.throws(()=>io.beginExclusive(),/IGAPS_STORAGE_STREAM_POISONED/);
  }
}
const report={clientSha256:crypto.createHash('sha256').update(bytes).digest('hex'),
  simulatedTransport:true,fragmentedResponses:true,largestVerifiedRawPayload:manifest.length,
  successfulRequests:test.received.length,negativeControls:negatives};
fs.writeFileSync(path.join(out,'riscontro-stream.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
