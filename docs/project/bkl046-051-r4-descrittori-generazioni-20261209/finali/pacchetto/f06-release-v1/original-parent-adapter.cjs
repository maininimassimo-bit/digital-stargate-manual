'use strict';
// Keeps the original ChildProcess, streams and PID intact for the old transport.
const {spawn}=require('node:child_process');
const path=require('node:path');
const ENTRY='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';
const RELEASE_PROTOCOL='BKL051_RELEASE_WITH_CUSTODY_V1';
const UUID=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
function readLaunchIdentity(child) {
 const pipe = child.stdio?.[3];
 if (!pipe || pipe === child.stdin || pipe === child.stdout || pipe === child.stderr)
  throw Error('ORIGINAL_IDENTITY_PIPE_REQUIRED');
 return new Promise((resolve, reject) => {
  let data = Buffer.alloc(0);
  const timer = setTimeout(() => finish(Error('ORIGINAL_IDENTITY_TIMEOUT')), 10000);
  function finish(error, value) {
   clearTimeout(timer);
   pipe.off('data', chunk);
   pipe.off('end', end);
   pipe.off('close', closed);
   pipe.off('error', failed);
   if (error) reject(error); else resolve(value);
  }
  function failed(error) { finish(error); }
  function closed() { finish(Error('ORIGINAL_IDENTITY_PIPE_CLOSED')); }
  function chunk(bytes) {
   if (!Buffer.isBuffer(bytes) || bytes.length + data.length > 40) {
    pipe.pause();
    return finish(Error('ORIGINAL_IDENTITY_OVERSIZE'));
   }
   data = Buffer.concat([data, bytes]);
  }
  function end() {
   const match = /^([1-9][0-9]{0,9}) ([1-9][0-9]{0,19})\n$/.exec(data.toString('latin1'));
   if (!match || match[0].length !== data.length || match[1] !== String(child.pid) ||
       BigInt(match[2]) >= (1n << 64n) || child.stdio[3] !== pipe)
    return finish(Error('ORIGINAL_IDENTITY_FRAME_INVALID'));
   finish(null, match[2]);
  }
  pipe.once('error', failed);
  pipe.once('close', closed);
  pipe.once('end', end);
  pipe.on('data', chunk);
 });
}

async function startOriginal({registryCurrentSha256,identityProtocol,python,milestone,operation,start}) {
 if(identityProtocol!=='DSG_PARENT_IDENTITY_FD3_V2')throw Error('IDENTITY_PROTOCOL_REQUIRED_BEFORE_LEASE');
 if(!path.isAbsolute(python)||milestone!=='BKL-051'||typeof operation!=='string'||!operation||typeof start!=='function')throw Error('COORDINATOR_CONFIG');
 if(typeof registryCurrentSha256!=='string'||!/^[a-f0-9]{64}$/.test(registryCurrentSha256))
  throw Error('R4_REGISTRY_CURRENT_PIN_REQUIRED');
 const guard=spawn(python,['-I','-S','-B',ENTRY,'--milestone',milestone,'--operation',operation,'--guardian','--identity-v2','--registry-current-sha256',registryCurrentSha256,'--release-with-custody'],{windowsHide:true,stdio:['pipe','pipe','pipe']});
 let buffer='',pending=null,failed=null,ended=false;
 let stderr='';
 const fence=e=>{failed=failed||e;if(pending){const p=pending;pending=null;clearTimeout(p.timer);p.reject(failed);}};
 guard.stderr.on('data',d=>{stderr=(stderr+d.toString()).slice(-4096);});
 guard.on('error',fence);
 guard.on('close',(code,signal)=>{ended=true;if(code!==0||signal||pending)fence(Error('GUARDIAN_EXIT '+code+' '+signal+' '+stderr));});
 guard.stdout.on('data',d=>{
  buffer+=d.toString();if(buffer.length>8192)return fence(Error('GUARDIAN_OVERSIZE'));
  while(buffer.includes('\n')){
   const i=buffer.indexOf('\n'),line=buffer.slice(0,i);buffer=buffer.slice(i+1);
   if(!pending)return fence(Error('GUARDIAN_UNSOLICITED'));
   const p=pending;pending=null;clearTimeout(p.timer);
   try{p.resolve(JSON.parse(line));}catch(e){p.reject(e);fence(e);}
  }
 });
 function expect(command){
  if(failed||ended||pending)throw failed||Error('GUARDIAN_NOT_ACTIONABLE');
  return new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>fence(Error('GUARDIAN_RESPONSE_TIMEOUT')),45000);
   pending={resolve,reject,timer};
   if(command)guard.stdin.write(JSON.stringify(command)+'\n',e=>{if(e)fence(e);});
  });
 }
 try {
  const ready=await expect();
  if(ready.status!=='LEASE_READY'||ready.releaseProtocol!==RELEASE_PROTOCOL||!UUID.test(ready.reservation))
   throw Error('CUSTODY_PROTOCOL_REQUIRED');
  // Caller creates its original scientific parent only after lease acquisition.
  const child=start();
  if(!child||!Number.isSafeInteger(child.pid)||!child.stdin||!child.stdout||!child.stderr)throw Error('ORIGINAL_CHILD_REQUIRED');
  const creationFiletime=await readLaunchIdentity(child);
  const bound=await expect({command:'BIND_ORIGINAL',pid:child.pid,creationFiletime});
  if(bound.status!=='ORIGINAL_BOUND'||bound.creationFiletime!==creationFiletime||bound.pid!==child.pid||bound.callerPid!==process.pid)throw Error('ORIGINAL_BIND_MISMATCH');
  const original={child,stdin:child.stdin,stdout:child.stdout,stderr:child.stderr,pid:child.pid};
  let released=false;
  async function release(command){
   if(released||child!==original.child||child.pid!==original.pid||child.stdin!==original.stdin||child.stdout!==original.stdout||child.stderr!==original.stderr||child.exitCode!==0||child.signalCode!==null)throw Error('ORIGINAL_NOT_INTACT_AND_SUCCESSFULLY_EXITED');
   if(!command||Object.keys(command).sort().join()!=='authority,custody,reservation'||
      command.reservation!==ready.reservation||typeof command.authority!=='string'||
      !/^[a-f0-9]{64}$/.test(command.authority)||!command.custody||typeof command.custody!=='object')
    throw Error('CUSTODY_RELEASE_COMMAND');
   const body={command:RELEASE_PROTOCOL,operation,...command};
   if(Buffer.byteLength(JSON.stringify(body)+'\n')>20480)throw Error('CUSTODY_RELEASE_FRAME');
   released=true;
   try{
    const result=await expect(body);
    if(result.status!=='LEASE_RELEASED'||result.releaseProtocol!==RELEASE_PROTOCOL||
       result.reservation!==ready.reservation)throw Error('LEASE_NOT_RELEASED');
    return result;
   }finally{guard.stdin.end();}
  }
  return Object.freeze({child,identity:Object.freeze(bound),release});
 }catch(e){
  // EOF preserves active.json. No signals, cleanup of parent or native retry.
  guard.stdin.end();throw e;
 }
}
module.exports={startOriginal};
