const {spawn}=require("node:child_process");
const readline=require("node:readline");
const transportPath=process.argv[5];
const fixturePath=path.join(__dirname,"estremi.py");
const prefix=String.raw`\\.\pipe\DSG-MARS-PJSR-1719-Broker-fixture-`;

function child(role,name){
    const proc=spawn(python,["-I","-S","-B",fixturePath,transportPath,__dirname,role,name,sid],
        {windowsHide:true,stdio:["pipe","pipe","pipe"]});
    let errors="";
    proc.stdin.on("error",()=>{});
    proc.stderr.on("data",chunk=>errors+=chunk);
    const done=new Promise((resolve,reject)=>{
        proc.once("error",reject);
        proc.once("close",code=>code===0?resolve():reject(Error("Fixture process exit "+code+" "+errors)));
    });
    done.catch(()=>{});
    const lines=readline.createInterface({input:proc.stdout})[Symbol.asyncIterator]();
    return {pid:proc.pid,receive:async()=>{
        const line=await lines.next();
        if(line.done){await done;throw Error("Fixture stream closed");}
        return JSON.parse(line.value);
    },send:value=>proc.stdin.write(JSON.stringify(value)+"\n"),stop:async()=>{
        proc.stdin.end();
        const timer=setTimeout(()=>proc.kill(),1500);
        try{await done;}finally{clearTimeout(timer);}
    }};
}

async function serve(mode){
    const {f,authority,issuer,signCount}=setup();
    const name=prefix+nonces(),nextName=prefix+nonces();
    const server=child("server",name);
    const client=child("client",name);
    const request=(permit,enrollmentNonce=f.sessionNonce)=>raw({schema:"BKL046_ZTF_SERVICE_PERMIT_REQUEST_V1",
        enrollmentNonce,permit}).toString("base64");
    try{
        assert.deepEqual(await server.receive(),{status:"READY",phase:0});
        server.send({pid:client.pid,reservation:f.row.reservation,nonce:f.sessionNonce,nextName,
            acceptOriginal:mode!=="foreignPeer",earlyClient:mode==="earlyConnect"});
        client.send({pid:server.pid,bytes:request(mode==="wrongPhase"?f.close:f.start,
            mode==="foreignEnrollment"?"0".repeat(32):f.sessionNonce)});
        const initial=await server.receive();
        if(["foreignPeer","wrongPhase","foreignEnrollment"].includes(mode)){
            const wanted={foreignPeer:"PJSR_BROKER_PIPE_CLIENT_REJECTED",wrongPhase:"ZTF_SVC_REQUEST_PHASE",
                          foreignEnrollment:"ZTF_SVC_REQUEST_SCOPE"};
            assert.equal(initial.reason,wanted[mode]);
            assert.equal(signCount(),0);
            assert.equal((await client.receive()).status,"RETAINED");
            return {permits:0,phases:0};
        }
        assert.equal(initial.status,"SIGN",JSON.stringify({mode,initial}));
        assert.deepEqual(initial.request,f.start);
        server.send({bytes:issuer(initial.request).toString("base64"),stillAdmitted:mode!=="lostAdmission"});
        if(mode==="lostAdmission"){
            assert.equal((await server.receive()).reason,"ZTF_SVC_PEER_LOST_DURING_SIGN");
            assert.equal((await client.receive()).status,"RETAINED");
            assert.equal(signCount(),1);
            return {permits:0,phases:0};
        }
        const startReply=await client.receive();
        assert.equal(startReply.status,"REPLY");
        if(mode==="lostAck"){
            client.send({verified:false});
            assert.equal((await client.receive()).status,"RETAINED");
            assert.equal((await server.receive()).status,"RETAINED");
            assert.equal(signCount(),1);
            return {permits:0,phases:0};
        }
        const startProof=authority.start(f.start,Buffer.from(startReply.bytes,"base64"));
        assert(authority.consumeStart(startProof,f.start));
        client.send({verified:true});
        assert.equal((await client.receive()).status,"ACKNOWLEDGED");
        assert.deepEqual(await server.receive(),{status:"COMPLETE",action:"START_NATIVE"});
        assert.deepEqual(await server.receive(),{status:"READY",phase:1});
        client.send({pid:server.pid,name:nextName,bytes:request(f.close)});
        const closing=await server.receive();
        assert.equal(closing.status,"SIGN");
        assert.deepEqual(closing.request,f.close);
        server.send({bytes:issuer(closing.request).toString("base64")});
        const closeReply=await client.receive();
        assert.equal(closeReply.status,"REPLY");
        const closeProof=authority.close(f.close,Buffer.from(closeReply.bytes,"base64"));
        assert(authority.consumeClose(closeProof,f.close));
        client.send({verified:true});
        assert.equal((await client.receive()).status,"ACKNOWLEDGED");
        assert.deepEqual(await server.receive(),{status:"COMPLETE",action:"CLOSE_NATURAL"});
        assert.equal(signCount(),2);
        client.send({complete:true});
        return {permits:2,phases:2};
    }finally{
        await Promise.all([server.stop(),client.stop()]);
    }
}
async function run(){
    try{
        const results={};
        for(const mode of ["success","earlyConnect","foreignPeer","wrongPhase","foreignEnrollment","lostAdmission","lostAck"])
            results[mode]=await serve(mode);
        console.log(JSON.stringify({results,fixtureWindowsProcesses:true,kernelPeerIdentity:true,dpapiCurrentUser:true,
            serviceAccountTested:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    }finally{
        blob.fill(0);
        fs.rmSync(scratch,{recursive:true});
    }
}
run().catch(error=>{console.error(error.stack);process.exitCode=1;});
