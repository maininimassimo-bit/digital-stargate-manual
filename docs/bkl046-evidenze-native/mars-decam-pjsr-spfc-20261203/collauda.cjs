"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {createRequire}=require("node:module");
const {runDecamPjsrStages}=require("./pipe-attestazione.js");
const source="O:/BKL046-MARS-DECam-produttore-ponte-v347/collauda.cjs";
const bytes=fs.readFileSync(source);
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
assert.equal(hash(bytes),"920373c76392aedd515a6665190fc97b81f2d2212c26e49df5976b3a7b40a843");
const text=bytes.toString("utf8");
const fixtureCode=text.slice(0,text.indexOf("const good=fixture(null);"))
   .replace('reservation:"fixture"', 'reservation:"a876f9f3-37ee-4ac5-ac33-375aeba58942"')
   .replace("return {protocol,seen};","return {protocol,seen,trans,remote,channel};");
const fixture=new Function("require","__dirname",fixtureCode+"\nreturn fixture;")
   (createRequire(source),path.dirname(source));
const endpoint="\\\\.\\pipe\\BKL046-MARS-PIPE-"+"b".repeat(32);
const canonical=row=>JSON.stringify(Object.fromEntries(Object.keys(row).sort().map(key=>[key,row[key]])));
const frame=body=>Buffer.from(body.length.toString(16).padStart(4,"0")+body,"ascii");
const rows=[];
for(const [mode,expected,expectedMgc] of [
   ["valid",null,["Orion","M20"]],
   ["wrong-claim-digest",/DECAM_PJSR_SPFC_PROOF/,[]],
   ["wrong-wcs",/DECAM_PJSR_SPFC_PROOF/,[]],
   ["short-spfc-body",/DECAM_PJSR_PIPE_ACCEPTANCE_SHORT_READ/,[]],
   ["changed-final-size",/DECAM_PJSR_PIPE_REPLY/,["Orion"]],
]){
   const f=fixture(null);
   f.trans.fields.Orion.mgc.setting.fixed=true;
   const proofPerField=new Map();
   const requested=[];
   const attested=[];
   let input=Buffer.alloc(0), opens=0, closes=0;
   globalThis.captureDecamSpfc=(p,h)=>{
      f.seen.spfc.push(p.field);
      const proof=h.verifyFullProduct(p,{sha256:"c".repeat(64)});
      proofPerField.set(p.field,proof);
      return {captured:p.outputXisf};
   };
   const hold=f.remote.holdCalibration;
   f.remote.holdCalibration=(slot,n,spfc)=>{
      return {...hold(slot,n,spfc),formatReadback:proofPerField.get(slot.field)};
   };
   const freeze=f.remote.freezeEvidence;
   f.remote.freezeEvidence=(slot,n,ready,mgc)=>{
      const result=freeze(slot,n,ready,mgc);
      result.artifacts.calibratedImage.byteLength=mode==="changed-final-size"?33:32;
      return result;
   };
   globalThis.DataType_ByteArray=63;
   globalThis.ByteArray={stringToUTF8:Buffer.from.bind(Buffer)};
   globalThis.FileInfo=class {
      constructor(name){
         assert.match(name,/^(Orion|M20)\.xisf$/);
         this.size=32;
      }
   };
   globalThis.File=class {
      openForReadWrite(name){assert.equal(name,endpoint);++opens;}
      write(bytes){
         assert.equal(input.length,0);
         const raw=bytes.toString("ascii"),row=JSON.parse(raw);
         assert.equal(raw,canonical(row));
         if(row.schema==="BKL046_DECAM_SPFC_CUSTODY_REQUEST_V1"){
            requested.push(row.field);
            assert.equal(row.xisfSha256,"c".repeat(64));
            assert.equal(row.byteLength,32);
            const proof={field:row.field,inputFitsSha256:f.trans.fields[row.field].spfc.inputFitsSha256,
                         xisfSha256:row.xisfSha256,pixelValuesEqual:true,samplesCompared:2046*4094,
                         wcsKeywordSamples:1089,wcsKeywordMaximumArcsec:mode==="wrong-wcs"?0.1:0};
            input=frame(canonical({schema:"BKL046_DECAM_SPFC_CUSTODY_PROOF_V1",proof,
                                   claimSha256:mode==="wrong-claim-digest"?"0".repeat(64):hash(bytes)}));
            if(mode==="short-spfc-body")input=input.subarray(0,-1);
         }else{
            assert.equal(row.schema,"BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1");
            attested.push(row.field);
            if(row.field==="Orion"){
               const requestedScope={...f.trans.scope,descriptorSha256:f.trans.descriptorSha256,nonce:f.trans.nonce};
               input=frame(canonical({...requestedScope,replySha256:row.replySha256,
                                      decision:"MODEL_REVIEWED",stage:1,nextStage:2}));
            }
         }
      }
      flush(){}
      read(type,count){
         assert.equal(type,63);
         const data=input.subarray(0,count);
         input=input.subarray(count);
         return data;
      }
      close(){++closes;}
   };
   const run=()=>runDecamPjsrStages(f.trans,f.remote,f.channel,endpoint);
   if(expected){
      assert.throws(run,expected);
      assert.deepEqual(requested,["Orion"]);
      assert.deepEqual(attested,[]);
   }else{
      assert.deepEqual(run(),["MODEL_READ_BACK","NATIVE_CAUSE_UNPROVEN"]);
      assert.deepEqual(requested,["Orion","M20"]);
      assert.deepEqual(attested,requested);
   }
   assert.deepEqual(f.seen.mgc,expectedMgc);
   assert.deepEqual([opens,closes],[1,1]);
   rows.push({case:mode,requested,mgc:f.seen.mgc,attested,onePipe:true});
}
console.log(JSON.stringify({cases:rows,pjsrFileSimulated:true,nativeApisSimulated:true,
   canonicalAdmissionRequested:false,pixInsightStarted:false,scientificClosures:0}));