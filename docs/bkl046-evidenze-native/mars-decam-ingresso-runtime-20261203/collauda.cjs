"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {createDecamRuntime}=require("./ingresso.js");
const hash=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const root="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/";
const id="a876f9f3-37ee-4ac5-ac33-375aeba58942";
const dir="O:/fixture/"+id+"/";
const base={operation:"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001",reservation:id,session:2,request:"fixture"};
const plan={scope:base,fields:{Orion:{invocation:"orion-fixture"},M20:{invocation:"m20-fixture"}}};
const first={...base,field:"Orion",invocation:plan.fields.Orion.invocation};
const second={...base,field:"M20",invocation:plan.fields.M20.invocation};
const activeRaw=Buffer.from(JSON.stringify({protocol:"DSG_PI_SERIAL_V1",milestone:"BKL-046",
   operation:base.operation,reservation:id,coordinatorPid:100}));
const realFiletime="134406405993565989";
assert(!Number.isSafeInteger(Number(realFiletime)));
const originalRaw=Buffer.from('{"pid":101,"creationFiletime":'+realFiletime+',"callerPid":102}');
const pin={reservation:id,operation:base.operation,session:2,guardianPid:100,parentPid:101,callerPid:102,
           parentFiletime:realFiletime,activeSha256:hash(activeRaw),originalSha256:hash(originalRaw)};
const req=Buffer.from("exact request fixture");
function harness(beforeSleep,onRead){
   const bag=new Map([[root+"active.json",activeRaw],[root+id+"-acquired.json",activeRaw],
                      [root+id+"-original.json",originalRaw]]);
   let clock=0, sleeps=0;
   const io={
      now:()=>clock,exists:p=>bag.has(p),size:p=>(bag.get(p)||Buffer.alloc(0)).length,
      read(p){const data=bag.get(p);if(onRead)onRead(p,bag);return data;},
      hashBytes:hash,utf8:text=>Buffer.from(text),
      sleep(ms){clock+=ms;++sleeps;if(beforeSleep)beforeSleep(bag);}
   };
   return {make:fence=>createDecamRuntime(plan,fence||pin,dir,75,io),bag,sleeps:()=>sleeps};
}
let h=harness(bag=>bag.set(dir+"stage-1-request.json",req));
let entry=h.make();
assert(entry.assertAdmitted(first,1));
assert(!entry.assertAdmitted({...first,invocation:"different"},1));
assert(entry.assertConsoleExclusive(first,1));
assert(!entry.assertConsoleExclusive(first,1));
assert(entry.assertConsoleExclusive(second,2));
assert.deepEqual(entry.requestIO.readRequest(1,65536),{text:req.toString(),sha256:hash(req)});
assert.equal(h.sleeps(),1);
assert.throws(()=>h.make({...pin,parentFiletime:"134406405993565988"}).assertAdmitted(first,1),/RECORD_SCOPE/);
h=harness();
assert.throws(()=>h.make().requestIO.readRequest(1,65536),/REQUEST_DEADLINE/);
h=harness(bag=>bag.delete(root+"active.json"));
assert.throws(()=>h.make().requestIO.readRequest(1,65536),/FILE_SIZE/);
h=harness();
h.bag.set(root+id+"-released.json",Buffer.from("{}"));
assert.throws(()=>h.make().assertAdmitted(first,1),/RELEASED/);
h=harness(null,(name,bag)=>{
   if(name.endsWith("-original.json"))bag.set(root+"active.json",Buffer.alloc(activeRaw.length,0x20));
});
assert.throws(()=>h.make().assertAdmitted(first,1),/RECORD_DRIFT/);
console.log(JSON.stringify({exactFiletimeVerified:true,delayedRequestAccepted:true,consoleReplayRejected:true,
   timeoutRejected:true,removedActiveRejected:true,releaseRejected:true,driftRejected:true,
   pixInsightStarted:false,canonicalAdmissionRequested:false}));