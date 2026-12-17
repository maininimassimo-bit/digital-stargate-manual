"use strict";
const assert=require("node:assert/strict"), crypto=require("node:crypto"), fs=require("node:fs");
const path=require("node:path");
const pause=require("node:timers/promises").setTimeout;
const {createPeer,createRequest}=require("./console_firmata.cjs");
const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function packetPath(root,name){
    assert(path.isAbsolute(root)&&fs.realpathSync.native(root)===path.normalize(root),"console exchange scope differs");
    return path.join(root,"layout-console-"+name+".json");
}
function publish(root,name,value){
    const file=packetPath(root,name), raw=Buffer.from(JSON.stringify(value));
    assert(raw.length>0 && raw.length<=200000,"console packet extent");
    const fd=fs.openSync(file,"wx");
    try{fs.writeFileSync(fd,raw);fs.fsyncSync(fd);}
    finally{fs.closeSync(fd);}
    fs.writeFileSync(file+".ready",digest(raw),{flag:"wx"});
}
async function read(root,name,deadline){
    const file=packetPath(root,name);
    do{
        const marker=file+".ready";
        if(fs.existsSync(marker)&&fs.statSync(marker).size===64){
            const raw=fs.readFileSync(file);
            assert(raw.length>0&&raw.length<=200000&&digest(raw)===fs.readFileSync(marker,"ascii"),
                "console exchange bytes changed");
            return JSON.parse(raw);
        }
        await pause(25);
    }while(Date.now()<deadline);
    throw Error("console peer deadline");
}
const publicDer=key=>key.export({type:"spki",format:"der"}).toString("base64");
function publicKey(encoded){
    const key=crypto.createPublicKey({key:Buffer.from(encoded,"base64"),type:"spki",format:"der"});
    assert.equal(publicDer(key),encoded,"console peer key format");
    return key;
}
async function owner(policy,ticket){
    const ownerPrivate=crypto.createPrivateKey(fs.readFileSync(policy.ownerPrivateFile));
    assert.equal(publicDer(crypto.createPublicKey(ownerPrivate)),policy.ownerPublic,"console owner key differs");
    assert.notEqual(policy.ownerPublic,policy.peerPublic);
    const {sessionNonce,subjectSha256}=policy;
    const request=createRequest({sessionNonce,subjectSha256},ownerPrivate,publicKey(policy.peerPublic),async packet=>{
        publish(policy.directory,"request",packet);
        return read(policy.directory,"response",ticket.expires);
    });
    return request(ticket);
}
async function serve(policy,peerPrivate,readOriginal,deadline){
    assert.equal(publicDer(crypto.createPublicKey(peerPrivate)),policy.peerPublic,"console provider key differs");
    assert.notEqual(policy.ownerPublic,policy.peerPublic);
    const {sessionNonce,subjectSha256}=policy;
    const respond=createPeer({sessionNonce,subjectSha256},publicKey(policy.ownerPublic),peerPrivate,readOriginal);
    const received=await read(policy.directory,"request",deadline);
    publish(policy.directory,"response",await respond(received));
}
if(require.main===module){
    const {policy,ticket}=JSON.parse(fs.readFileSync(0,"utf8"));
    owner(policy,ticket).then(result=>process.stdout.write(JSON.stringify(result)),
        error=>{process.stderr.write(error.message+"\n");process.exitCode=3;});
}
module.exports={serve};
