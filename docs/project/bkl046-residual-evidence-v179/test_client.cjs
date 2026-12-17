"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const upstream="O:/BKL046-Drizzle-trasporto-esclusivo-v1/transport.cjs";
const src=fs.readFileSync(path.join(__dirname,"client.js"));
const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");
assert.equal(digest(fs.readFileSync(upstream)),"b0d82af27740ef90cb59b3b7b6302750be7d361c0177a59b87659e4648c8d2cc");
const {createDrizzleOutputTransport}=require(upstream);
class ByteArray {
    constructor(data){this.raw=Buffer.from(data);}
    get length(){return this.raw.length;}
    at(index){return this.raw[index];}
    toBase64(){return this.raw.toString("base64");}
    static fromBase64(value){return new ByteArray(Buffer.from(value,"base64"));}
    static stringToUTF8(value){return new ByteArray(Buffer.from(value,"utf8"));}
}
const realm=vm.createContext({ByteArray});
vm.runInContext(src.toString("utf8"),realm);
const open=realm.openCenteredDrizzlePipe;
const generation=digest("fixture authority generation");
const binding={reservation:"17d2152d-42ec-4628-a4e9-2a0c4b563cda",pid:180,
    creationFiletime:"134391688979084681",descriptorSha256:digest("review input"),bindingSha256:digest("kit")};
const leaf="centered-a-float64.integration.f32le";
const witness=Buffer.from("0000803f000000800000003e","hex");

function trial(base,name) {
    const root=path.join(base,name);
    fs.mkdirSync(root);
    const handle=createDrizzleOutputTransport({root,binding,readAuthority:()=>generation});
    let pieces=[],errors=[],closes=0,frames=0;
    const proc = {
        set standardInput(frame) {
            frames++;
            assert(frame.endsWith("\n"));
            const response=handle(Buffer.from(frame.slice(0,-1),"ascii"));
            if(name==="wrong-seq") response.seq++;
            if(name==="foreign-generation") response.authorityGeneration="0".repeat(64);
            if(name==="changed-read" && frames===4) response.sha256="0".repeat(64);
            if(name==="changed-write" && frames===2) response.size++;
            if(name==="stderr") errors.push(new ByteArray(Buffer.from("error")));
            if(name==="timeout") return;
            const text=Buffer.from(JSON.stringify(response)+"\n","ascii");
            if(name==="trailing") pieces=[Buffer.concat([text,Buffer.from("x")])];
            else if(name==="non-ascii") pieces=[Buffer.concat([Buffer.from([128]),text])];
            else pieces=[text.subarray(0,7),text.subarray(7,19),text.subarray(19)].filter(a=>a.length);
        },
        get stdout(){return new ByteArray(pieces.shift()??[]);},
        get stderr(){return errors.shift()??new ByteArray([]);},
        waitForDataWritten(){return name!=="write-timeout";},
        waitForDataAvailable(){return pieces.length>0;},
        closeStandardInput(){closes++;}
    };
    let client;
    const run=()=>{
        client=open(proc,{...binding},generation,x=>digest(x.raw),1500);
        client.writeOnce("layout.f32le",witness);
        client.writeOnce(leaf,Buffer.alloc(16384,6));
        const val=client.read(leaf);
        assert(val.raw.equals(Buffer.alloc(16384,6)));
        client.close();
        client.close();
        assert.throws(()=>client.read(leaf),/closed/);
    };
    if(name==="success") {
        run();
        assert.equal(closes,1);
        return {result:"WRITE_AND_READ_ACKNOWLEDGED",frames};
    }
    let reason;
    assert.throws(run,err=>{reason=err.message;return true;});
    assert.equal(closes,1);
    if(client) assert.throws(()=>client.read(leaf),/closed/);
    assert.equal(closes,1);
    return {result:"FAILED_CLOSED",frames,reason};
}
const results={};
for(const name of ["success","wrong-seq","foreign-generation","changed-read","changed-write",
    "stderr","timeout","write-timeout","trailing","non-ascii"])
    results[name]=trial(process.argv[2],name);
console.log(JSON.stringify({schema:"BKL046_DRIZZLE_PJSR_STORAGE_CLIENT_OFFLINE_V1",
    clientSha256:digest(src),results,hostEndpointReused:true,externalProcessApiSimulated:true,
    liveReservationVerified:false,nativeExecutions:0,admissionRequested:false,scientificClosures:0}));
