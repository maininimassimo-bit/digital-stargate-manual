"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash}=require("node:crypto");
const sha=raw=>createHash("sha256").update(raw).digest("hex");
const LIMIT=4096;
const expected=[["open",null],["put","layout.f32le"],["read","layout.f32le"]];
const spec=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
function pin(file,pin){
    assert.equal(sha(fs.readFileSync(file)),pin,"pinned helper module");
    return require(file);
}
async function* frames(input) {
    let partial=Buffer.alloc(0);
    for await (const chunk of input) {
        let start=0;
        while(start<chunk.length){
            const end=chunk.indexOf(10,start);
            const next=end<0?chunk.length:end;
            const piece=chunk.subarray(start,next);
            assert(partial.length+piece.length<=LIMIT,"bounded smoke frame");
            partial=Buffer.concat([partial,piece]);
            if(end<0) break;
            assert(partial.length && partial.every(x=>x>=32&&x<=126),"smoke frame ASCII");
            yield partial;
            partial=Buffer.alloc(0);
            start=next+1;
        }
    }
    assert.equal(partial.length,0,"incomplete smoke frame");
}
const json=raw=>JSON.parse(raw.toString("ascii"));
function write(sink,value) {
    return new Promise((resolve,reject)=>sink.write(JSON.stringify(value)+"\n",
            err=>err?reject(err):resolve()));
}

async function serveLayoutSmoke(input,output,identity) {
    const lines=frames(input);
    let auth;
    try {
        const first=await lines.next();
        assert(!first.done,"bootstrap must precede storage");
        const request=json(first.value);
        assert(request&&Object.keys(request).sort().join(",")==="action,directory,proof,seq" &&
            request.seq===0 && request.action==="bootstrap","bootstrap must precede storage");
        const local=path.normalize(request.directory);
        assert(path.isAbsolute(local)&&path.dirname(path.dirname(local))===__dirname&&
            ["prova","replay"].includes(path.basename(path.dirname(local)))&&
            /^(valid|no-bootstrap|out-of-scope|premature-eof)-handoff$/.test(path.basename(local)),
            "isolated bootstrap directory");
        const {loadHandoff,claimHandoff}=pin(spec.handoffModulePath,spec.handoffModulePin);
        const ctx=loadHandoff(request.proof,local,identity);
        const {connect}=pin(spec.channelPath,spec.channelPin);
        auth=connect(ctx.context);
        const generation=auth.verifyCurrent();
        claimHandoff(local,request.proof,ctx,auth.verifyCurrent,generation);
        const {createDrizzleOutputTransport}=pin(spec.transportPath,spec.transportPin);
        const requestStorage=createDrizzleOutputTransport({root:ctx.output,binding:ctx.binding,
            readAuthority:auth.verifyCurrent});
        await write(output,{seq:0,ok:true,authorityGeneration:generation,handoffSha256:request.proof.sha256});
        for(let index=0;index<expected.length;index++){
            const frame=await lines.next();
            assert(!frame.done,"incomplete layout-only session");
            const r=json(frame.value);
            const [action,leaf]=expected[index];
            assert(r.seq===index+1 && r.action===action &&
                (leaf===null || r.args?.leaf===leaf),"layout-only operation sequence");
            const ack=requestStorage(frame.value);
            await write(output,ack);
        }
        assert((await lines.next()).done,"unexpected request after layout readback");
    } finally {
        if(auth) auth.close();
        await lines.return();
    }
}
module.exports={serveLayoutSmoke};
