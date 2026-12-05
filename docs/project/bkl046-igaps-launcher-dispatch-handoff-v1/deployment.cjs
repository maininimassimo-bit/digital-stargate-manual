'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {render}=require('./source_factory.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const hex=/^[a-f0-9]{64}$/;
const names=['bridge-descriptor.json','bridge-entry.cjs','native.js'];

function ownDirectory(dir) {
  assert(path.isAbsolute(dir)&&fs.realpathSync.native(dir)===path.normalize(dir),'IGAPS_DEPLOY_DIRECTORY_PATH');
  const result=fs.lstatSync(dir,{bigint:true});
  assert(result.isDirectory()&&!result.isSymbolicLink(),'IGAPS_DEPLOY_DIRECTORY_TYPE');
  return {dev:result.dev,ino:result.ino};
}

function read(file,limit) {
  const first=fs.lstatSync(file,{bigint:true});
  assert(first.isFile()&&!first.isSymbolicLink()&&first.nlink===1n&&first.size>0n&&
    first.size<=BigInt(limit),'IGAPS_DEPLOY_FILE_TYPE');
  const fd=fs.openSync(file,'r');
  const same=info=>['dev','ino','size','mtimeNs','ctimeNs'].every(k=>first[k]===info[k]);
  try {
    assert(same(fs.fstatSync(fd,{bigint:true})),'IGAPS_DEPLOY_FILE_MOVED');
    const result=fs.readFileSync(fd);
    assert(BigInt(result.length)===first.size&&same(fs.fstatSync(fd,{bigint:true}))&&
      same(fs.lstatSync(file,{bigint:true})),'IGAPS_DEPLOY_FILE_CHANGED');
    return result;
  } finally {fs.closeSync(fd);}
}

function exclusive(name,raw) {
  const fd=fs.openSync(name,'wx');
  try {
    fs.writeFileSync(fd,raw);
    fs.fsyncSync(fd);
  } finally {fs.closeSync(fd);}
  assert(read(name,raw.length).equals(raw),'IGAPS_DEPLOY_WRITE_READBACK');
}

function createDeployment({source,layout,verifyLease,observeProcess,placeDispatch}) {
  const origin=ownDirectory(layout.dispatchRoot), output=ownDirectory(layout.root);
  assert(!(origin.dev===output.dev&&origin.ino===output.ino),'IGAPS_DEPLOY_SHARED_ROOT');
  let state='NEW';
  let prepared;

  async function current(grant,owned,original) {
    const now=await verifyLease(grant,owned);
    assert(now?.requestId===grant.requestId&&now.reservation===grant.reservation&&
      now.subjectSha256===grant.subjectSha256&&now.admissionBindingSha256===grant.bindingSha256,
      'IGAPS_DEPLOY_LEASE');
    assert.deepEqual(ownDirectory(layout.dispatchRoot),origin,'IGAPS_DEPLOY_DIRECTORY_CHANGED');
    assert.deepEqual(ownDirectory(layout.root),output,'IGAPS_DEPLOY_DIRECTORY_CHANGED');
    if (original) assert.deepEqual(await observeProcess(owned),original,'IGAPS_DEPLOY_PROCESS_CHANGED');
  }

  async function prepareNative(grant,owned) {
    assert(state==='NEW','IGAPS_DEPLOY_REQUEST_ALREADY_USED');
    state='FAILED';
    assert(grant.status==='ADMITTED'&&grant.subjectSha256===source.subjectSha256,'IGAPS_DEPLOY_GRANT');
    await current(grant,owned);
    const original=await observeProcess(owned);
    assert(Number.isSafeInteger(original.pid)&&original.pid>0&&
      typeof original.creationFiletime==='string'&&/^[1-9][0-9]{14,19}$/.test(original.creationFiletime)&&
      Number.isSafeInteger(original.sessionId)&&original.sessionId>0&&
      /^0x[0-9a-f]{1,16}$/.test(original.windowId),'IGAPS_DEPLOY_PROCESS_IDENTITY');
    const runDir=path.join(layout.dispatchRoot,grant.requestId);
    const binding={requestId:grant.requestId,reservation:grant.reservation,
      subjectSha256:grant.subjectSha256,admissionBindingSha256:grant.bindingSha256};
    const rendered=render({...source,binding,layout:{...layout,runDir}});
    await current(grant,owned,original);
    fs.mkdirSync(runDir);
    const runId=ownDirectory(runDir);
    fs.mkdirSync(path.join(runDir,'claims'));
    const bytes=[rendered.descriptorBytes,rendered.entryBytes,rendered.scriptBytes];
    for (const [index,name] of names.entries()) exclusive(path.join(runDir,name),bytes[index]);
    assert.deepEqual(ownDirectory(runDir),runId,'IGAPS_DEPLOY_RUN_DIRECTORY_CHANGED');
    assert(!fs.existsSync(path.join(layout.root,grant.requestId)),'IGAPS_DEPLOY_NUMERICAL_PATH_PREEXISTS');
    prepared={runDir,runId,bytes,original,grant,owned,scriptSha256:rendered.scriptSha256};
    state='PREPARED';
    return {runDir,nativePeer:{pid:original.pid,creationFiletime:original.creationFiletime},
      scriptSha256:rendered.scriptSha256};
  }

  async function dispatch(ticket) {
    assert(state==='PREPARED','IGAPS_DEPLOY_DISPATCH_ALREADY_USED');
    state='FAILED';
    const {runDir,runId,bytes,original,grant,owned,scriptSha256}=prepared;
    assert(ticket.requestId===grant.requestId&&ticket.reservation===grant.reservation&&
      typeof ticket.ticketSha256==='string'&&hex.test(ticket.ticketSha256),'IGAPS_DEPLOY_TICKET_SCOPE');
    const recheck=async()=>{
      await current(grant,owned,original);
      assert.deepEqual(ownDirectory(runDir),runId,'IGAPS_DEPLOY_RUN_DIRECTORY_CHANGED');
      assert.equal(sha(read(path.join(runDir,'ticket.json'),32768)),ticket.ticketSha256,'IGAPS_DEPLOY_TICKET_PIN');
      for (const [index,name] of names.entries())
        assert(read(path.join(runDir,name),bytes[index].length).equals(bytes[index]),'IGAPS_DEPLOY_GENERATED_BYTES');
    };
    await recheck();
    const scriptPath=path.join(runDir,'native.js');
    const intent=Buffer.from(JSON.stringify({schema:'BKL046_IGAPS_ONE_DISPATCH_V1',
      requestId:grant.requestId,reservation:grant.reservation,subjectSha256:grant.subjectSha256,
      admissionBindingSha256:grant.bindingSha256,ticketSha256:ticket.ticketSha256,
      scriptPath,scriptSha256,original}));
    exclusive(path.join(runDir,'dispatch-claim.json'),intent);
    await recheck();
    const readback=await placeDispatch({intentBytes:Buffer.from(intent),intentSha256:sha(intent),recheck});
    assert(readback?.intentSha256===sha(intent)&&readback.status==='DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL',
      'IGAPS_DEPLOY_DISPATCH_READBACK');
    state='DISPATCHED';
    return Object.freeze({scriptSha256,intentSha256:sha(intent),status:readback.status});
  }
  return {prepareNative,dispatch};
}

module.exports={createDeployment};
