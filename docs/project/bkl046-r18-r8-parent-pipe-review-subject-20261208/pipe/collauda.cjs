'use strict';
const assert=require('node:assert/strict');
const {EventEmitter}=require('node:events');
const {PassThrough,Writable}=require('node:stream');
const fs=require('node:fs');
const {OriginalParentChannel}=require('./probe_parent_channel_r2.cjs');
const scope=Object.freeze({
 operationRef:'a'.repeat(32),sessionNonce:'b'.repeat(32),planSha256:'c'.repeat(64),implementationSha256:'d'.repeat(64),
});
const turn=()=>new Promise(resolve=>setImmediate(resolve));

async function exercise(mode){
 const failure=Object.assign(new Error(mode),{code:'EPIPE'});
 const other=Error('later process error');
 const child=new EventEmitter();
 child.pid=17;child._handle={};
 child.stdout=new PassThrough();child.stderr=new PassThrough();
 let writes=0;
 child.stdin=new Writable({write(raw,encoding,callback){
  writes++;
  if(mode==='stdin_callback')setImmediate(()=>callback(failure));
  else if(mode==='confirmation_event'&&writes===2)setImmediate(()=>child.stdin.emit('error',failure));
  else callback();
 }});
 child.stdin._handle={};
 const owner=new OriginalParentChannel(child,scope,raw=>JSON.parse(Buffer.from(raw)));
 const before=owner.request(mode==='confirmation_event'?'ui-review':'prepare');
 let confirmation=null;
 if(mode==='stdout_event'||mode==='stderr_event'||mode==='stdin_event'){
  const stream=child[mode.slice(0,mode.indexOf('_'))];
  setImmediate(()=>stream.emit('error',failure));
 }else if(mode==='confirmation_event'){
  const line='LATEST_IMMUTABLE_UI_REVIEW_V1:000001:0001:'+('a'.repeat(64))+':'+('f'.repeat(64));
  confirmation=assert.rejects(owner.confirmPendingData(owner.lastPending,line),error=>error===failure);
 }
 await assert.rejects(before,error=>error===failure);
 if(confirmation)await confirmation;
 await turn();
 child.emit('error',other);
 child.emit('close',1,null);
 assert.deepEqual(await owner.closePromise,{code:1,signal:null});
 assert.equal(owner.firstError,failure);
 assert.deepEqual(owner.secondaryErrors,[other]);
 assert.equal(owner.lastPending.state,'FAILED');
 assert.equal(owner.pending,null);
 assert.throws(()=>owner.request('prepare'),/ORIGINAL_CONTEXT_OR_FAILED/);
 assert.equal(writes,mode==='confirmation_event'?2:1);
 return {firstErrorPreserved:true,failedRequestRetained:true,secondCommandRejected:true,wireWrites:writes};
}

async function main(){
 const results={};
 for(const scenario of ['stdin_callback','stdin_event','stdout_event','stderr_event','confirmation_event'])
  results[scenario]=await exercise(scenario);
 fs.writeFileSync(process.argv[2],JSON.stringify({schema:'BKL046_R18_PARENT_PIPE_FAILURE_V1',results,
  exactNodeStreamErrors:true,processesStarted:0,canonicalRegistryAccesses:0},null,2)+'\n',{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exitCode=1;});

