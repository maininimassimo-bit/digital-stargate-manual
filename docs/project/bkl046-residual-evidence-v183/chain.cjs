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
    const launch=JSON.parse((await reader[Symbol.asyncIterator]().next()).value);
    let channel;
    try {
        const {loadHandoff,claimHandoff}=pinned(path.join(__dirname,"handoff.cjs"),roots.handoffModulePin);
        const env=loadHandoff(launch.proof,launch.directory,process);
        const {connect}=pinned(roots.channelPath,roots.channelPin);
        const {createDrizzleOutputTransport}=pinned(roots.transportPath,roots.transportPin);
        channel=connect(env.context);
        const generation=channel.verifyCurrent();
        claimHandoff(launch.directory,launch.proof,env,channel.verifyCurrent,generation);
        const b=env.binding;
        const storage=createDrizzleOutputTransport({root:env.output,binding:b,
            readAuthority:()=>{return channel.verifyCurrent();}});
        const frame=(seq,action,args)=>storage(Buffer.from(JSON.stringify({seq,action,args}),"ascii"));
        const put=(seq,leaf,raw)=>frame(seq,"put",{leaf,sha256:hash(raw),base64:raw.toString("base64")});
        const layout=Buffer.from("0000803f000000800000003e","hex");
        const leaf="layout.f32le";
        assert(frame(1,"open",b).ok);
        assert(put(2,"layout.f32le",layout).ok);
        assert(Buffer.from(frame(3,"read",{leaf}).base64,"base64").equals(layout));
        output({status:"LAYOUT_VERIFIED",sha256:hash(layout)});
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
