'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const readline=require('node:readline');
const {connect}=require('./lease_channel.cjs');
const {fixture}=require('./mock_pjsr.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

async function main() {
  const io=readline.createInterface({input:process.stdin})[Symbol.asyncIterator]();
  const initial=await io.next();
  const {config,root,kit,source,storagePath}=JSON.parse(initial.value);
  assert.equal(sha(fs.readFileSync(storagePath)),'784bb24cec7eb0c609dcbe5547b547e6c4a8adea46238f21dc0a497e5be66ebf');
  const {createStorage}=require(storagePath);
  const channel=connect(config);
  let checks=0;
  try {
    const admitted=createStorage({root,kit,admission:config.binding,verifyCurrent() {
      checks++;
      return channel.verifyCurrent();
    }});
    const adapterStorage={
      resolveReadOnlyInput:admitted.resolveReadOnlyInput,
      beginExclusive:admitted.beginExclusive,
      stageExclusive:(name,bytes,digest)=>admitted.stageExclusive(name,bytes.raw,digest),
      sealExclusive:(name,bytes,digest)=>admitted.sealExclusive(name,bytes.raw,digest)
    };
    const runtime=fixture('unused',undefined,adapterStorage);
    assert.equal(runtime.run().stagedImages,2660);
    assert.deepEqual(runtime.counts,{fileOpened:533,fileClosed:533,imageCreated:3192,imageFreed:3192,sealed:0});
    assert.equal(runtime.retained.resources.length,0);
    const box=path.join(root,config.binding.requestId);
    const output=path.join(box,'numerical');
    const inventory=fs.readFileSync(path.join(output,'uscite.json'));
    const seal=JSON.parse(fs.readFileSync(path.join(box,'numerical-seal.json')));
    assert.equal(seal.manifestSha256,sha(inventory));
    assert.equal(seal.bindingSha256,sha(fs.readFileSync(path.join(box,'binding.json'))));
    assert.equal(seal.images,2660);
    assert.equal(fs.readdirSync(output).length,2661);
    const original=JSON.parse(fs.readFileSync(path.join(source,'uscite.json')));
    assert.deepEqual(JSON.parse(inventory),original);
    console.log(JSON.stringify({status:'STAGED_UNDER_LIVE_R4',checks,sealedImages:seal.images,
                                inventorySha256:sha(inventory),output}));
    const next=await io.next();
    assert.equal(next.value,'observe-exit');
    assert.throws(()=>channel.verifyCurrent(),/ORIGINAL_PROCESS_NOT_LIVE/);
    assert.throws(()=>channel.verifyCurrent(),/LEASE_CHANNEL_FAILED/);
    console.log(JSON.stringify({status:'REFUSED_AFTER_EXIT',retainedImages:2660,sealPresent:true}));
  } finally {
    channel.close();
    await io.return();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
