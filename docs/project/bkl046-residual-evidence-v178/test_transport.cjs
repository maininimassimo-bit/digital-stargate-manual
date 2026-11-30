"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const {spawnSync}=require("node:child_process");
const {createDrizzleOutputTransport,serve}=require("./transport.cjs");
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const layout=Buffer.from("0000803f000000800000003e","hex");
const pixels=Buffer.alloc(16384,3);
const leaf="identity-a-float32.integration.f32le";

if (process.argv[2]==="child") {
    const [proof,root,scenario]=process.argv.slice(3);
    const binding=JSON.parse(fs.readFileSync(proof));
    assert.equal(process.ppid,binding.pid);
    let ticks=0;
    const authority=()=>scenario==="lost-authority"&&++ticks>=4?null:sha("isolated active witness");
    const handle=createDrizzleOutputTransport({root,binding,readAuthority:authority});
    serve(process.stdin,process.stdout,handle).catch(error=>{
        process.stderr.write(String(error)+"\n");
        process.exitCode=3;
    });
} else {
    const out=process.argv[2];
    const results={};
    for (const scenario of ["success","foreign-reservation","stale-sequence","wrong-length","invalid-leaf",
            "missing-layout","existing-target","lost-authority","truncated"]) {
        const root=path.join(out,scenario);
        fs.mkdirSync(root);
        const proof=path.join(root,"binding-test.json");
        const binding={reservation:"17d2152d-42ec-4628-a4e9-2a0c4b563cda",pid:process.pid,
            creationFiletime:"134391688979084669",descriptorSha256:sha("mock descriptor"),
            bindingSha256:sha("mock input binding")};
        fs.writeFileSync(proof,JSON.stringify(binding),{flag:"wx"});
        const open={seq:1,action:"open",args:{...binding}};
        const put=(seq,name,data)=>({seq,action:"put",args:{leaf:name,sha256:sha(data),
                                                     base64:data.toString("base64")}});
        const frames=[open,put(2,"layout.f32le",layout),put(3,leaf,pixels),
                      {seq:4,action:"read",args:{leaf}}];
        if(scenario==="foreign-reservation") open.args.reservation="foreign";
        if(scenario==="stale-sequence") frames[2].seq=2;
        if(scenario==="wrong-length") frames[2]=put(3,leaf,pixels.subarray(1));
        if(scenario==="invalid-leaf") frames[2]=put(3,"../outside.f32le",pixels);
        if(scenario==="missing-layout") frames.splice(1,3,put(2,leaf,pixels));
        if(scenario==="existing-target") fs.writeFileSync(path.join(root,leaf),"preserved",{flag:"wx"});
        const input=frames.map(x=>JSON.stringify(x)).join("\n")+(scenario==="truncated"?"":"\n");
        const result=spawnSync(process.execPath,[__filename,"child",proof,root,scenario],{
            input,encoding:"ascii",windowsHide:true,timeout:12000});
        assert(!result.error,result.error?.message);
        const responses=result.stdout.trim()?result.stdout.trim().split("\n").map(JSON.parse):[];
        if (scenario==="success") {
            assert.equal(result.status,0,result.stderr);
            assert.equal(responses.length,4);
            assert(Buffer.from(responses[3].base64,"base64").equals(pixels));
            assert(fs.readFileSync(path.join(root,leaf)).equals(pixels));
        } else {
            assert.equal(result.status,3,result.stderr);
            if (scenario==="existing-target") assert.equal(fs.readFileSync(path.join(root,leaf),"utf8"),"preserved");
            else if(scenario==="truncated") assert(fs.readFileSync(path.join(root,leaf)).equals(pixels));
            else assert(!fs.existsSync(path.join(root,leaf)),scenario);
        }
        results[scenario]={exitCode:result.status,acknowledgedFrames:responses.length,
                           existingOutputPreserved:scenario==="existing-target"};
    }
    console.log(JSON.stringify({schema:"BKL046_DRIZZLE_STORAGE_PIPE_ISOLATED_V1",
        transportSha256:sha(fs.readFileSync(path.join(__dirname,"transport.cjs"))),
        realWindowsPipes:true,genuineFileWriteReadback:true,
        authoritySource:"isolated fixture",results,nativeExecutions:0,
        admissionRequested:false,scientificClosures:0}));
}
