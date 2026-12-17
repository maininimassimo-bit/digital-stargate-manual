'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const {once}=require('node:events');
const {bindingKeys}=require('./aperture_store.cjs');

async function main() {
  const commands=readline.createInterface({input:process.stdin})[Symbol.asyncIterator]();
  console.log(JSON.stringify({status:'NATIVE_WITNESS_READY',pid:process.pid}));
  const command=await commands.next();
  const scope=JSON.parse(command.value);
  const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
  const binding=Object.fromEntries(bindingKeys.map(key=>[key,scope.config.binding[key]]));
  const endpoint=spawn(process.execPath,[path.join(__dirname,'endpoint_fixture.cjs')],
    {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
  const finished=once(endpoint,'close');
  let diagnostic='';
  endpoint.stderr.on('data',chunk=>{diagnostic=(diagnostic+chunk).slice(-8192);});
  endpoint.stdio[3].end(JSON.stringify(scope));
  const responses=readline.createInterface({input:endpoint.stdout})[Symbol.asyncIterator]();
  let seq=0;
  async function call(action,args) {
    const frame=JSON.stringify({seq:++seq,action,arguments:args})+'\n';
    if(action==='OPEN') {
      endpoint.stdin.write(frame.slice(0,17));
      await new Promise(resolve=>setTimeout(resolve,30));
      endpoint.stdin.write(frame.slice(17));
    } else endpoint.stdin.write(frame);
    const next=await responses.next();
    assert(!next.done,'IGAPS_APERTURE_FIXTURE_NO_RESPONSE');
    const result=JSON.parse(next.value);
    assert.equal(result.seq,seq);
    assert.equal(result.ok,true);
    return result.value;
  }
  if(scope.expectedFailure) {
    await assert.rejects(call('OPEN',binding),/IGAPS_APERTURE_FIXTURE_NO_RESPONSE/);
    assert.deepEqual(await finished,[1,null]);
    assert(diagnostic.trim().endsWith(scope.expectedFailure),diagnostic);
    console.log(JSON.stringify({status:'APERTURE_PEER_REFUSED',code:scope.expectedFailure}));
  } else {
    assert.deepEqual(await call('OPEN',binding),binding);
    const manifest=await call('MANIFEST',{sha256:binding.inputManifestSha256});
    assert.equal(manifest.sha256,binding.inputManifestSha256);
    const kernel=path.join(scope.inputRoot,'aperture_kernel.js');
    assert.equal(sha(fs.readFileSync(kernel)),'52105dfc1ea125a828630414f7cb8f79a620b52694785e807f6ed225cbf4b7fc');
    const {bkl046ApertureFluxV1}=require(kernel);
    const results=[];
    for(const expected of manifest.value.cases) {
      const response=await call('CASE',expected);
      assert.equal(response.value.id,expected.id);
      assert.equal(response.sha256,expected.sha256);
      const {A,B}=response.value;
      const row={id:expected.id,fluxA:bkl046ApertureFluxV1(A,248),fluxB:bkl046ApertureFluxV1(B,248)};
      results.push(await call('STAGE',row));
    }
    const seal=await call('SEAL',{inputManifestSha256:manifest.sha256,caseCount:results.length,cases:results});
    assert.equal(seal.caseCount,562);
    endpoint.stdin.end();
    assert.deepEqual(await finished,[0,null]);
    console.log(JSON.stringify({status:'APERTURE_WITNESS_SEALED',requests:seq,seal}));
  }
  assert((await commands.next()).done);
}
main().catch(error=>{console.error(error);process.exitCode=1;});
