'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {claims}=require('./enrollment_claim.cjs');
const {bridge}=require('./admission_bridge.cjs');
const {prepare}=require('./authority.cjs');

const hex=/^[a-f0-9]{64}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function stageTicket(directory,packet,pin) {
  assert(path.isAbsolute(directory)&&fs.realpathSync.native(directory)===path.normalize(directory)&&
    fs.lstatSync(directory).isDirectory(),'IGAPS_LAUNCH_TICKET_ROOT');
  assert(Buffer.isBuffer(packet)&&packet.length<=32768&&sha(packet)===pin,'IGAPS_LAUNCH_TICKET_PIN');
  const target=path.join(directory,'ticket.json');
  const fd=fs.openSync(target,'wx');
  try {
    fs.writeFileSync(fd,packet);
    fs.fsyncSync(fd);
  } finally {
    fs.closeSync(fd);
  }
  const check=fs.lstatSync(target);
  assert(check.isFile()&&!check.isSymbolicLink()&&check.nlink===1&&
    fs.readFileSync(target).equals(packet),'IGAPS_LAUNCH_TICKET_READBACK');
  // Publish readiness only after the exclusively written ticket is durable and reread.
  const ready=path.join(directory,'ticket.ready');
  const signal=fs.openSync(ready,'wx');
  try {
    fs.fsyncSync(signal);
  } finally {
    fs.closeSync(signal);
  }
  const marker=fs.lstatSync(ready);
  assert(marker.isFile()&&!marker.isSymbolicLink()&&marker.nlink===1&&marker.size===0,
    'IGAPS_LAUNCH_TICKET_SIGNAL');
  return {sha256:pin};
}

// The launcher is constructed by the reviewed, pinned host implementation.
// Registry observations, native UI/exit receipts and archiving are host capabilities.
async function run({authorization,claimsRoot,ticketRoot,python,startOriginal,startScientificParent,
  readRegistry,observeNative,verifyPostExit,publishArchive,finishOriginal,onRetained,clock=Date.now}) {
  let owned, grant;
  const admit=bridge({python,startOriginal,start:startScientificParent,readRegistry,
    onOwned(value){owned=value;}});
  try {
    const ticket=await prepare({authorization,consumeEnrollment:claims(claimsRoot),
      async requestAdmission(request) {
        grant=await admit(request);
        return grant;
      },
      observeOriginal:admission=>observeNative(admission,owned),
      storeTicket:(bytes,pin)=>stageTicket(typeof ticketRoot==="function" ? ticketRoot(grant) : ticketRoot,bytes,pin),clock});
    const terminal=await verifyPostExit({ticket,grant,owned});
    const proof=terminal?.numeric;
    assert(terminal?.requestId===ticket.requestId&&terminal.reservation===ticket.reservation&&
      terminal.originalParent.pid===owned.identity.pid&&
      terminal.originalParent.creationFiletime===owned.identity.creationFiletime&&
      owned.child.exitCode===null&&owned.child.signalCode===null&&
      terminal.failurePresent===false&&terminal.authenticatedNativeExit===true&&
      proof?.schema==='BKL046_IGAPS_POSTEXIT_EVIDENCE_V1'&&proof.numericAccepted===true&&proof.failedPhases===0&&
      proof.images===2660&&proof.comparisons===3990&&proof.releaseAuthorized===false&&
      [proof.archiveSha256,proof.contextSha256,proof.envelopeSha256].every(p=>typeof p==='string'&&hex.test(p)),
      'IGAPS_LAUNCH_POSTEXIT');
    const stored=await publishArchive({terminal,ticket,grant});
    assert(stored?.readbackVerified===true&&stored.archiveSha256===proof.archiveSha256&&
      stored.requestId===ticket.requestId&&stored.reservation===ticket.reservation,
      'IGAPS_LAUNCH_ARCHIVE_READBACK');
    await finishOriginal(owned,stored,grant);
    assert.equal(owned.child.exitCode,0,'IGAPS_LAUNCH_ORIGINAL_EXIT');
    assert.equal(owned.child.signalCode,null,'IGAPS_LAUNCH_ORIGINAL_SIGNAL');
    const release=await owned.release();
    assert.equal(release.status,'LEASE_RELEASED','IGAPS_LAUNCH_RELEASE_READBACK');
    return {requestId:ticket.requestId,reservation:ticket.reservation,
      archiveSha256:proof.archiveSha256,released:true};
  } catch (error) {
    if (owned) {
      try {
        await onRetained({owned,grant,error});
      } catch (recordingError) {
        throw new AggregateError([error,recordingError],'IGAPS_LAUNCH_RETAIN_RECORD_FAILED');
      }
    }
    throw error;
  }
}
module.exports={run,stageTicket};
