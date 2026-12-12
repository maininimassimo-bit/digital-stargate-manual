"use strict";
const assert=require("node:assert/strict");
const {spawn}=require("node:child_process");
const {Worker,isMainThread,parentPort,workerData}=require("node:worker_threads");
const max=1048576;
const timeout=6000;

if(!isMainThread){
  const {exe,args,shared}=workerData;
  const words=new Int32Array(shared,0,20);
  const bytes=new Uint8Array(shared,80);
  const process=spawn(exe,args,{stdio:["pipe","pipe","inherit"],windowsHide:true});
  let pending=false, failed=false, buffer=Buffer.alloc(0);
  function set(index,value){Atomics.store(words,index,value);Atomics.notify(words,index);}
  function reject(){
    failed=true;
    if(pending){pending=false;set(0,-1);}
  }
  process.on("spawn",()=>set(2,1));
  process.on("error",()=>{set(2,-1);reject();});
  process.stdin.on("error",reject);
  process.on("close",(code,signal)=>{
    reject();
    set(4,signal?1:0);
    set(5,code===null?-1:code);
    set(3,1);
    parentPort.close();
  });
  process.stdout.on("data",chunk=>{
    if(!pending||failed||buffer.length+chunk.length>max){reject();return;}
    buffer=Buffer.concat([buffer,chunk]);
    const idx=buffer.indexOf(10);
    if(idx===-1)return;
    if(idx!==buffer.length-1){reject();return;}
    bytes.set(buffer);
    set(1,buffer.length);
    pending=false;
    buffer=Buffer.alloc(0);
    set(0,1);
  });
  parentPort.on("message",request=>{
    if(request===null){process.stdin.end();return;}
    if(pending||failed){set(0,-1);return;}
    pending=true;
    process.stdin.write(request);
  });
} else {
  class PipeBackedExternalProcess {
    start(exe,args){
      this.shared=new SharedArrayBuffer(80+max);
      this.words=new Int32Array(this.shared,0,20);
      this.bytes=new Uint8Array(this.shared,80);
      this.child=new Worker(__filename,{workerData:{exe,args,shared:this.shared}});
      this.queue=[];
      this.frames=0;
    }
    get isRunning(){return Atomics.load(this.words,2)===1&&Atomics.load(this.words,3)===0;}
    waitForStarted(ms){
      if(Atomics.load(this.words,2)===0) Atomics.wait(this.words,2,0,ms);
      return Atomics.load(this.words,2)===1;
    }
    set stdin(request){
      ++this.frames;
      Atomics.store(this.words,0,0);
      this.child.postMessage(request);
      assert.notEqual(Atomics.wait(this.words,0,0,timeout),"timed-out","REPLICA_ENDPOINT_TIMEOUT");
      assert.equal(Atomics.load(this.words,0),1,"REPLICA_ENDPOINT_RESPONSE");
      const size=Atomics.load(this.words,1);
      const text=Buffer.from(this.bytes.subarray(0,size)).toString("ascii");
      this.queue.push(text);
    }
    get stdout(){return this.queue.shift();}
    waitForDataAvailable(){return this.queue.length>0;}
    closeStandardInput(){this.child.postMessage(null);}
    waitForFinished(ms){
      if(Atomics.load(this.words,3)===0) Atomics.wait(this.words,3,0,ms);
      return Atomics.load(this.words,3)===1;
    }
    get exitStatus(){return Atomics.load(this.words,4);}
    get exitCode(){return Atomics.load(this.words,5);}
  }
  module.exports={PipeBackedExternalProcess};
}