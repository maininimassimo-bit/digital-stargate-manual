'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {createPublisher}=require('./publish_archive.cjs');
const [o,h,source]=process.argv.slice(2);
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const actual=fs.readFileSync(source);
const archiveSha256=sha(actual);
assert.equal(archiveSha256,'bf7ad74e278f6d1d125f4f4ffdc803020f4a02cea431caa27afa940d4a2fba04');
const roots=[{role:'K_HOSTED_VM',path:o,resolved:fs.realpathSync.native(o)},
             {role:'H_PHYSICAL',path:h,resolved:fs.realpathSync.native(h)}];
const publish=createPublisher(roots);
const checks={};

function scope(n) {
  const requestId='10000000-1000-4000-9000-'+String(n).padStart(12,'0');
  const reservation='20000000-2000-4000-9000-000000000001';
  const ticket={requestId,reservation,ticketSha256:'a'.repeat(64)};
  const numeric={requestId,reservation,schema:'BKL046_IGAPS_POSTEXIT_EVIDENCE_V1',numericAccepted:true,failedPhases:0,
    releaseAuthorized:false,images:2660,comparisons:3990,archiveSha256,contextSha256:'b'.repeat(64),envelopeSha256:'c'.repeat(64)};
  return {ticket,grant:{requestId,reservation},terminal:{requestId,reservation,archivePath:source,numeric}};
}
function reject(label,reason,fn) {
  assert.throws(fn,new RegExp(reason));
  checks[label]=reason;
}
function leaf(x) {return x.ticket.requestId+'-'+x.ticket.reservation;}
const good=scope(1);
const result=publish(good);
assert.equal(result.copiesVerified,2);
assert.equal(result.readbackVerified,true);
assert.equal(result.releaseAuthorized,false);
const stored=roots.map(r=>fs.statSync(path.join(r.path,leaf(good)+'.zip'),{bigint:true}));
const repeated=createPublisher(roots)(good);
assert.deepEqual(repeated,result);
for (const i of [0,1]) {
  const replay=fs.statSync(path.join(roots[i].path,leaf(good)+'.zip'),{bigint:true});
  assert.equal(replay.ino,stored[i].ino);
  assert.equal(replay.mtimeNs,stored[i].mtimeNs);
}
const mismatch=scope(2);
mismatch.grant.reservation='20000000-2000-4000-9000-000000000002';
reject('foreignReservation','IGAPS_ARCHIVE_BINDING',()=>publish(mismatch));
assert(!fs.existsSync(path.join(o,leaf(mismatch)+'.zip')));
const mixed=scope(7);
mixed.terminal.numeric.requestId=good.ticket.requestId;
reject('foreignNumericProof','IGAPS_ARCHIVE_BINDING',()=>publish(mixed));
const phase=scope(3);
phase.terminal.numeric.failedPhases=1;
phase.terminal.numeric.numericAccepted=false;
reject('failedNumeric','IGAPS_ARCHIVE_BINDING',()=>publish(phase));
const wrong=scope(4);
wrong.terminal.numeric.archiveSha256='f'.repeat(64);
reject('wrongPin','IGAPS_ARCHIVE_SOURCE_PIN',()=>publish(wrong));
const collision=scope(5);
const other=path.join(h,leaf(collision)+'.zip');
const preexisting=Buffer.from('retained archive from other run');
fs.writeFileSync(other,preexisting,{flag:'wx'});
reject('mirrorCollision','IGAPS_ARCHIVE_READBACK_COLLISION',()=>publish(collision));
assert(fs.readFileSync(other).equals(preexisting));
assert(!fs.existsSync(path.join(o,leaf(collision)+'.receipt.json')));
assert(!fs.existsSync(path.join(h,leaf(collision)+'.receipt.json')));
reject('duplicateDevice','IGAPS_ARCHIVE_DUPLICATE_DEVICE',()=>createPublisher([
  roots[0],{...roots[0],role:'H_PHYSICAL'}]));
const tampered=scope(6);
publish(tampered);
const damaged=path.join(h,leaf(tampered)+'.zip');
const copy=Buffer.from(actual);
copy[16]^=1;
fs.writeFileSync(damaged,copy);
reject('changedAfterReceipt','IGAPS_ARCHIVE_READBACK_COLLISION',()=>publish(tampered));
assert.equal(sha(fs.readFileSync(damaged)),sha(copy));
assert.equal(sha(fs.readFileSync(path.join(h,leaf(good)+'.zip'))),archiveSha256);
fs.writeFileSync(path.join(o,'riepilogo.json'),JSON.stringify({
  distinctDevices:true,realStorageReadback:true,verifiedPayloadBytes:actual.length,
  verifiedArchiveSha256:archiveSha256,idempotentExplicitReadback:true,
  negativeControls:checks,replicaArchiveContext:true,releaseRequested:false
},null,2)+'\n',{flag:'wx'});
