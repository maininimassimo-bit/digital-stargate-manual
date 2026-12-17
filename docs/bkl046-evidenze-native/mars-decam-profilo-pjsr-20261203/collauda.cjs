"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const hash=text=>crypto.createHash("sha256").update(text).digest("hex");
const source=[
   ["BKL046-MARS-DECam-Gaia-ingresso-v1/gaia-guard.js","0cb252bd4ba3ee67fae63feeb32ebc008b50bf38d50c18e637fbaf780171b5aa"],
   ["BKL046-MARS-DECam-Gaia-ingresso-v1/configura-gaia.js","b6bbbacb90c4c98796a392c3c4199efd048d28b5a4f08e8e0fef28b052cc9aa1"],
   ["BKL046-MARS-DECam-profilo-XSPD-20261203/profilo.js","50c03f438417fa8f8e8cbb3bedc97a461d11c91f84f69ae4f31a174c65318e19"],
   ["BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203/componi-profilo.js","a71e8295ea6543d240ae7446e233a3c6e0fbaf2fc1e66ea1ccd1f9c55c92c2f2"],
].map(([name,digest])=>{
   const bytes=fs.readFileSync("O:/"+name);
   assert.equal(hash(bytes),digest);
   return bytes.toString("utf8");
});
source.push(fs.readFileSync(path.join(__dirname,"pipe-attestazione.js"),"utf8"));
source.push(fs.readFileSync(path.join(__dirname,"ingresso-profilo.js"),"utf8"));
const profiles="O:/BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203/";
const settings=JSON.parse(fs.readFileSync(profiles+"settings-candidata.json"));
const summary=JSON.parse(fs.readFileSync(profiles+"riscontro.json"));
const fragment=fs.readFileSync(profiles+"decam-fragment.xspd");
const reservation="a876f9f3-37ee-4ac5-ac33-375aeba58942";
const directory="O:/fixture/"+reservation+"/";
const endpoint="\\\\.\\pipe\\BKL046-MARS-PIPE-"+"a".repeat(32);
const binding={plan:{scope:{reservation,session:2,request:"fixture",operation:"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"},
              nonce:"b".repeat(32),descriptorSha256:summary.descriptorSha256,gaiaPaths:summary.gaiaPaths,
              fields:{Orion:{invocation:"orion-fixture"},M20:{invocation:"m20-fixture"}}},
   profile:{...summary,settings,reservation},inputs:{Orion:{binding:{}},M20:{binding:{}}},directory,endpoint};
function canonical(row){
   if(Array.isArray(row))return "["+row.map(canonical).join(",")+"]";
   if(row&&typeof row==="object")return "{"+Object.keys(row).sort().map(key=>JSON.stringify(key)+":"+canonical(row[key])).join(",")+"}";
   return JSON.stringify(row);
}
const rows=[];
for(const [mode,error,count] of [["valid",null,3],["wrong-baseline-ack",/PROFILE_CLIENT_ACK/,1],
                                  ["wrong-readback",/WORKING_XSPD_READBACK/,2],
                                  ["no-confirmation",/PROFILE_CONFIRMATION/,3],
                                  ["gaia-unavailable",/GAIA_SPECTRA_UNAVAILABLE/,0]]) {
   let opened=0,closed=0,pending=Buffer.alloc(0),roster=[],merged=false,stageCalls=0;
   const messages=[];
   const files=new Map([[directory+"decam-fragment.xspd",fragment]]);
   const before=Buffer.from("factory export fixture"),after=Buffer.from("updated export fixture");
   const io={exists:p=>files.has(p),size:p=>(files.get(p)||[]).length,read:p=>files.get(p),hashBytes:hash};
   const globals={
      createDecamRuntime:()=>({assertAdmitted:()=>true,assertConsoleExclusive:()=>true,requestIO:{hashAscii:hash}}),
      decamPjsrFileIO:()=>io,ByteArray:{stringToUTF8:Buffer.from.bind(Buffer)},DataType_ByteArray:1,
      Gaia:class {
         static DataRelease_3_SP=9;
         executeGlobal(){
            if(this.command==="configure")roster=this.databaseFilePaths;
            else{
               assert.equal(this.command,"get-info");
               this.databaseFilePaths=roster;
               this.isValid=true;
               this.databaseHasMeanSpectrumData=mode!=="gaia-unavailable";
            }
            return true;
         }
      },
      FilterManager:class {
         static Task_ExportXML=1;
         static Task_MergeXML=2;
         executeGlobal(){
            if(this.task===1)files.set(this.path,merged?after:before);
            else {assert.equal(this.task,2);merged=true;}
            return true;
         }
      },
      File:class {
         openForReadWrite(name){assert.equal(name,endpoint);opened++;}
         write(data){
            assert.equal(pending.length,0);
            const raw=data.toString("ascii"),message=JSON.parse(raw);
            assert.equal(raw,canonical(message));messages.push(message.schema);
            assert.equal(message.reservation,reservation);
            assert.equal(message.descriptorSha256,summary.descriptorSha256);
            let proof=true;
            if(message.schema==="BKL046_DECAM_PROFILE_BEFORE_V1"){
               assert.equal(message.fragment.sha256,hash(fragment));
               assert.equal(message.configuredGaiaSha256,summary.configuredGaiaSha256);
            }else if(message.schema==="BKL046_DECAM_PROFILE_AFTER_V1"){
               assert.equal(message.after.sha256,hash(after));
               proof={...settings.spectralBinding,baselineCatalogSha256:hash(before),
                      readbackCatalogSha256:mode==="wrong-readback"?"f".repeat(64):hash(after)};
            }else{
               assert.equal(message.schema,"BKL046_DECAM_PROFILE_CONFIRM_V1");
               assert.equal(message.settingsSha256,summary.settingsSha256);
               proof=mode!=="no-confirmation";
            }
            const reply=canonical({proof,requestSha256:mode==="wrong-baseline-ack"?"0".repeat(64):hash(data)});
            pending=Buffer.from(reply.length.toString(16).padStart(4,"0")+reply,"ascii");
         }
         flush(){}
         read(_type,size){
            const data=pending.subarray(0,size);
            pending=pending.subarray(size);
            return data;
         }
         close(){closed++;}
      },
      sealDecamCalibration(){},sealDecamMgcEvidence(){},createDecamStageFiles(){},
      createDecamNativeOperations(_plan,environment){
         assert.equal(environment.inputs.Orion.binding.filterExports.readbackCatalogSha256,hash(after));
         assert.equal(environment.inputs.M20.binding.settingsSha256,summary.settingsSha256);
         return {};
      }
   };
   const context=vm.createContext(globals);
   vm.runInContext(source.join("\n"),context);
   context.runDecamPjsrStages=function(plan,ops,name,wire){
      assert.equal(name,endpoint);
      assert.equal(opened,1);
      wire.close();
      ++stageCalls;
      return "SCIENCE_ENTRY_REACHED_FIXTURE";
   };
   const run=()=>context.runDecamPjsrEntry(binding);
   if(error)assert.throws(run,error);
   else assert.equal(run(),"SCIENCE_ENTRY_REACHED_FIXTURE");
   assert.deepEqual([messages.length,opened,closed,stageCalls],[count,1,1,error?0:1]);
   rows.push({case:mode,profileMessages:messages,scienceEntryReached:!!stageCalls,opened,closed});
}
console.log(JSON.stringify({cases:rows,profileAndScienceSharePipe:true,gaiaAndFilterManagerSimulated:true,
   canonicalAdmissionRequested:false,pixInsightStarted:false}));