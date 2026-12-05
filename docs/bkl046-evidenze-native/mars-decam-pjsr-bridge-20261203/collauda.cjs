"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {createRequire}=require("node:module");
const {runDecamPjsrStages}=require("./pipe-attestazione.js");
const source="O:/BKL046-MARS-DECam-produttore-ponte-v347/collauda.cjs";
const bytes=fs.readFileSync(source);
assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"),
   "920373c76392aedd515a6665190fc97b81f2d2212c26e49df5976b3a7b40a843");
const text=bytes.toString("utf8");
const fixtureCode=text.slice(0,text.indexOf("const good=fixture(null);"))
   .replace('reservation:"fixture"', 'reservation:"a876f9f3-37ee-4ac5-ac33-375aeba58942"')
   .replace("return {protocol,seen};","return {protocol,seen,trans,remote,channel};");
const fixture=new Function("require","__dirname",fixtureCode+"\nreturn fixture;")
   (createRequire(source),path.dirname(source));
const endpoint="\\\\.\\pipe\\BKL046-MARS-PIPE-"+"a".repeat(32);
const results=[];
let goodFrames;
for(const cfg of [
   {name:"success",mode:null,count:2,opens:1},
   {name:"missing-acceptance",mode:"noAcceptance",count:1,opens:1,error:/DECAM_BRIDGE_PARENT_ACCEPTANCE/},
   {name:"unverified-publication",mode:"publicationUnverified",count:0,opens:0,error:/DECAM_PRODUCER_PUBLICATION_UNCERTAIN/},
   {name:"different-acceptance-nonce",mode:"differentNonce",count:1,opens:1,error:/DECAM_BRIDGE_PARENT_ACCEPTANCE/},
   {name:"flush-failure",mode:null,count:1,opens:1,error:/FIXTURE_FLUSH_FAILED/},
]){
   const f=fixture(cfg.mode);
   f.trans.fields.Orion.mgc.setting.fixed=true;
   const frames=[];
   let opens=0,closes=0;
   globalThis.ByteArray={stringToUTF8:Buffer.from.bind(Buffer)};
   globalThis.File=class {
      openForReadWrite(name){assert.equal(name,endpoint);++opens;}
      write(bytes){frames.push(bytes.toString("ascii"));}
      flush(){if(cfg.name==="flush-failure")throw Error("FIXTURE_FLUSH_FAILED");}
      close(){++closes;}
   };
   const run=()=>runDecamPjsrStages(f.trans,f.remote,f.channel,endpoint);
   if(cfg.error){
      assert.throws(run,cfg.error);
      assert.deepEqual(f.seen.spfc,["Orion"]);
   } else {
      assert.deepEqual(run(),["MODEL_READ_BACK","NATIVE_CAUSE_UNPROVEN"]);
      assert.deepEqual(f.seen.spfc,["Orion","M20"]);
      goodFrames=frames;
   }
   assert.deepEqual([frames.length,opens,closes],[cfg.count,cfg.opens,cfg.opens]);
   results.push({case:cfg.name,frames:frames.length,pipeOpens:opens,pipeCloses:closes,spfc:f.seen.spfc});
}
process.stdout.write(JSON.stringify({cases:results,frames:goodFrames,nativeApisSimulated:true,
   canonicalAdmissionRequested:false,pixInsightStarted:false,scientificClosures:0})+"\n");