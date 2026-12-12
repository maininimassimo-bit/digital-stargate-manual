"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const Module=require("node:module");
const {createDecamNativeOperations}=require("./operazioni-native.js");
const hash=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
function pinned(source,sha256) {
   assert.equal(hash(fs.readFileSync(source)),sha256);
   return Module.createRequire(source)(source);
}
const {createDecamStageFiles}=pinned("O:/BKL046-MARS-DECam-artefatti-PJSR-20261203/artefatti.js",
   "32cde53f5c48b64db836264a364153f8a16b50ed15ac2a881bd703789d54a952");
const receipts=pinned("O:/BKL046-MARS-DECam-ricevute-PJSR-20261203/ricevute.js",
   "9d9c1d352814c43e70590e0999aa9628321b78b13cf0ddcb0aa136ad229fe385");
const root=fs.mkdtempSync("O:/BKL046-native-callback-fixture-").replaceAll("\\","/");
const scope=path.join(root,crypto.randomUUID()).replaceAll("\\","/")+"/";
fs.mkdirSync(scope);
const io={exists:fs.existsSync,size:p=>fs.statSync(p).size,read:fs.readFileSync,hashBytes:hash,
          utf8:text=>Buffer.from(text,"utf8"),write:(p,data)=>fs.writeFileSync(p,data,{flag:"wx"}),
          move:(source,target)=>{fs.linkSync(source,target);fs.unlinkSync(source);}};
const fields=["Orion","M20"];
const base={operation:"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001",reservation:scope.split("/").at(-2),
            session:2,request:"fixture-request"};
const plan={scope:base,fields:{}};
const inputs={};
const owned=new Set();
let live=true, exclusive=true, utc=0;
function write(p,data){
   fs.writeFileSync(p,data,{flag:"wx"});
   owned.add(p);
}
for(const [index,field] of fields.entries()){
   const n=index+1;
   const source=scope+"fixture-"+field+".fits";
   const pixels=Buffer.from("source pixel fixture for "+field);
   write(source,pixels);
   const pin=hash(pixels);
   const calibrated=scope+"stage-"+n+"-calibrated.xisf";
   const model=scope+"stage-"+n+"-model.xisf";
   plan.fields[field]={invocation:field+"-fixture",spfc:{field,inputFits:source,inputFitsSha256:pin,outputXisf:calibrated},
                       mgc:{inputXisf:calibrated,outputXisf:model}};
   inputs[field]={fits:{path:source,byteLength:pixels.length,sha256:pin},binding:{
      inputSha256:pin,settingsSha256:"a".repeat(64),catalogSha256:"b".repeat(64),
      pixInsightSha256:"c".repeat(64),configuredGaiaSha256:"d".repeat(64),
      filterExports:{baselineCatalogSha256:"e".repeat(64),readbackCatalogSha256:"f".repeat(64)}
   }};
}
const ops=createDecamNativeOperations(plan,{directory:scope,inputs,fileIO:io,assertAdmitted:()=>live,
   assertConsoleExclusive:()=>exclusive,utcNow:()=>new Date(1796083200000 + utc++).toISOString(),
   requestIO:{readRequest:n=>({sha256:hash("request"+n)}),hashAscii:hash},
   receipts,createStageFiles:createDecamStageFiles});
const results=[];
try {
   for(const [index,field] of fields.entries()){
      const n=index+1, current=plan.fields[field];
      const slot={...base,field,invocation:current.invocation};
      const h=ops.spfcHooks(slot,n);
      assert(ops.verifyRequest(slot,n,hash("request"+n)));
      assert(!ops.verifyRequest(slot,n,"0".repeat(64)));
      assert.throws(()=>h.assertAdmittedInput(current.spfc,current.spfc.inputFits+"x"),/INPUT_FITS/);
      h.assertAdmittedInput(current.spfc,current.spfc.inputFits);
      h.assertFreshOutput(current.spfc,current.spfc.outputXisf);
      const begin=h.mark("SPFC_CALIBRATION_START"),end=h.mark("SPFC_CALIBRATION_END");
      write(current.spfc.outputXisf,Buffer.from("calibrated "+field));
      const observed=h.holdSavedOutput(current.spfc,current.spfc.outputXisf);
      const spfc=h.publishSpfcObservation(current.spfc,observed,{
         executeGlobal:true,isValid:true,startOrdinal:begin,endOrdinal:end,processSettings:{},properties:[],
         xisfReadback:{endOrdinal:h.mark("SPFC_XISF_READBACK"),properties:[]},
         formatReadback:{field,inputFitsSha256:current.spfc.inputFitsSha256,xisfSha256:observed.sha256}
      });
      observed.close();
      const ready=ops.holdCalibration(slot,n,spfc);
      owned.add(scope+"stage-"+n+"-calibration.json");
      assert.throws(()=>ops.holdCalibration(slot,n,spfc),/REPLAY/);
      const m=ops.mgcHooks(slot,n,ready);
      m.assertAdmittedInput(current.mgc,current.mgc.inputXisf);
      m.assertFreshOutput(current.mgc,current.mgc.outputXisf);
      exclusive=false;
      assert.throws(()=>m.assertConsoleExclusive(),/CONSOLE_SCOPE/);
      exclusive=true;
      m.assertConsoleExclusive();
      const startOrdinal=m.mark("MGC_START"),endOrdinal=m.mark("MGC_END");
      const consoleBytes=Buffer.from([0xef,0xbb,0xbf,field.length,0x0d,0x0a]);
      const consolePin=m.retainConsole(current.mgc,consoleBytes);
      const log=scope+"stage-"+n+"-console.txt";
      owned.add(log);
      assert.deepEqual(fs.readFileSync(log),consoleBytes);
      const valid=field==="Orion";
      let model=null;
      if(valid){
         write(current.mgc.outputXisf,Buffer.from("model fixture"));
         const output=m.holdSavedModel(current.mgc,current.mgc.outputXisf);
         model=m.retainModelEvidence(current.mgc,output,{readWithoutNormalization:true,endOrdinal:m.mark("MGC_MODEL_READBACK")});
         output.close();
      }
      const mgc=m.publishMgcEvidence(current.mgc,{scope:slot,nativeStatus:{executeGlobal:valid,isValid:valid},
         startOrdinal,endOrdinal,console:consolePin,model,outcome:valid?"MODEL_READ_BACK":"NATIVE_CAUSE_UNPROVEN"});
      const evidence=ops.freezeEvidence(slot,n,ready,mgc).evidence;
      assert.equal(evidence.record.consoleSha256,hash(consoleBytes));
      assert.strictEqual(evidence.record.terminalDiagnostic,null);
      assert.throws(()=>ops.freezeEvidence(slot,n,ready,mgc),/EVIDENCE_ORDER/);
      results.push({field,startOrdinal,endOrdinal,cause:evidence.nativeOutcome,consoleReadback:true});
   }
   assert(results[0].endOrdinal<results[1].startOrdinal);
   live=false;
   assert.throws(()=>ops.spfcHooks({...base,field:"Orion",invocation:"Orion-fixture"},1),/ADMISSION/);
} finally {
   for(const p of owned)if(fs.existsSync(p))fs.unlinkSync(p);
   fs.rmdirSync(scope);
   fs.rmdirSync(root);
}
console.log(JSON.stringify({fields:results,actualNTFS:true,nativeApisSimulated:true,
   canonicalAdmissionRequested:false,pixInsightStarted:false,scientificClosures:0}));