"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash}=require("node:crypto");
const [,directory,nonce]=process.argv.slice(2);
const spec=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
const sha=raw=>createHash("sha256").update(raw).digest("hex");
const pinned=key=>{
    const row=spec.pins[key];
    const file=path.resolve(__dirname,row.path);
    assert.equal(sha(fs.readFileSync(file)),row.sha256);
    return require(file);
};
pinned("announce").announceHelper(directory,nonce);
const requestPath=path.join(directory,"consume.json");
process.stdin.resume();
const timer=setInterval(()=>{
    if(!fs.existsSync(requestPath)) return;
    clearInterval(timer);
    let authority;
    try {
        const request=JSON.parse(fs.readFileSync(requestPath));
        assert.equal(request.nonce,nonce);
        const proof={file:path.join(directory,"handoff.json"),sha256:request.sha256};
        const {loadHandoff,claimHandoff}=pinned("handoff");
        const body=loadHandoff(proof,directory,process);
        const {authorityBinding,...channel}=body.context;
        const {connect}=pinned("channel");
        authority=connect({...channel,binding:authorityBinding});
        const generation=authority.verifyCurrent;
        claimHandoff(directory,proof,body,generation,request.generation);
        const {createDrizzleOutputTransport}=pinned("transport");
        const transport=createDrizzleOutputTransport({root:body.output,binding:body.binding,readAuthority:generation});
        const invoke=(seq,action,args)=>transport(Buffer.from(JSON.stringify({seq,action,args})));
        const layout=Buffer.from("0000803f000000800000003e","hex");
        assert(invoke(1,"open",body.binding).ok);
        fs.writeFileSync(path.join(directory,"before-put"),"ready",{flag:"wx"});
        const permit=path.join(directory,"continue-put");
        const waitCell=new Int32Array(new SharedArrayBuffer(4));
        const deadline=Date.now()+6000;
        while(!fs.existsSync(permit)){
            assert(Date.now()<deadline,"fixture synchronization timed out");
            Atomics.wait(waitCell,0,0,20);
        }
        assert(invoke(2,"put",{leaf:"layout.f32le",sha256:sha(layout),base64:layout.toString("base64")}).ok);
        assert.equal(invoke(3,"read",{leaf:"layout.f32le"}).base64,layout.toString("base64"));
        fs.writeFileSync(path.join(directory,"helper-terminal.json"),JSON.stringify({layoutSha256:sha(layout)}),{flag:"wx"});
    } catch(error) {
        fs.writeFileSync(path.join(directory,"helper-refused.json"),JSON.stringify({reason:error.message}),{flag:"wx"});
        process.exitCode=37;
    } finally {
        if(authority) authority.close();
        process.stdin.destroy();
    }
},25);
process.stdin.on("end",()=>clearInterval(timer));
