const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const [deps,work,refFile,report]=process.argv.slice(2);
const {createStorage}=require(path.join(deps,"storage.cjs"));
const {createStorageProtocol}=require(path.join(deps,"storage_wire.cjs"));
const hash=value=>crypto.createHash("sha256").update(value).digest("hex");
const ref=JSON.parse(fs.readFileSync(refFile));
const plan=JSON.parse(fs.readFileSync("O:/BKL046-Variable15-bound-20261203/casi.json"));
const files=["raccogli.js","codifica.js","bootstrap.js","storage_external_process.js","terminale.js"];
const sources=files.map(name=>fs.readFileSync(path.join(deps,name),"utf8"));
class Bytes {
   constructor(a){this.raw=Buffer.from(a.buffer,a.byteOffset,a.byteLength);this.length=this.raw.length;}
   static stringToUTF8(s){return new Bytes(Buffer.from(s,"utf8"));}
   toHex(){return this.raw.toString("hex");}
   toBase64(){return this.raw.toString("base64");}
   utf8ToString(){return this.raw.toString("utf8");}
}
class Hash {
   constructor(bits){assert.equal(bits,256);}
   initialize(){this.hash=crypto.createHash("sha256");}
   update(bytes){this.hash.update(bytes.raw);}
   finalize(){return {toHex:()=>this.hash.digest("hex")};}
}
function check(fault){
   const out=path.join(work,fault);
   fs.mkdirSync(out);
   const binding={requestId:"51515151-5151-4151-9151-515151515151",
      reservation:"46464646-4646-4464-9464-464646464646",subjectSha256:"a".repeat(64),
      admissionBindingSha256:"b".repeat(64)};
   const retained={resources:[],processes:[],failures:[]};
   const admission={...binding,pid:3210,creationFiletime:"134400000010000000"};
   let current=true, bridgeError=null, calls=0;
   const marker=[];
   const windows=new Map([["foreign",{mainView:{id:"foreign"}}]]);
   const storage=createStorage({root:out,admission,verifyCurrent:expected=>current?expected:null});
   const wire=createStorageProtocol(storage,binding);
   class Process {
      start(){this.isRunning=true;}
      waitForStarted(){return true;}
      set stdin(frame){
         const req=JSON.parse(frame);
         const senderDigest=req.arguments.sha256;
         if(req.action==="STAGE" && req.arguments.name==="diagnostica-000" && fault==="diagnostics"){
            const raw=Buffer.from(req.arguments.base64,"base64");
            raw[0]^=1;
            req.arguments.base64=raw.toString("base64");
            req.arguments.sha256=hash(raw);
         }
         if(req.action==="SEAL" && fault==="contradiction"){
            const raw=Buffer.from(req.arguments.base64,"base64");
            let offset=12+raw.readUInt32LE(8);
            while(raw.readFloatLE(offset)<=1e-7) offset+=8;
            raw.writeFloatLE(raw.readFloatLE(offset+4)+.01,offset+4);
            req.arguments.base64=raw.toString("base64");
            req.arguments.sha256=hash(raw);
         }
         if(req.action==="SEAL" && fault==="expired") current=false;
         try {
            const reply=JSON.parse(wire(JSON.stringify(req)));
            if(req.action==="STAGE" && req.arguments.name==="diagnostica-000" && fault==="diagnostics") reply.value.sha256=senderDigest;
            if(req.action==="SEAL" && fault==="wrongReceipt") reply.value.sha256="0".repeat(64);
            this.pending=JSON.stringify(reply)+"\n";
         } catch(error) {
            bridgeError=error.message;
            this.pending=JSON.stringify({seq:req.seq,ok:false})+"\n";
            this.exitCode=1;
         }
      }
      get stdout(){const data=this.pending;this.pending="";return data;}
      closeStandardInput(){this.isRunning=false;this.exitCode=this.exitCode??(fault==="dirtyExit"?9:0);this.exitStatus=0;}
      waitForFinished(){return true;}
   }
   class Drizzle {
      toSource(){return JSON.stringify(this);}
      executeGlobal(){
         const spec=plan[calls++];
         const key=[spec.pattern,spec.scene,spec.geometry].join("/");
         for(const [role,id] of [["integrationImageId","int"],["weightImageId","weight"]]){
            this[role]=id;
            windows.set(id,{mainView:{id,image:{width:64,height:64,numberOfChannels:3,isReal:true,
               getSamples(out,rect,channel){
                  out.fill(0);
                  ref.coordinates.forEach(([x,y],i)=>{
                     const [w,s]=ref.predictions[key]["stored:1/2"][i][channel];
                     out[y*64+x]=id==="weight"?w:s??0;
                  });
               }}},forceClose(){windows.delete(id);}});
         }
         return fault!=="drizzleFalse";
      }
   }
   Drizzle.Kernel_Square=1;Drizzle.Kernel_Variable15=2;Drizzle.Abort=3;
   const diagnostics=path.join(out,binding.requestId,"diagnostics.json");

   const context=vm.createContext({ByteArray:Bytes,CryptographicHash:Hash,ExternalProcess:Process,
      ProcessExitStatus:{Normal:0},DrizzleIntegration:Drizzle,CoreApplication:{versionBuild:1719},
      Rect:function(x0,y0,x1,y1){Object.assign(this,{x0,y0,x1,y1});},
      ImageWindow:{get windows(){return [...windows.values()];},windowById:id=>windows.get(id)},
      File:{readFile:p=>new Bytes(fault==="planPin"?Buffer.from("{}"):fs.readFileSync(p))},
      bootstrap:{binding,used:false,nodeExecutable:"fixture",bootstrapEntry:"fixture",generatedDescriptor:"fixture"},
      retained,announce:line=>marker.push(line)});
   for(const source of sources)vm.runInContext(source,context);
   const run=()=>vm.runInContext("finishVariable15Bootstrap(bootstrap,retained,announce)",context);
   const box=path.join(out,binding.requestId);
   const seal=path.join(box,"numerical-seal.json");
   if(fault==="success"){
      const result=run();
      assert.equal(result.cases,72);
      assert.equal(calls,72);
      assert.equal(result.sha256,hash(fs.readFileSync(path.join(box,"numerical","uscite.bin"))));
      assert.deepEqual(marker,[["DSG_BKL046_VARIABLE15_TERMINAL_V1",...Object.values(binding),result.sha256].join(" ")]);
      assert.throws(run,/BOOTSTRAP_CONTEXT/);
   } else {
      assert.throws(run);
      assert.equal(marker.length,0);
      assert.equal(fs.existsSync(seal),["wrongReceipt","dirtyExit"].includes(fault));
      if(fault==="expired") assert.match(bridgeError,/NOT_CURRENT/);
      if(fault==="diagnostics") assert.match(bridgeError,/CFA_DIAG_DIGEST/);
      if(fault==="contradiction") assert.match(bridgeError,/CFA_DIAG_SAMPLE/);
      if(fault==="planPin") assert.equal(calls,0);
      if(fault==="drizzleFalse"){
         assert.equal(calls,1);
         assert.equal(JSON.parse(fs.readFileSync(diagnostics)).cases[0].state,"FAILED");
      }
   }
   assert.deepEqual([...windows.keys()],["foreign"]);
   assert.equal(retained.processes.length,["dirtyExit","expired","diagnostics","contradiction"].includes(fault)?1:0);
   return {fault,calls,seal:fs.existsSync(seal),diagnostics:fs.existsSync(diagnostics),
           markers:marker.length,retainedBridges:retained.processes.length};
}
const cases=["success","expired","wrongReceipt","dirtyExit","drizzleFalse","diagnostics","contradiction","planPin"].map(check);
fs.writeFileSync(report,JSON.stringify({cases,pjsrSimulated:true,nativeExecutions:0,canonicalRegistryAccessed:false},null,2)+"\n",{flag:"wx"});
