"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const width=3072,height=3080,count=width*height;
const selected=fs.readFileSync(input.template);
const mainOffset=16+selected.readUInt32LE(8);
const sourceHeader=selected.subarray(16,mainOffset).toString("utf8");
const windows=[];
const closed=[];
const unrelated={isNull:false,mainView:{id:"preexisting"},forceClose(){throw Error("TOUCHED_EXISTING_VIEW");}};
windows.push(unrelated);
let contacts=0,opened=0,outputWasSaved=false;

class Image {
    constructor(samples){
        Object.assign(this,{samples,width,height,numberOfChannels:1,numberOfNominalChannels:1,
            isReal:true,bitsPerSample:32});
    }
    getSamples(out,x0,y0,x1,y1,ch){
        assert.equal(ch,0);
        out.set(this.samples.subarray(y0*width,y1*width));
    }
    setSamples(input,x0,y0,x1,y1,ch){
        assert.equal(ch,0);
        this.samples.set(input,y0*width);
    }
}
const ImageWindow={windows,open(file,id,hints,copy){
    assert.equal(copy,true);
    assert(hints.includes("no-normalize"));
    if(input.mode==="existingView")return [unrelated];
    const raw=fs.readFileSync(file);
    const offset=16+raw.readUInt32LE(8);
    const samples=new Float32Array(count);
    for(let i=0;i<count;i++)samples[i]=raw.readFloatLE(offset+4*i);
    if(input.mode==="reopenDiffers"&&id.endsWith("_reread"))samples[0]=0.5;
    const native={isNull:false,mainView:{id,image:new Image(samples),
        beginProcess(){assert(id.endsWith("_working"));},endProcess(){}},
        saveAs(file,query,messages,strict,overwrite){
            assert(id.endsWith("_working"));
            assert.deepEqual([query,messages,strict,overwrite],[false,false,true,true]);
            const data=Buffer.from(samples.buffer);
            if(input.mode==="savedDiffers")data.writeFloatLE(0.5,0);
            const xml=Buffer.from(sourceHeader.replace(/checksum="sha-256:[0-9a-f]{64}"/,
                'checksum="sha-256:'+sha(data)+'"'),"utf8");
            assert.equal(xml.length,mainOffset-16);
            fs.writeFileSync(file,Buffer.concat([selected.subarray(0,16),xml,data]),{flag:"wx"});
            outputWasSaved=true;
            return true;
        },
        forceClose(){closed.push(id);this.isNull=true;if(input.mode==="closeFailure"&&id.endsWith("_reread"))throw Error("ORION_WINDOW_CLOSE_FAILED");}
    };
    opened++;
    windows.push(native);
    return [native];
}};
class FakeHash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>sha(bytes)};}
}
const env=vm.createContext({ImageWindow,File:{exists:name=>fs.existsSync(name)},UndoFlag:{NoSwapFile:17},
    CryptographicHash:FakeHash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
for(const name of ["pixel_orion.js","working_orion.js","trasporto_scientifico.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,name),"utf8"),env);
const io={openLocalPipe(address){
    contacts++;
    const fd=fs.openSync(address,"r+");
    return {send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
        receiveAcceptance(){
            function read(size){
                const data=Buffer.alloc(size);
                if(fs.readSync(fd,data,0,size,null)!==size)throw Error("ORION_PIPE_CLOSED");
                return data.toString("ascii");
            }
            return read(parseInt(read(4),16));
        },close(){fs.closeSync(fd);}};
}};
const supervisor=env.bindScientificSupervisorTransport(input.pin,input.nonce,"Orion",io,()=>true,"ORION");
let result=null,error=null;
try{
    result=env.applyNativeOrionWorkingCopy(input.scope,input.paths,input.baseline,input.model,supervisor,(file,cap)=>{
        const bytes=fs.readFileSync(file);
        assert(bytes.length<=cap);
        return {sha256:sha(bytes),byteLength:bytes.length};
    });
} catch(failed){error=failed.message;}
finally{supervisor.close();}
assert.equal(closed.length,opened);
assert.equal(unrelated.isNull,false);
console.log(JSON.stringify({contacts,opened,closed:closed.length,outputWasSaved,result,error}));
