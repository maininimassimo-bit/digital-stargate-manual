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
    const {serveLayoutSmoke}=pinned(path.join(__dirname,"endpoint.cjs"),roots.endpointPin);
    try {
        await serveLayoutSmoke(process.stdin,process.stdout,process);
    } catch(error) {
        output({status:"NESTED_AUTHORITY_REFUSED",reason:String(error)});
        process.exitCode=37;
    } finally {
        process.stdin.destroy();
    }
}
if (mode==="original") route("peer");
else if (mode==="peer") route("helper");
else if (mode==="helper") endpoint().catch(error=>{process.stderr.write(String(error));process.exitCode=1;});
else throw Error("undefined test role");
