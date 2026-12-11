"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const capture=fs.readFileSync("O:/BKL046-Drizzle-centering-capture-v1/capture.js");
const source=fs.readFileSync(path.join(__dirname,"pjsr_runtime.js"));
const hash=x=>crypto.createHash("sha256").update(x).digest("hex");
assert.equal(hash(capture),"cde2ac2241951556dbca32dc893895dbf072332aac0565bc5297481fd7da06c6");
const context={reservation:"mock-layout",childPid:227,childCreationFiletime:"134391688979084669",
    descriptorSha256:hash("fixture-context only")};

function test(kind) {
    const windows=[];
    const written=new Map();
    let closed=0, layout=false;
    let guardCalls=0;
    class Window {
        constructor(width,height,channels,bits,real,color,id) {
            this.isNull=false;
            let words=width===3?Buffer.alloc(12):Buffer.alloc(16384);
            this.mainView={fullId:id,beginProcess(flag){assert.equal(flag,4294967295);},endProcess(){},
                image:{width,height,numberOfChannels:channels,bitsPerSample:bits,isReal:real,
                    setSamples(values) {
                        if(kind==="zero-sign-lost") words=Buffer.alloc(12);
                        for(let i=0;i<3;i++)
                            words.writeFloatLE(kind==="zero-sign-lost" && Object.is(values[i],-0)?0:values[i],i*4);
                    },pixelData:()=>words}};
            windows.push(this);
        }
        forceClose(){windows.splice(windows.indexOf(this),1);closed++;}
        static windowById(id){return windows.find(w=>w.mainView.fullId===id)??{isNull:true};}
        static get windows(){return windows;}
    }
    if(kind==="foreign-view")
        new Window(64,64,1,32,true,false,"foreign");
    const realm=vm.createContext({Uint8Array,Float32Array,ImageWindow:Window,Rect:class{},
        CoreApplication:{versionBuild:kind==="wrong-build"?1706:1719},
        UndoFlag_NoSwapFile:4294967295,DrizzleIntegration:class{}, console:{abortRequested:false}});
    vm.runInContext(capture.toString("utf8"),realm);
    vm.runInContext(source.toString("utf8"),realm);
    const io={hash,exists:k=>written.has(k),read:k=>written.get(k),
        writeOnce:(k,value)=>{assert(!written.has(k));written.set(k,Buffer.from(value));}};
    const tokens=new Map();
    const host={
        verifyProcess:()=>{guardCalls++;return kind!=="foreign-process";},
        bindView:(ctx,id,handle)=>{tokens.set(id,handle);return id+"-token";},
        sameView:(ctx,id,token,handle)=>tokens.get(id)===handle &&
            !(kind==="view-swap" && id==="sample"),
        persistLayout:(ctx,id,data,h)=>{
            assert.equal(hash(data),h);
            layout=true;
            return kind!=="witness-write-denied";
        },
        persistLayoutLink:()=>kind!=="link-write-denied",
        stopRequested:()=>false
    };
    if (kind==="missing-host-api") delete host.persistLayoutLink;
    const run=()=>{
        const runtime=realm.prepareCenteredPjsrRuntime(context,io,host);
        assert.equal(windows.length,0);
        assert.equal(runtime.build,1719);
        new Window(64,64,1,32,true,false,"sample");
        const snapshot=runtime.capture("sample","identity-a-float32.integration.f32le");
        assert.equal(snapshot.bytes,16384);
        runtime.closeOwned("sample");
        assert.equal(windows.length,0);
    };
    if (kind==="success") {
        run();
        assert.equal(closed,2);
        assert(layout && guardCalls>=4);
        return "WITNESS_AND_OUTPUT_CAPTURED";
    }
    let reason;
    assert.throws(run,e=>{reason=e.message;return true;});
    if(["view-swap","link-write-denied"].includes(kind))
        assert.equal(closed,1);
    else
        assert.equal(closed,0);
    return reason;
}
const checks={};
for(const kind of ["success","wrong-build","foreign-process","foreign-view","zero-sign-lost",
    "witness-write-denied","view-swap","link-write-denied","missing-host-api"])
    checks[kind]=test(kind);
console.log(JSON.stringify({schema:"BKL046_CENTERED_DRIZZLE_PJSR_API_MOCK_V1",shimSha256:hash(source),
    captureSha256:hash(capture),checks,nativeExecutions:0,scientificClosures:0,
    hostTransportQualified:false,admissionRequested:false}));
