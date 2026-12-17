"use strict";

const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const {execFileSync}=require("node:child_process");
const {bindZtfSpectralExports}=require("./esporta.js");
const {configureZtfWorkingXspd}=require("./profilo.js");
const hashBytes=value=>crypto.createHash("sha256").update(value).digest("hex");
function python(mode, input) {
    return JSON.parse(execFileSync(process.env.DSG_TEST_PYTHON,
        ["-I","-S","-B",path.join(__dirname,"verifica.py"),mode],
        {input:input===undefined?undefined:JSON.stringify(input),timeout:5000,maxBuffer:4*1024*1024}));
}
const fixture=python("fixture");
const raw=Object.fromEntries(Object.entries(fixture).map(([name,value])=>[name,Buffer.from(value,"base64")]));
const encode=ref=>fs.readFileSync(ref.path).toString("base64");
const io={exists:fs.existsSync,size:leaf=>fs.statSync(leaf).size,read:fs.readFileSync,hashBytes};

function test(mode) {
    const scratch=fs.mkdtempSync(path.join(__dirname,"xspd-replica-"));
    const reservation=crypto.randomUUID();
    const directory=path.join(scratch,reservation).replace(/\\/g,"/")+"/";
    fs.mkdirSync(directory);
    const scope={operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",request:"fixture",reservation,
        session:2,subjectSha256:"1".repeat(64)};
    const fragment=directory+"ztf-fragment.xspd";
    const plan={
        scope,launchDescriptorSha256:"2".repeat(64),nonce:"3".repeat(32),
        fields:{Orion:{invocation:"orion-fixture"},M20:{invocation:"m20-fixture"}},
        xspd:{slot:221,reservation,directory,fragment,fragmentSha256:hashBytes(raw.fragment)},
    };
    fs.writeFileSync(fragment,raw.fragment,{flag:"wx"});
    const calls=[];
    let initialized=false, expired=false, prepared=null, base=null, material=null;
    class Filter {
        static Task_ExportXML=1;
        static Task_MergeXML=2;
        executeGlobal(){
            if(this.task===Filter.Task_MergeXML){
                assert.equal(this.path,fragment);
                initialized=true;
                return true;
            }
            assert.equal(this.task,Filter.Task_ExportXML);
            const staged=/stage-/.test(this.path);
            if(staged){
                calls.push(path.basename(this.path));
                if(mode==="expired" && this.path.endsWith("stage-1-before-spfc.xspd")) expired=true;
            }
            const result=initialized?(staged &&
                mode==="qeDrift" && this.path.endsWith("stage-2-after-spfc.xspd") ? raw.altered : raw.regenerated) : raw.baseline;
            fs.writeFileSync(this.path,result,{flag:"wx"});
            return true;
        }
    }
    const supervisor={
        live(candidate){assert.deepEqual(candidate,scope);return !expired;},
        authorizeBaseline(candidate,before,input){
            assert.deepEqual(candidate,scope);
            base=encode(before);material=encode(input);
            return python("before",{before:base,fragment:material}).proof===true;
        },
        approveProfile(candidate,before,after,input){
            assert.deepEqual(candidate,scope);
            prepared=python("after",{before:encode(before),after:encode(after),fragment:encode(input)}).proof;
            return prepared;
        },
        holdExport(binding,proposed) {
            const reopened=fs.readFileSync(proposed.path);
            assert.equal(hashBytes(reopened),proposed.sha256);
            const reply=python("live",{before:base,after:reopened.toString("base64"),fragment:material,
                receipt:Buffer.from(JSON.stringify(prepared)).toString("base64")});
            if(reply.proof!==true) throw Error(reply.error);
            const stat=fs.statSync(proposed.path,{bigint:true});
            const bad=mode==="foreignReceipt" && binding.field==="M20";
            return {...binding,...prepared,invocation:bad?"foreign":binding.invocation,exportPin:{
                byteLength:reopened.length,sha256:proposed.sha256,
                objectId:"ntfs:"+stat.dev.toString(16).padStart(16,"0")+":"+stat.ino.toString(16).padStart(32,"0"),
            }};
        }
    };
    try {
        const callbacks=bindZtfSpectralExports(plan,{io,FilterManager:Filter,
            configure:configureZtfWorkingXspd,supervisor,remainsIsolated:(slot,id)=>slot===221&&id===reservation});
        const receipt=callbacks.prepareSpectralProfile(scope);
        if(mode==="collision"){
            fs.writeFileSync(directory+"stage-1-before-spfc.xspd","retained",{flag:"wx"});
        }
        let status="accepted";
        const proofs=[];
        for(const [field,phase] of [["Orion","before"],["Orion","after"],["M20","before"],["M20","after"]]){
            const binding={...scope,field,phase,invocation:plan.fields[field].invocation,
                descriptorSha256:plan.launchDescriptorSha256,nonce:plan.nonce};
            if(mode==="wrongBinding") binding.session+=1;
            try {
                proofs.push(callbacks.readSpectralProfile(binding,receipt).exportPin.objectId);
                if(mode==="replay") callbacks.readSpectralProfile(binding,receipt);
            } catch(error) {
                status=error.message;
                break;
            }
        }
        const expected={
            ordinary:["accepted",4,4],collision:["ZTF_PJSR_XSPD_EXPORT_COLLISION",0,0],
            wrongBinding:["ZTF_PJSR_XSPD_EXPORT_BINDING",0,0],expired:["ZTF_PJSR_XSPD_EXPORT_ADMISSION",1,0],
            replay:["ZTF_PJSR_XSPD_EXPORT_BINDING",1,1],qeDrift:["ZTF_PROFILE_CATALOG_READBACK",4,3],
            foreignReceipt:["ZTF_PJSR_XSPD_EXPORT_RECEIPT",3,2],
        };
        assert.deepEqual([status,calls.length,proofs.length],expected[mode]);
        assert.equal(new Set(proofs).size,proofs.length);
        if(mode==="collision") assert.equal(fs.readFileSync(directory+"stage-1-before-spfc.xspd","utf8"),"retained");
        return {mode,status,paths:calls,receipts:proofs.length};
    } finally {
        for(const leaf of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,leaf));
        fs.rmdirSync(directory);
        fs.rmdirSync(scratch);
    }
}
const results=["ordinary","collision","wrongBinding","expired","replay","qeDrift","foreignReceipt"].map(test);
console.log(JSON.stringify({schema:"BKL046_ZTF_PJSR_FILTER_EXPORT_ADAPTER_FIXTURE_V1",results,
    realNtfsExports:true,filterManagerSimulated:true,nativeAdmission:false,pixInsightStarted:false},null,2));
