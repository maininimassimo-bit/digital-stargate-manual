"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const readline=require("node:readline");
const crypto=require("node:crypto");
const {spawn}=require("node:child_process");
const mode=process.argv[2]??"original";
const roots=JSON.parse(fs.readFileSync(path.join(__dirname,"protocollo.json")));
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
function pinned(file,pin) {
    assert.equal(hash(fs.readFileSync(file)),pin);
    return require(file);
}
const output=value=>process.stdout.write(JSON.stringify(value)+"\n");
function route(next) {
    const child=spawn(process.execPath,[__filename,next],{
        windowsHide:true,stdio:["pipe","pipe","inherit"]
    });
    process.stdin.pipe(child.stdin);
    child.stdout.pipe(process.stdout,{end:false});
    child.on("close",code=>{
        process.exitCode=code??1;
        process.stdin.destroy();
    });
}

async function endpoint() {
    output({status:"NESTED_HELPER_READY",peerPid:process.ppid,helperPid:process.pid});
    const reader=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
    const env=JSON.parse((await reader[Symbol.asyncIterator]().next()).value);
    let channel;
    try {
        const a=env.config.binding;
        assert(a.peerPid===process.ppid && a.helperPid===process.pid,"helper outside peer ancestry");
        const {connect}=pinned(roots.channelPath,roots.channelPin);
        const {createDrizzleOutputTransport}=pinned(roots.transportPath,roots.transportPin);
        channel=connect(env.config);
        const b=env.binding;
        const storage=createDrizzleOutputTransport({root:env.output,binding:b,
            readAuthority:()=>{return channel.verifyCurrent();}});
        const frame=(seq,action,args)=>storage(Buffer.from(JSON.stringify({seq,action,args}),"ascii"));
        const put=(seq,leaf,raw)=>frame(seq,"put",{leaf,sha256:hash(raw),base64:raw.toString("base64")});
        const layout=Buffer.from("0000803f000000800000003e","hex");
        const plane=Buffer.alloc(16384,33);
        const leaf="centered-a-float64.integration.f32le";
        assert(frame(1,"open",b).ok);
        assert(put(2,"layout.f32le",layout).ok);
        assert(put(3,leaf,plane).ok);
        assert(Buffer.from(frame(4,"read",{leaf}).base64,"base64").equals(plane));
        output({status:"PLANE_VERIFIED",sha256:hash(plane)});
    } catch (error) {
        output({status:"NESTED_AUTHORITY_REFUSED",reason:String(error)});
        process.exitCode=37;
    } finally {
        if(channel) channel.close();
        reader.close();
        process.stdin.destroy();
    }
}
if (mode==="original") route("peer");
else if (mode==="peer") route("helper");
else if (mode==="helper") endpoint().catch(error=>{process.stderr.write(String(error));process.exitCode=1;});
else throw Error("undefined test role");
