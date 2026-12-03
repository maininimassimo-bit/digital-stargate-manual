"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const path=require("node:path");
const {execFileSync}=require("node:child_process");
const {configureDecamWorkingXspd}=require("./profilo.js");
const tool=path.join(__dirname,"verifica-fixture.py");
const hashBytes=raw=>crypto.createHash("sha256").update(raw).digest("hex");
function python(mode,payload) {
   return JSON.parse(execFileSync(process.env.DSG_TEST_PYTHON,["-I","-S","-B",tool,mode],
        {input:payload===undefined?undefined:JSON.stringify(payload),timeout:5000,maxBuffer:4*1024*1024}));
}
const fixture=python("fixture");
const raw=Object.fromEntries(Object.entries(fixture).map(([k,v])=>[k,Buffer.from(v,"base64")]));
const reservation="a876f9f3-37ee-4ac5-ac33-375aeba58942";
const plan={slot:221,reservation,directory:"O:/fixture/"+reservation+"/",fragmentSha256:hashBytes(raw.fragment)};
plan.fragment=plan.directory+"decam-fragment.xspd";
const results=[];
for(const [mode,wanted,count] of [
   ["valid",null,3],["wrong-slot",/SCOPE/,0],["live-lost",/ISOLATION/,0],
   ["early-collision",/COLLISION/,0],["baseline-altered",/BASELINE/,1],
   ["merge-refused",/TASK/,2],["readback-altered",/READBACK/,3],
]){
   const bag=new Map([[plan.fragment,raw.fragment]]);
   if(mode==="early-collision")bag.set(plan.directory+"filters-before.xspd",Buffer.from("previous"));
   const io={exists:p=>bag.has(p),size:p=>(bag.get(p)||[]).length,read:p=>bag.get(p),hashBytes};
   const seen=[];
   let merged=false;
   class Filter {
      static Task_ExportXML=1;
      static Task_MergeXML=2;
      executeGlobal(){
         assert(this.noGUIMessages);
         seen.push(this.task);
         if(this.task===Filter.Task_ExportXML){
            assert(!bag.has(this.path));
            bag.set(this.path,merged?(mode==="readback-altered"?raw.altered:raw.readback)
                                    :(mode==="baseline-altered"?raw.altered:raw.baseline));
            return true;
         }
         assert.equal(this.task,Filter.Task_MergeXML);
         assert.equal(this.path,plan.fragment);
         if(mode==="merge-refused")return false;
         merged=true;
         return true;
      }
   }
   function send(...pairs){
      return Object.fromEntries(pairs.map(([name,ref])=>[name,bag.get(ref.path).toString("base64")]));
   }
   const run=()=>configureDecamWorkingXspd({...plan,slot:mode==="wrong-slot"?220:221},io,Filter,
      ()=>mode!=="live-lost",
      (before,fragment)=>python("before",send(["before",before],["fragment",fragment])).proof===true,
      (before,after,fragment)=>python("after",send(["before",before],["after",after],["fragment",fragment])).proof);
   if(wanted)assert.throws(run,wanted);
   else {
      const out=run();
      assert.equal(out.grayFilterName,"BKL046 DECam r DR1 Instrument Relative v1");
      assert.equal(out.deviceQECurveName,"Ideal QE curve");
      assert.equal(out.spectralFragmentSha256,plan.fragmentSha256);
   }
   assert.equal(seen.length,count);
   if(mode==="early-collision")assert.equal(bag.get(plan.directory+"filters-before.xspd").toString(),"previous");
   results.push({case:mode,tasks:seen});
}
console.log(JSON.stringify({cases:results,actualFactoryAndCurveVerified:true,filterManagerSimulated:true,
   canonicalAdmissionRequested:false,pixInsightStarted:false,scientificClosures:0}));