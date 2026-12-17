"use strict";
const c=require("node:crypto"), assert=require("node:assert/strict");
const {createPeer,createRequest}=require("./console_firmata.cjs");
const hash=value=>c.createHash("sha256").update(value).digest("hex");
const scope={sessionNonce:"a".repeat(64),subjectSha256:"b".repeat(64)};
const now=()=>10000;
const ticket={hwnd:"101",started:9000,expires:11000,identity:{pid:41,hwnd:101},context:{
    reservation:"17d2152d-42ec-4628-a4e9-2a0c4b563cda",descriptorSha256:"c".repeat(64),generation:"d".repeat(64)}};
async function one(name){
    const owner=c.generateKeyPairSync("ed25519"), peer=c.generateKeyPairSync("ed25519");
    const reader=async ()=>{const console=Buffer.from("fixture terminal marker");
        return {console,consoleSha256:hash(console),receiptSha256:"e".repeat(64),frameSha256:"f".repeat(64),
            observedUTC:new Date(name==="stale"?8999:9500).toISOString()};};
    const responder=createPeer(scope,owner.publicKey,peer.privateKey,reader,now);
    const exchange=async request=>{
        const result=await responder(request);
        if(name==="altered") result.body.text+=" altered";
        if(name==="foreign-request") {
            result.body.requestSha256="0".repeat(64);
            result.signature=c.sign(null,Buffer.from(JSON.stringify(result.body)),peer.privateKey).toString("base64");
        }
        return result;
    };
    const get=createRequest(scope,owner.privateKey,peer.publicKey,exchange,now);
    if(name==="success"){
        const result=await get(ticket);
        assert.deepEqual(result.identity,ticket.identity);
        await assert.rejects(get(ticket),/consumed/);
        return "accepted";
    }
    await assert.rejects(get(name==="expired"?{...ticket,expires:10000}:ticket),{
        altered:/signature invalid/,"foreign-request":/not for this request/,stale:/observation stale/,expired:/ticket expired/,
    }[name]);
    return "refused";
}
(async()=>{const rows={};
    for(const name of ["success","altered","foreign-request","stale","expired"])rows[name]=await one(name);
    console.log(JSON.stringify({schema:"BKL046_DRIZZLE_SIGNED_CONSOLE_TEST_V1",scenarios:rows,
        testKeysOnly:true,providerInitialization:"WINDOWS_ERROR_3_AFTER_RESET",
        nativeExecutions:0,scientificClosures:0,admissionRequested:false}));
})().catch(e=>{console.error(e);process.exitCode=1;});
