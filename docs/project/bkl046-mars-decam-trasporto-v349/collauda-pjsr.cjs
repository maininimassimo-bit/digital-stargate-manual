"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const raw=fs.readFileSync(path.join(__dirname,"testimone-pjsr.js"),"utf8");
assert(raw.startsWith("#engine v8\n"));
const calls=[];
let failWrite=false;
const context=vm.createContext({
   File:class {
      openForReadWrite(e){calls.push(["open",e]);}
      write(b){calls.push(["write",Buffer.from(b).toString("ascii")]);if(failWrite)throw Error("write failed");}
      flush(){calls.push(["flush"]);}
      close(){calls.push(["close"]);}
   },
   ByteArray:{stringToUTF8:s=>Buffer.from(s,"utf8")},
   msleep:n=>calls.push(["hold",n]),
   console:{writeln:s=>calls.push(["marker",s]),flush:()=>calls.push(["consoleFlush"])}
});
new vm.Script(raw.split("\n").slice(1).join("\n")).runInContext(context);
const endpoint=String.raw`\\.\pipe\BKL046-MARS-PIPE-`+"a".repeat(32);
const frame=JSON.stringify({scope:"fixture","sequence":1});
context.sendDecamPipeWitness(endpoint,frame);
assert.deepEqual(calls.map(x=>x[0]),["open","write","flush","hold","close","marker","consoleFlush"]);
assert.deepEqual(calls[1],["write",frame]);
calls.length=0;
assert.throws(()=>context.sendDecamPipeWitness(String.raw`\\server\pipe\not-local`,frame),/SCOPE/);
assert.throws(()=>context.sendDecamPipeWitness(endpoint,"€"),/SCOPE/);
assert.equal(calls.length,0);
failWrite=true;
assert.throws(()=>context.sendDecamPipeWitness(endpoint,frame),/write failed/);
assert.deepEqual(calls.map(x=>x[0]),["open","write","close"]);
console.log(JSON.stringify({scenarios:4,pinnedLocalEndpoint:true,closeOnWriteFailure:true,PJSRSimulated:true,nativeStarted:false}));