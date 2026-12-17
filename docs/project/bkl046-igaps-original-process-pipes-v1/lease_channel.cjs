'use strict';

const assert=require('node:assert/strict');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const max=4096;
const timeout=5000;

function worker() {
  const {exe,args,shared}=workerData;
  const child=spawn(exe,args,{windowsHide:true,stdio:['pipe','pipe','inherit']});
  const state=new Int32Array(shared,0,2);
  const memory=new Uint8Array(shared,8);
  let pending=false, broken=false, closing=false, buffer=Buffer.alloc(0);

  function deliver(raw) {
    if (raw.length>max) return fail('LEASE_CHANNEL_RESPONSE_SIZE');
    memory.set(raw);
    Atomics.store(state,1,raw.length);
    Atomics.store(state,0,1);
    Atomics.notify(state,0);
    pending=false;
  }
  function fail(code) {
    if (broken) return;
    broken=true;
    if (pending) deliver(Buffer.from(JSON.stringify({ok:false,code})));
    parentPort.close();
    child.stdin.end();
  }
  child.on('error',()=>fail('LEASE_CHANNEL_SPAWN'));
  child.stdin.on('error',()=>fail('LEASE_CHANNEL_WRITE'));
  child.on('close',()=>{
    if (closing && !pending) return;
    fail('LEASE_CHANNEL_CHILD_EXITED');
  });
  child.stdout.on('data',chunk=>{
    if (broken) return;
    if (!pending || buffer.length+chunk.length>max) return fail('LEASE_CHANNEL_RESPONSE_FRAME');
    buffer=Buffer.concat([buffer,chunk]);
    const end=buffer.indexOf(10);
    if (end<0) return;
    if (end!==buffer.length-1) return fail('LEASE_CHANNEL_RESPONSE_FRAME');
    deliver(buffer.subarray(0,end));
    buffer=Buffer.alloc(0);
  });
  parentPort.on('message',packet=>{
    if (packet===null) {
      if (closing) return;
      closing=true;
      child.stdin.end();
      parentPort.close();
      return;
    }
    if (broken||closing||pending) return fail('LEASE_CHANNEL_BUSY');
    pending=true;
    child.stdin.write(packet);
  });
}

function connect({exe,server,coordinator,helpers,witness,state,binding}) {
  assert([exe,server,coordinator,helpers,witness,state].every(path.isAbsolute),
    'LEASE_CHANNEL_ABSOLUTE_PATHS');
  const shared=new SharedArrayBuffer(8+max);
  const words=new Int32Array(shared,0,2);
  const memory=new Uint8Array(shared,8);
  const args=['-I','-S','-B',server,coordinator,helpers,witness,state];
  const peer=new Worker(__filename,{workerData:{exe,args,shared}});
  let closed=false, seq=0, poisoned=false;

  function call(command) {
    assert(!closed&&!poisoned,'LEASE_CHANNEL_FAILED');
    try {
      const packet={seq:++seq,command};
      if (command==='OPEN') packet.binding=binding;
      const raw=JSON.stringify(packet)+'\n';
      assert(Buffer.byteLength(raw)<=max,'LEASE_CHANNEL_REQUEST_SIZE');
      Atomics.store(words,0,0);
      peer.postMessage(raw);
      assert.notEqual(Atomics.wait(words,0,0,timeout),'timed-out','LEASE_CHANNEL_TIMEOUT');
      const length=Atomics.load(words,1);
      assert(length>0&&length<=max,'LEASE_CHANNEL_RESPONSE_SIZE');
      const answer=JSON.parse(Buffer.from(memory.subarray(0,length)));
      if (answer.ok!==true) throw Error(answer.code||'LEASE_CHANNEL_UNAVAILABLE');
      assert.equal(answer.seq,seq,'LEASE_CHANNEL_SEQUENCE');
      return answer.current;
    } catch (error) {
      poisoned=true;
      throw error;
    }
  }
  function close() {
    if (!closed) {
      closed=true;
      peer.postMessage(null);
    }
  }
  try {
    call('OPEN');
  } catch (error) {
    close();
    throw error;
  }
  return {verifyCurrent:()=>call('CHECK'),close};
}

if (!isMainThread) worker();
else module.exports={connect};
