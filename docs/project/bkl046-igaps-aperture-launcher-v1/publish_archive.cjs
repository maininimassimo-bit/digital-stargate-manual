'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');

const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const hex=/^[a-f0-9]{64}$/;
const max=48*1024*1024;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function identity(folder,resolved) {
  assert(path.isAbsolute(folder)&&path.isAbsolute(resolved)&&
    fs.realpathSync.native(folder)===path.normalize(resolved),'IGAPS_ARCHIVE_ROOT_PATH');
  const info=fs.lstatSync(folder,{bigint:true});
  assert(info.isDirectory()&&!info.isSymbolicLink(),'IGAPS_ARCHIVE_ROOT_TYPE');
  return {dev:info.dev,ino:info.ino};
}

function readStable(file,limit) {
  const ref=fs.lstatSync(file,{bigint:true});
  assert(ref.isFile()&&!ref.isSymbolicLink()&&ref.nlink===1n&&
    ref.size>0n&&ref.size<=BigInt(limit),'IGAPS_ARCHIVE_FILE_TYPE_OR_SIZE');
  const matches=stat=>['dev','ino','size','mtimeNs','ctimeNs','nlink'].every(k=>ref[k]===stat[k]);
  const fd=fs.openSync(file,'r');
  try {
    assert(matches(fs.fstatSync(fd,{bigint:true})),'IGAPS_ARCHIVE_FILE_MOVED');
    const bytes=fs.readFileSync(fd);
    assert(BigInt(bytes.length)===ref.size&&matches(fs.fstatSync(fd,{bigint:true}))&&
      matches(fs.lstatSync(file,{bigint:true})),'IGAPS_ARCHIVE_FILE_CHANGED');
    return bytes;
  } finally {
    fs.closeSync(fd);
  }
}

function commitOnce(file,bytes) {
  let fd;
  try {
    fd=fs.openSync(file,'wx');
  } catch (error) {
    if (error.code!=='EEXIST') throw error;
  }
  if (fd!==undefined) {
    try {
      fs.writeFileSync(fd,bytes);
      fs.fsyncSync(fd);
    } finally {
      fs.closeSync(fd);
    }
  }
  assert(readStable(file,bytes.length).equals(bytes),'IGAPS_ARCHIVE_READBACK_COLLISION');
}

function createPublisher(roots) {
  assert(Array.isArray(roots)&&roots.length===2&&new Set(roots.map(r=>r.role)).size===2&&
    roots.every(r=>['H_PHYSICAL','K_HOSTED_VM'].includes(r.role)),'IGAPS_ARCHIVE_ROOTS');
  const locations=roots.map(r=>Object.freeze({...r,identity:identity(r.path,r.resolved)}));
  assert(locations[0].identity.dev!==locations[1].identity.dev,'IGAPS_ARCHIVE_DUPLICATE_DEVICE');
  const checkRoots=()=>locations.forEach(r=>assert.deepEqual(identity(r.path,r.resolved),r.identity,
    'IGAPS_ARCHIVE_ROOT_CHANGED'));

  return function publish({ticket,grant,terminal}) {
    const proof=terminal.numeric;
    const {requestId,reservation,archivePath:source}=terminal;
    const archiveSha256=proof?.archiveSha256;
    assert(uuid.test(requestId)&&uuid.test(reservation)&&
      requestId===ticket.requestId&&requestId===grant.requestId&&
      reservation===ticket.reservation&&reservation===grant.reservation&&
      proof?.requestId===requestId&&proof.reservation===reservation&&
      proof.schema==='BKL046_IGAPS_APERTURE_ARCHIVE_REPLAY_V1'&&proof.scientificClosure===false&&
      proof.releaseAuthorized===false&&proof.verifiedCases===562&&proof.comparedApertures===1124&&
      [archiveSha256,proof.contextSha256,proof.envelopeSha256,ticket.ticketSha256].every(x=>
        typeof x==='string'&&hex.test(x)),'IGAPS_ARCHIVE_BINDING');
    assert(path.isAbsolute(source)&&fs.realpathSync.native(source)===path.normalize(source),
      'IGAPS_ARCHIVE_SOURCE_PATH');
    const raw=readStable(source,max);
    assert.equal(sha(raw),archiveSha256,'IGAPS_ARCHIVE_SOURCE_PIN');
    const basename=requestId+'-'+reservation;
    const archive=basename+'.zip',receipt=basename+'.receipt.json';
    const binding={schema:'BKL046_IGAPS_PERMANENT_ARCHIVE_V1',requestId,reservation,archive,
      archiveSha256,archiveBytes:raw.length,contextSha256:proof.contextSha256,
      envelopeSha256:proof.envelopeSha256,ticketSha256:ticket.ticketSha256};
    const stable=Buffer.from(JSON.stringify(binding));
    // A pair is usable only after both receipt copies and both ZIPs are checked.
    for (const root of locations) {
      checkRoots();
      commitOnce(path.join(root.path,archive),raw);
    }
    for (const root of locations) {
      checkRoots();
      assert.equal(sha(readStable(path.join(root.path,archive),max)),archiveSha256,'IGAPS_ARCHIVE_SECOND_READBACK');
    }
    for (const root of locations) {
      checkRoots();
      commitOnce(path.join(root.path,receipt),stable);
    }
    checkRoots();
    for (const root of locations) {
      assert(readStable(path.join(root.path,receipt),stable.length).equals(stable),'IGAPS_ARCHIVE_RECEIPT_CHANGED');
      assert.equal(sha(readStable(path.join(root.path,archive),max)),archiveSha256,'IGAPS_ARCHIVE_THIRD_READBACK');
    }
    checkRoots();
    return {requestId,reservation,archiveSha256,readbackVerified:true,copiesVerified:2,
      receiptSha256:sha(stable),contextSha256:proof.contextSha256,releaseAuthorized:false};
  };
}
module.exports={createPublisher};
