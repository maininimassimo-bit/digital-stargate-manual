"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {createDecamStageFiles,decamPjsrFileIO}=require("./artefatti.js");
const hash=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const cases=[];
let mutateWrite=false, denyAfterWrite=false, live=true, currentScope, owned=[];
globalThis.FileInfo=class {
   constructor(p){this.size=fs.statSync(p).size;}
};
globalThis.ByteArray={stringToUTF8:text=>Buffer.from(text,"utf8")};
globalThis.CryptographicHash=class {
   static SHA256=1;
   constructor(kind){assert.equal(kind,1);}
   hash(bytes){return {toHex:()=>hash(bytes)};}
};
globalThis.File=class {
   static exists(p){return fs.existsSync(p);}
   static readFile(p){return fs.readFileSync(p);}
   static move(source,target){fs.linkSync(source,target);fs.unlinkSync(source);owned.push(target);}
   createForWriting(p){this.fd=fs.openSync(p,"wx");owned.push(p);}
   write(bytes){
      fs.writeFileSync(this.fd,mutateWrite?Buffer.alloc(bytes.length):bytes);
      if(denyAfterWrite)live=false;
   }
   flush(){fs.fsyncSync(this.fd);}
   close(){fs.closeSync(this.fd);}
};
const root=fs.mkdtempSync("O:/BKL046-PJSR-artifact-fixture-").replaceAll("\\","/");
const scope=path.join(root,crypto.randomUUID()).replaceAll("\\","/")+"/";
fs.mkdirSync(scope);
const consoleBytes=Buffer.from([0xef,0xbb,0xbf,0x41,0x0d,0x0a,0xe9,0x00,0x42,0x0a]);
function fresh(stage=1) {
   currentScope=createDecamStageFiles(scope,stage,()=>live,decamPjsrFileIO());
   return currentScope;
}
function create(p,data){fs.writeFileSync(p,data,{flag:"wx"});owned.push(p);}
function reset(){
   for(const p of owned)if(fs.existsSync(p))fs.unlinkSync(p);
   owned=[];
   live=true;
   mutateWrite=false;
   denyAfterWrite=false;
}
function test(label,fn){
   try {fn();cases.push(label);}
   finally {reset();}
}
try {
   for(const stage of [1,2])test("valid-stage-"+stage,()=>{
      const f=fresh(stage);
      create(f.path("calibratedImage"),Buffer.from("xisf fixture"));
      const calibrated=f.pinOutput("calibratedImage",hash(Buffer.from("xisf fixture")));
      const cal=f.writeCalibration({nativeStatus:true,label:"Ω"});
      const out=f.writeConsole(consoleBytes);
      if(stage===1){
         create(f.path("model"),Buffer.from("model fixture"));
         f.pinOutput("model");
      }
      const pins=f.pins(stage===1);
      assert.equal(pins.calibration.sha256,hash(fs.readFileSync(f.path("calibration"))));
      assert.equal(pins.calibratedImage,calibrated);
      assert.equal(pins.calibration,cal);
      assert.equal(out.sha256,hash(consoleBytes));
      assert.deepEqual(fs.readFileSync(f.path("console")),consoleBytes);
      assert.throws(()=>f.writeConsole(consoleBytes),/REPLAY/);
   });
   test("preexisting-target",()=>{
      const f=fresh();
      create(f.path("console"),Buffer.from("existing"));
      assert.throws(()=>f.writeConsole(consoleBytes),/COLLISION/);
      assert.equal(fs.readFileSync(f.path("console"),"ascii"),"existing");
   });
   test("preexisting-temp",()=>{
      const f=fresh();
      create(f.path("console")+".writing",Buffer.from("existing"));
      assert.throws(()=>f.writeConsole(consoleBytes),/COLLISION/);
      assert(!fs.existsSync(f.path("console")));
   });
   test("altered-write",()=>{
      const f=fresh();mutateWrite=true;
      assert.throws(()=>f.writeConsole(consoleBytes),/PUBLICATION/);
      assert(!fs.existsSync(f.path("console")));
   });
   test("admission-lost-during-write",()=>{
      const f=fresh();denyAfterWrite=true;
      assert.throws(()=>f.writeConsole(consoleBytes),/ADMISSION/);
      assert(!fs.existsSync(f.path("console")));
   });
   test("wrong-output-pin",()=>{
      const f=fresh();
      create(f.path("calibratedImage"),Buffer.from("xisf fixture"));
      assert.throws(()=>f.pinOutput("calibratedImage","0".repeat(64)),/OUTPUT_HASH/);
      assert.throws(()=>f.pinOutput("calibratedImage"),/REPLAY/);
   });
   test("nonfinite-calibration",()=>{
      const f=fresh();
      assert.throws(()=>f.writeCalibration({value:Infinity}),/NONFINITE/);
      assert(!fs.existsSync(f.path("calibration")));
   });
   test("incomplete",()=>{
      const f=fresh();
      f.writeConsole(consoleBytes);
      assert.throws(()=>f.pins(false),/INCOMPLETE/);
   });
   assert.throws(()=>createDecamStageFiles(scope.replace("O:/","C:/"),1,()=>true,decamPjsrFileIO()),/SCOPE/);
} finally {
   fs.rmdirSync(scope);
   fs.rmdirSync(root);
}
console.log(JSON.stringify({cases,pjsrFileSimulated:true,actualNTFSUsed:true,rawConsoleVerified:true,
    pixInsightStarted:false,canonicalAdmissionRequested:false}));