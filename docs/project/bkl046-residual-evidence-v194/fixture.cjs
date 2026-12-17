"use strict";
const fs=require("node:fs");
const path=require("node:path");
const {spawn}=require("node:child_process");
const [role,directory,nonce]=process.argv.slice(2);
const announce=require("./announce.cjs").announceHelper;
const finish=path.join(directory,"helper-exit.txt");
if(role==="parent") {
    const child=spawn(process.execPath,[__filename,"helper",directory,nonce],
        {stdio:["pipe","pipe","inherit"],windowsHide:true});
    process.stdin.resume();
    process.stdin.on("end",()=>child.stdin.end());
    child.on("close",code=>fs.writeFileSync(path.join(directory,"helper-exited.txt"),String(code),{flag:"wx"}));
} else if(role==="helper") {
    announce(directory,nonce);
    process.stdin.resume();
    const timer=setInterval(()=>{
        if(fs.existsSync(finish)) {
            process.exitCode=Number(fs.readFileSync(finish,"ascii"));
            clearInterval(timer);
            process.stdin.pause();
            process.stdin.destroy();
        }
    },20);
    process.stdin.on("end",()=>clearInterval(timer));
} else throw Error("unknown role");
