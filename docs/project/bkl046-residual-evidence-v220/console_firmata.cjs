"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const protocol="BKL046_DRIZZLE_SIGNED_CONSOLE_V1";
const encode=value=>Buffer.from(JSON.stringify(value));
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
function sign(body,key){
    assert.equal(key.asymmetricKeyType,"ed25519");
    return {body,signature:crypto.sign(null,encode(body),key).toString("base64")};
}
function verified(packet,key){
    assert.equal(key.asymmetricKeyType,"ed25519");
    const raw=encode(packet.body);
    assert(raw.length<=200000&&crypto.verify(null,raw,key,Buffer.from(packet.signature,"base64")),"console signature invalid");
    return packet.body;
}
function fresh(ticket,now){
    assert(Number.isSafeInteger(ticket.started)&&Number.isSafeInteger(ticket.expires)&&
        ticket.started<=now&&now<ticket.expires&&ticket.expires-now<=20000,"console ticket expired");
    assert(typeof ticket.hwnd==="string"&&/^[1-9][0-9]{0,19}$/.test(ticket.hwnd));
}
function createPeer(scope,ownerPublic,peerPrivate,readOriginal,now=Date.now){
    let seen=false;
    return async function respond(packet){
        assert(!seen,"console peer already consumed");
        const issued=verified(packet,ownerPublic);
        assert(issued.protocol===protocol&&issued.sessionNonce===scope.sessionNonce&&
            issued.subjectSha256===scope.subjectSha256&&/^[a-f0-9]{64}$/.test(issued.challenge),"console peer scope differs");
        fresh(issued.ticket,now());
        seen=true;
        const result=await readOriginal(issued.ticket);
        fresh(issued.ticket,now());
        assert(Buffer.isBuffer(result.console)&&hash(result.console)===result.consoleSha256,"console payload differs");
        return sign({protocol,...scope,requestSha256:hash(encode(issued)),receiptSha256:result.receiptSha256,
            consoleSha256:result.consoleSha256,frameSha256:result.frameSha256,observedUTC:result.observedUTC,
            text:result.console.toString("utf8")},peerPrivate);
    };
}
function createRequest(scope,ownerPrivate,peerPublic,exchange,now=Date.now){
    let used=false;
    return async function get(ticket){
        assert(!used,"console request already consumed");
        used=true;
        fresh(ticket,now());
        const body={protocol,...scope,challenge:crypto.randomBytes(32).toString("hex"),ticket};
        const response=verified(await exchange(sign(body,ownerPrivate)),peerPublic);
        fresh(ticket,now());
        assert(response.protocol===protocol&&response.sessionNonce===scope.sessionNonce&&
            response.subjectSha256===scope.subjectSha256&&response.requestSha256===hash(encode(body)),"console reply is not for this request");
        assert(typeof response.text==="string"&&Buffer.byteLength(response.text)>0&&Buffer.byteLength(response.text)<=65536&&
            hash(Buffer.from(response.text))===response.consoleSha256,"console bytes differ");
        const observedMs=Date.parse(response.observedUTC);
        assert(Number.isSafeInteger(observedMs)&&observedMs>=ticket.started&&observedMs<=now()&&now()-observedMs<=20000,
            "signed console observation stale");
        return {identity:ticket.identity,reservation:ticket.context.reservation,descriptorSha256:ticket.context.descriptorSha256,
            generation:ticket.context.generation,idle:true,images:0,dialogs:0,unsaved:0,observedMs,
            receiptSha256:response.receiptSha256,frameSha256:response.frameSha256,text:response.text};
    };
}
module.exports={createPeer,createRequest};
