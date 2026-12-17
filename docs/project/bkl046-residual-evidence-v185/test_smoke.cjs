"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const root=process.argv[2];
const digest=x=>crypto.createHash("sha256").update(x).digest("hex");
const lock=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
const moduleBytes=new Map(Object.entries(lock.sources).map(([leaf,row])=>{
    const data=fs.readFileSync(row.path);
    assert.equal(digest(data),row.sha256);
    return [leaf,data];
}));
const code=fs.readFileSync(path.join(__dirname,"smoke.js"));
const {createDrizzleOutputTransport}=require(lock.sources["transport.cjs"].path);
const gen=digest("fixture generation");
class ByteArray {
    constructor(raw){this.raw=Buffer.from(raw);}
    get length(){return this.raw.length;}
    at(i){return this.raw[i];}
    toBase64(){return this.raw.toString("base64");}
    static stringToUTF8(text){return new ByteArray(Buffer.from(text,"utf8"));}
    static fromBase64(text){return new ByteArray(Buffer.from(text,"base64"));}
}
const hash=raw=>digest(raw instanceof ByteArray?raw.raw:raw);
const spec={
    schema:"BKL046_PIPE_LAYOUT_SMOKE_V1",build:1719,expectedGeneration:gen,helperSha256:digest("test helper"),handoffSha256:digest("exact handoff"),
    context:{reservation:"17d2152d-42ec-4628-a4e9-2a0c4b563cda",childPid:72,
        childCreationFiletime:"134391688979084669",descriptorSha256:digest("test descriptor"),
        bindingSha256:digest("test launch binding")},
    helper:{exe:"C:/Tools/node.exe",entry:"O:/BKL046-Drizzle-pipe-smoke-mock/endpoint.cjs",
        handoff:"O:/BKL046-Drizzle-pipe-smoke-mock/handoff.json"}
};
spec.pipeBinding={reservation:spec.context.reservation,pid:spec.context.childPid,
    creationFiletime:spec.context.childCreationFiletime,descriptorSha256:spec.context.descriptorSha256,
    bindingSha256:spec.context.bindingSha256};

function trial(name) {
    const folder=path.join(root,name);
    fs.mkdirSync(folder);
    const endpoint=createDrizzleOutputTransport({root:folder,binding:spec.pipeBinding,
                                                   readAuthority:()=>gen});
    const views=[];
    let starts=0, calls=0, close=0, requests=0;
    class ExternalProcess {
        constructor(){this.tail=[];this.pid=29;this.exitCode=name==="bad-exit"?5:0;}
        start(exe,args){starts++;assert.equal(exe,spec.helper.exe);assert.equal(args[1],spec.helper.handoff);}
        waitForStarted(){return name!=="startup-timeout";}
        waitForDataAvailable(){return this.tail.length>0;}
        waitForDataWritten(){return true;}
        waitForFinished(){this.pid=0;return name!=="exit-timeout";}
        get stdout(){return new ByteArray(this.tail.shift()??[]);}
        get stderr(){return new ByteArray([]);}
        set standardInput(value){
            const request=JSON.parse(value);
            assert.equal(request.seq,requests++);
            let ack;
            if(request.seq===0) {
                assert.deepEqual(request,{seq:0,action:"bootstrap",
                    proof:{file:spec.helper.handoff,sha256:spec.handoffSha256},
                    directory:"O:/BKL046-Drizzle-pipe-smoke-mock"});
                ack={seq:0,ok:true,authorityGeneration:name==="foreign-generation"?"a".repeat(64):gen,
                    handoffSha256:name==="wrong-handoff-hash"?"a".repeat(64):spec.handoffSha256};
            } else {
                const expected=["bootstrap","open","put","read"];
                assert.equal(request.action,expected[request.seq]);
                assert(request.action==="open" || request.args.leaf==="layout.f32le");
                ack=endpoint(Buffer.from(value.slice(0,-1),"ascii"));
            }
            this.tail=[Buffer.from(JSON.stringify(ack)+"\n","ascii")];
        }
        closeStandardInput(){close++;}
    }
    class ImageWindow {
        constructor(width,height,ch,bits,real,color,id){
            this.isNull=false;
            const raw=Buffer.alloc(12);
            this.mainView={fullId:id,beginProcess(){},endProcess(){},image:{
                width,height,numberOfChannels:ch,bitsPerSample:bits,isReal:real,
                setSamples(values){for(let j=0;j<3;j++)
                    raw.writeFloatLE(name==="invalid-layout"&&j===1?0:values[j],j*4);},
                pixelData:()=>raw}};
            views.push(this);
        }
        forceClose(){views.splice(views.indexOf(this),1);}
        static get windows(){return views;}
        static windowById(id){return views.find(item=>item.mainView.fullId===id);}
    }
    class DrizzleIntegration { executeGlobal(){calls++;throw Error("not a smoke action");}}
    const realm=vm.createContext({ExternalProcess,ImageWindow,DrizzleIntegration,ByteArray,Uint8Array,
        Float32Array,CoreApplication:{versionBuild:1719},UndoFlag_NoSwapFile:4294967295,Rect:class{}});
    for(const leaf of ["capture.js","pjsr_runtime.js","client.js"])
        vm.runInContext(moduleBytes.get(leaf).toString("utf8"),realm);
    vm.runInContext(code.toString("utf8"),realm);
    const owned=new Map();
    const host={
        verifyPrerequisites:()=>name!=="no-authority",verifyProcess:()=>true,
        verifyHelper:()=>name!=="foreign-helper",hash,
        bindView:(context,id,view)=>{owned.set(id,view);return "owned-sentinel";},
        sameView:(context,id,token,view)=>owned.get(id)===view
    };
    const run=()=>realm.runDrizzlePipeLayoutSmoke(spec,host);
    let result;
    if(name==="success"){
        const receipt=run();
        assert.equal(receipt.layout.bytes,12);
        assert.equal(receipt.helperPid,29);
        assert.deepEqual(fs.readdirSync(folder),["layout.f32le"]);
        assert.equal(receipt.releaseAuthorized,false);
        assert.equal(receipt.drizzleIntegrationCalls,0);
        result="LAYOUT_ONLY";
    } else {
        assert.throws(run);
        assert.equal(views.length,name==="invalid-layout"?1:0);
        const written=["bad-exit","exit-timeout"].includes(name);
        assert.equal(fs.existsSync(path.join(folder,"layout.f32le")),written);
        result="STOPPED";
    }
    assert.equal(calls,0);
    if(["foreign-generation","wrong-handoff-hash"].includes(name)) assert.equal(requests,1);
    assert.equal(starts,name==="no-authority"?0:1);
    assert.equal(close,name==="no-authority"?0:1);
    return {result,starts,drizzleIntegrationCalls:calls};
}
const scenarios={};
for(const name of ["success","no-authority","startup-timeout","foreign-helper","invalid-layout","bad-exit","exit-timeout","foreign-generation","wrong-handoff-hash"])
    scenarios[name]=trial(name);
console.log(JSON.stringify({schema:"BKL046_PIPE_LAYOUT_SMOKE_BOOTSTRAP_MOCK_V1",entrySha256:digest(code),clientSha256:digest(moduleBytes.get("client.js")),scenarios,
    simulatedPjsr:true,realLocalStorage:true,scientificClosures:0,nativeExecutions:0,
    admissionRequested:false,executableReviewed:false}));
