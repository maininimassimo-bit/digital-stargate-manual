'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const readline=require('node:readline');
const {connect}=require('./lease_channel.cjs');

async function main() {
  const io=readline.createInterface({input:process.stdin})[Symbol.asyncIterator]();
  const initial=await io.next();
  const {config,root,kit,source,storagePath}=JSON.parse(initial.value);
  const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
  assert.equal(digest(fs.readFileSync(storagePath)),'784bb24cec7eb0c609dcbe5547b547e6c4a8adea46238f21dc0a497e5be66ebf');
  const {createStorage}=require(storagePath);
  const channel=connect(config);
  try {
    const storage=createStorage({root,kit,admission:config.binding,verifyCurrent:channel.verifyCurrent});
    storage.beginExclusive();
    const inventory=JSON.parse(fs.readFileSync(path.join(source,'uscite.json')));
    function stage(item) {
      return storage.stageExclusive(item.name,fs.readFileSync(path.join(source,item.name)),item.sha256);
    }
    const staged=inventory.images.slice(0,32);
    for (const item of staged) assert.deepEqual(stage(item),item);
    console.log(JSON.stringify({status:'STAGED_UNDER_LIVE_R4'}));
    const next=await io.next();
    assert.equal(next.value,'observe-exit');
    assert.throws(()=>stage(inventory.images[32]),/ORIGINAL_PROCESS_NOT_LIVE/);
    assert.throws(()=>stage(inventory.images[32]),/IGAPS_STORAGE_STATE/);
    assert.throws(()=>channel.verifyCurrent(),/LEASE_CHANNEL_FAILED/);
    const request=path.join(root,config.binding.requestId);
    assert.deepEqual(fs.readdirSync(path.join(request,'numerical')),staged.map(row=>row.name).sort());
    assert(!fs.existsSync(path.join(request,'numerical-seal.json')));
    console.log(JSON.stringify({status:'REFUSED_AFTER_EXIT',retainedImages:staged.length,sealPresent:false}));
  } finally {
    channel.close();
    await io.return();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
