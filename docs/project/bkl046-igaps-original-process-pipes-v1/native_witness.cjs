'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const {once}=require('node:events');

async function main() {
  const instructions=readline.createInterface({input:process.stdin})[Symbol.asyncIterator]();
  console.log(JSON.stringify({status:'NATIVE_WITNESS_READY',pid:process.pid}));
  const command=await instructions.next();
  const context=JSON.parse(command.value);
  const endpoint=spawn(process.execPath,[path.join(__dirname,'endpoint_fixture.cjs')],
    {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
  const finished=once(endpoint,'close');
  let diagnostic='';
  endpoint.stderr.on('data',chunk=>{diagnostic+=chunk.toString();});
  endpoint.stdio[3].end(JSON.stringify(context));
  const replies=readline.createInterface({input:endpoint.stdout})[Symbol.asyncIterator]();
  const binding=Object.fromEntries(['requestId','reservation','subjectSha256','admissionBindingSha256']
    .map(k=>[k,context.config.binding[k]]));
  let seq=0;

  async function call(action,args) {
    const frame=JSON.stringify({seq:++seq,action,arguments:args})+'\n';
    if (action==='OPEN') {
      endpoint.stdin.write(frame.slice(0,17));
      await new Promise(resolve=>setTimeout(resolve,30));
      endpoint.stdin.write(frame.slice(17));
    } else {
      endpoint.stdin.write(frame);
    }
    const read=await replies.next();
    assert(!read.done,'IGAPS_ENDPOINT_RESPONSE_ABSENT');
    const result=JSON.parse(read.value);
    assert.equal(result.seq,seq);
    assert.equal(result.ok,true);
    return result.value;
  }
  if (context.expectFailure) {
    await assert.rejects(call('OPEN',binding),/IGAPS_ENDPOINT_RESPONSE_ABSENT/);
    assert.deepEqual(await finished,[1,null]);
    assert.equal(diagnostic.trim(),context.expectFailure);
    console.log(JSON.stringify({status:'NATIVE_PEER_REFUSED',images:0,code:diagnostic.trim()}));
    await instructions.return();
    return;
  }
  assert.deepEqual(await call('OPEN',binding),binding);
  const resolved=await call('RESOLVE',{name:'manifest-scienza.json'});
  assert.equal(resolved,path.join(context.kit,'manifest-scienza.json'));
  await call('BEGIN',{});
  const manifest=JSON.parse(fs.readFileSync(path.join(context.source,'uscite.json')));
  for (const expected of manifest.images.slice(0,16)) {
    const {name,sha256}=expected;
    const base64=fs.readFileSync(path.join(context.source,name)).toString('base64');
    assert.deepEqual(await call('STAGE',{name,sha256,base64}),expected);
  }
  endpoint.stdin.end();
  assert.deepEqual(await finished,[0,null]);
  console.log(JSON.stringify({status:'NATIVE_WITNESS_DEPOSITED',images:16,requests:seq}));
  await instructions.return();
}
main().catch(error=>{console.error(error);process.exitCode=1;});
