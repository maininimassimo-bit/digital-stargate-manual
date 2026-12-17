"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), c=require("node:crypto");
const path=require("node:path");
const pause=require("node:timers/promises").setTimeout;
const {enrolled,confirmProvider,replyProvider}=require("./provider_enrollment.cjs");
const hash=raw=>c.createHash("sha256").update(raw).digest("hex");

function scopeFile(root,name){
    assert(path.isAbsolute(root)&&fs.realpathSync.native(root)===path.normalize(root),"readiness directory differs");
    return path.join(root,"layout-ready-"+name+".json");
}
function put(root,name,packet){
    const file=scopeFile(root,name),raw=Buffer.from(JSON.stringify(packet));
    assert(raw.length>0&&raw.length<=16384,"readiness packet extent");
    const fd=fs.openSync(file,"wx");
    try{fs.writeFileSync(fd,raw);fs.fsyncSync(fd);}finally{fs.closeSync(fd);}
    fs.writeFileSync(file+".ready",hash(raw),{flag:"wx"});
}
async function get(root,name,deadline){
    const file=scopeFile(root,name);
    while(Date.now()<deadline){
        const marker=file+".ready";
        if(fs.existsSync(marker)&&fs.statSync(marker).size===64){
            const raw=fs.readFileSync(file);
            assert(raw.length>0&&raw.length<=16384&&hash(raw)===fs.readFileSync(marker,"ascii"),
                "readiness packet changed");
            return JSON.parse(raw);
        }
        await pause(25);
    }
    throw Error("interactive provider did not respond");
}
function fromProtectedPolicy(policy,approved,readStable){
    assert.equal(policy.providerEnrollmentSha256,approved.providerEnrollmentSha256);
    const trust=readStable(path.join(policy.reviewDirectory,"trust.json"));
    assert.equal(hash(trust),policy.trustSha256,"provider trust root differs");
    const der=Buffer.from(JSON.parse(trust).DEPLOY,"base64");
    const deploymentPublicKey=c.createPublicKey({key:der,type:"spki",format:"der"});
    const enrollment=enrolled(readStable(policy.providerEnrollmentFile),
        {...approved,deploymentPublicKey},{subjectSha256:policy.subjectSha256,providerSha256:policy.providerSha256,
            descriptorSha256:approved.descriptorSha256,directory:policy.console.directory,runDirectory:policy.console.runDirectory});
    for(const name of ["subjectSha256","sessionNonce","ownerPublic","peerPublic"])
        assert.equal(policy.console[name],enrollment[name],"protected console policy differs from enrollment");
    return enrollment;
}
async function checkReady(enrollment,ownerPrivate){
    return confirmProvider(enrollment,ownerPrivate,async (packet,expires)=>{
        put(enrollment.directory,"request",packet);
        return get(enrollment.directory,"response",expires);
    });
}
async function serveReady(enrollment,peerPrivate,probe,deadline){
    const request=await get(enrollment.directory,"request",deadline);
    const response=await replyProvider(enrollment,peerPrivate,request,probe);
    put(enrollment.directory,"response",response);
}
module.exports={fromProtectedPolicy,checkReady,serveReady};
