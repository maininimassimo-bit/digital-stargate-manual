"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const Module=require("node:module");
const {sealDecamCalibration,sealDecamMgcEvidence}=require("./ricevute.js");
const artifactSource="O:/BKL046-MARS-DECam-artefatti-PJSR-20261203/artefatti.js";
const hash=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
assert.equal(hash(fs.readFileSync(artifactSource)),"32cde53f5c48b64db836264a364153f8a16b50ed15ac2a881bd703789d54a952");
const {createDecamStageFiles}=Module.createRequire(artifactSource)(artifactSource);
const a=JSON.parse(fs.readFileSync(0,"utf8"));
const root=fs.mkdtempSync("O:/BKL046-receipt-fixture-").replaceAll("\\","/");
const scope=path.join(root,crypto.randomUUID()).replaceAll("\\","/")+"/";
fs.mkdirSync(scope);
const io={exists:fs.existsSync,size:p=>fs.statSync(p).size,read:fs.readFileSync,hashBytes:hash,
          utf8:text=>Buffer.from(text,"utf8"),write:(p,data)=>fs.writeFileSync(p,data,{flag:"wx"}),
          move:(source,target)=>{fs.linkSync(source,target);fs.unlinkSync(source);}};
const files=createDecamStageFiles(scope,a.stage,()=>true,io);
try {
   const image=Buffer.from(a.calibrated,"base64"), console=Buffer.from(a.console,"base64");
   fs.writeFileSync(files.path("calibratedImage"),image,{flag:"wx"});
   const ready=sealDecamCalibration(a.scope,a.binding,a.spfc,files);
   const pin=files.writeConsole(console);
   assert.deepEqual(fs.readFileSync(files.path("console")),console);
   const mgc={...a.mgc,console:pin,model:null};
   if(a.model!==null){
      fs.writeFileSync(files.path("model"),Buffer.from(a.model,"base64"),{flag:"wx"});
      mgc.model={...a.modelProof,pin:files.pinOutput("model")};
   }
   assert.throws(()=>sealDecamMgcEvidence(a.scope,ready,{...mgc,nativeStatus:null},files,a.time),/MGC_STATUS/);
   assert.throws(()=>sealDecamMgcEvidence(a.scope,ready,{...mgc,outcome:"UNEXPECTED_OUTPUT_ON_FAILURE"},files,a.time),/MGC_OUTCOME/);
   assert.throws(()=>sealDecamMgcEvidence(a.scope,ready,{...mgc,scope:{...a.scope,field:"other"}},files,a.time),/MGC_SCOPE/);
   const out=sealDecamMgcEvidence(a.scope,ready,mgc,files,a.time);
   process.stdout.write(JSON.stringify({...out,calibration:fs.readFileSync(files.path("calibration")).toString("base64"),negativeCases:3}));
} finally {
   for(const name of ["calibration","calibratedImage","console","model"]){
      const target=files.path(name);
      if(fs.existsSync(target))fs.unlinkSync(target);
   }
   fs.rmdirSync(scope);
   fs.rmdirSync(root);
}