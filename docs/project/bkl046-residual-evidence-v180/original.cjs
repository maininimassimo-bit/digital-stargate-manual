"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const readline=require("node:readline");
const crypto=require("node:crypto");
const roots=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
function pinned(file,pin) {
    assert.equal(sha(fs.readFileSync(file)),pin);
    return require(file);
}
const {connect}=pinned(roots.channelPath,roots.channelPin);
const {createDrizzleOutputTransport}=pinned(roots.transportPath,roots.transportPin);
const reader=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
const lines=reader[Symbol.asyncIterator]();
const output=value=>process.stdout.write(JSON.stringify(value)+"\n");

async function main() {
    const env=JSON.parse((await lines.next()).value);
    assert.equal(env.config.binding.pid,process.pid);
    let channel;
    const layout=Buffer.from("0000803f000000800000003e","hex");
    const leaf="centered-a-float64.integration.f32le";
    const plane=Buffer.alloc(16384,17);
    try {
        channel=connect(env.config);
        const b=env.binding;
        const storage=createDrizzleOutputTransport({root:env.output,binding:b,
            readAuthority:()=>channel.verifyCurrent()});
        const packet=(seq,action,args)=>storage(Buffer.from(JSON.stringify({seq,action,args}),"ascii"));
        const put=(seq,leaf,raw)=>packet(seq,"put",{leaf,sha256:sha(raw),base64:raw.toString("base64")});
        assert(packet(1,"open",b).ok);
        assert(put(2,"layout.f32le",layout).ok);
        output({status:"LAYOUT_STAGED"});
        assert.deepEqual(JSON.parse((await lines.next()).value),{command:"CONTINUE"});
        assert(put(3,leaf,plane).ok);
        assert(Buffer.from(packet(4,"read",{leaf}).base64,"base64").equals(plane));
        output({status:"PLANE_VERIFIED",sha256:sha(plane)});
    } catch(e) {
        output({status:"AUTHORITY_REFUSED",reason:String(e)});
        process.exitCode=37;
    } finally {
        if(channel) channel.close();
        reader.close();
        process.stdin.destroy();
    }
}
main().catch(error=>{process.stderr.write(String(error)+"\n");process.exitCode=1;});
