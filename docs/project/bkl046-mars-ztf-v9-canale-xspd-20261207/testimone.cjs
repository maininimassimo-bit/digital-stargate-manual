"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const assert=require("node:assert/strict");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const sha=value=>crypto.createHash("sha256").update(value).digest("hex");
class Hash{
    static SHA256=1;
    hash(bytes){return {toHex:()=>sha(bytes)};}
}
const env=vm.createContext({CryptographicHash:Hash,ByteArray:{stringToUTF8:x=>Buffer.from(x,"utf8")}});
for(const f of ["xspd-trasporto.js","spfc_trasporto.js","spfc_hooks.js","verifica_dn.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,f),"utf8"),env);
const io={openLocalPipe(endpoint){
    const fd=fs.openSync(endpoint,"r+");
    return {send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
        receiveAcceptance(){
            function read(size){
                const bytes=Buffer.alloc(size);
                if(fs.readSync(fd,bytes,0,size,null)!==size)throw Error("FIXTURE_PIPE_CLOSED");
                return bytes.toString("ascii");
            }
            return read(parseInt(read(4),16));
        },close(){fs.closeSync(fd);}};
}};
function claim(file){
    const raw=fs.readFileSync(file);
    return {path:file,byteLength:raw.length,sha256:sha(raw)};
}
let result=[],error=null;
const xspd=env.bindZtfXspdSupervisor(input.endpoint,io.openLocalPipe,()=>true);
try{
    const before=claim(input.root+"/filters-before.xspd"),fragment=claim(input.root+"/ztf-fragment.xspd");
    const after=claim(input.root+"/filters-after.xspd");
    assert.equal(xspd.supervisor.authorizeBaseline(input.scope,before,fragment),true);
    const changed=input.mode==="changedBefore"?{...before,sha256:"0".repeat(64)}:before;
    const profile=xspd.supervisor.approveProfile(input.scope,changed,after,fragment);
    assert(profile.qeUnitary);
    for(const [index,name] of ["Orion","M20"].entries()){
        const {spfc,invocation}=input.fields[name];
        const spectral={...input.scope,descriptorSha256:input.descriptor,nonce:input.nonce,
            field:name,invocation};
        const transport=env.bindSpfcSupervisorTransport(input.pins[name],input.nonce,name,io,()=>true);
        const hooks=env.bindNativeSpfcHooks(input.scope,name,spfc,transport);
        try{
            function capture(phase){
                const file=input.root+"/stage-"+(index+1)+"-"+phase+"-spfc.xspd";
                const source=input.mode==="qeDrift" && name==="Orion" && phase==="after" ?
                    input.altered : input.regenerated;
                fs.copyFileSync(source,file,fs.constants.COPYFILE_EXCL);
                const pin=claim(file);
                if(input.mode==="wrongPath" && name==="Orion" && phase==="before")pin.path=input.regenerated;
                let bound={...spectral,phase};
                if(input.mode==="wrongInvocation" && name==="Orion" && phase==="before")bound={...bound,invocation:"other"};
                const proof=xspd.supervisor.holdExport(bound,pin);
                assert.equal(proof.semanticCatalogSha256,profile.semanticCatalogSha256);
            }
            assert(hooks.assertReferencePins(spfc));
            hooks.assertAdmittedInput(spfc,spfc.inputFits);
            if(input.mode!=="missingProof")capture("before");
            assert(hooks.assertEffectiveSpectra(spfc,spfc));
            const start=hooks.mark("SPFC_CALIBRATION_START");
            const end=hooks.mark("SPFC_CALIBRATION_END");
            capture("after");
            assert(hooks.assertEffectiveSpectra(spfc,spfc));
            hooks.assertFreshOutput(spfc,spfc.outputXisf);
            fs.copyFileSync(input.baselines[name],spfc.outputXisf,fs.constants.COPYFILE_EXCL);
            const held=hooks.holdSavedOutput(spfc,spfc.outputXisf);
            const reread=hooks.mark("SPFC_XISF_READBACK");
            const obs={...input.observation,startOrdinal:start,endOrdinal:end,
                xisfReadback:{...input.observation.xisfReadback,endOrdinal:reread}};
            const receipt=hooks.publishSpfcObservation(spfc,held,obs);
            assert(env.verifyZtfSpfcReadback({...spfc,orientationPolicy:{maxArcsec:1e-6}},receipt));
            held.close();
            result.push(name);
        }finally{transport.close();}
    }
}catch(failed){error=failed.message;}
finally{xspd.close();}
console.log(JSON.stringify({result,error}));