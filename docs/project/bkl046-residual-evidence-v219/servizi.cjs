"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {execFile,spawn}=require("node:child_process");
const {promisify}=require("node:util");
const {createHash}=require("node:crypto");
const run=promisify(execFile);
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
const load="import sys,pathlib,hashlib; p=pathlib.Path(sys.argv.pop(1)); expected=sys.argv.pop(1); b=p.read_bytes(); "+
    "assert hashlib.sha256(b).hexdigest()==expected; exec(compile(b,str(p),'exec'),{'__name__':'__main__','__file__':str(p)})";

function createServices(root,policy,subject,{directory,confirmProvider}){
    const bootstrap=path.join(root,"runtime","bootstrap.py");
    const pin=subject.memberSha256["runtime/bootstrap.py"];
    function arguments_(mode,request){
        assert.equal(sha(fs.readFileSync(bootstrap)),pin,"bootstrap code changed");
        assert.equal(sha(fs.readFileSync(policy.python)),policy.pythonSha256,"bootstrap Python changed");
        return ["-I","-B","-S","-u","-c",load,bootstrap,pin,mode,root,policy.subjectSha256,JSON.stringify(request)];
    }
    async function invoke(mode,request){
        const {stdout}=await run(policy.python,arguments_(mode,request),{windowsHide:true,timeout:10000,maxBuffer:65536});
        return JSON.parse(stdout);
    }
    return {
        confirmProvider,
        startParent(){
            const child=spawn(policy.python,arguments_("parent",{directory,policy}),
                {windowsHide:true,stdio:["pipe","pipe","pipe","pipe"]});
            child.stdout.resume();
            child.stderr.resume();
            return child;
        },
        collectBinding(ack,guardian){return invoke("binding",{directory,policy,ack,guardianPid:guardian.pid});},
        checkExitEvidence(binding){return invoke("exit",{directory,binding});},
        inspect(){return invoke("inspect",{});},
    };
}
module.exports={createServices};
