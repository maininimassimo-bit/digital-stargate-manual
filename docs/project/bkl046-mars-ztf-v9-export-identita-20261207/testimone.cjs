"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const assert=require("node:assert/strict");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
let closed=0;
const prior={isNull:false,mainView:{id:"preexisting"},forceClose(){throw Error("TOUCHED_EXISTING_VIEW");}};
const ImageWindow={windows:[prior],open(file,name,...rest){
    assert.equal(file,input.source);
    assert.deepEqual(rest,["no-normalize non-interactive verbosity 0",true]);
    if(input.mode==="existingView")return [prior];
    return [{isNull:false,mainView:{id:name},saveAs(destination,...args){
        assert.deepEqual(args,[false,false,true,true,"non-interactive"]);
        fs.copyFileSync(input.template,destination,fs.constants.COPYFILE_EXCL);
        return true;
    },forceClose(){
        this.isNull=true;
        closed++;
        if(input.mode==="closeFailed")throw Error("FIXTURE_CLOSE_FAILED");
    }}];
}};
class Hash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>sha(bytes)};}
}
const env=vm.createContext({ImageWindow,File:{exists:name=>fs.existsSync(name)},
    CryptographicHash:Hash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
for(const f of ["trasporto_scientifico.js","identita.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,f),"utf8"),env);
const library={openLocalPipe(endpoint){
    const fd=fs.openSync(endpoint,"r+");
    return {send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
        receiveAcceptance(){
            function read(size){
                const bytes=Buffer.alloc(size);
                if(fs.readSync(fd,bytes,0,size,null)!==size)throw Error("IDENTITY_PIPE_CLOSED");
                return bytes.toString("ascii");
            }
            return read(parseInt(read(4),16));
        },close(){fs.closeSync(fd);}};
}};
const {field,root,nonce,invocations,scope}=input;
const plan={nonce,fields:Object.fromEntries(["Orion","M20"].map((item,i)=>[item,
    {invocation:invocations[item],spfc:{orientationPolicy:{maxArcsec:1e-6},outputXisf:root+"/stage-"+(i+1)+"-calibrated.xisf"}}]))};
const pins={Orion:{endpoint:"other-orion"},M20:{endpoint:"other-m20"}};
pins[field]=input.pin;
const attest=env.bindZtfIdentityExport(scope,plan,{root,pins,library,
    otherEndpoints:[],assertLive:(_,chosen)=>field===chosen,readFilePin(name,cap){
        const raw=fs.readFileSync(name);
        assert(raw.length<=cap);
        return {sha256:sha(raw),byteLength:raw.length};
    }});
const baseline=input.mode==="wrongBaseline"?{...input.baseline,sha256:"0".repeat(64)}:input.baseline;
let result=null,error=null;
try{result=attest(scope,{field,pin:baseline});}catch(failed){error=failed.message;}
console.log(JSON.stringify({result,error,closed,preexistingIntact:!prior.isNull}));