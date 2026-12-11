'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {createInterface}=require('node:readline');
const {spawnSync}=require('node:child_process');
const {bindChallengeFactory,respondWindowChallenge}=require('./osservatore.cjs');
const [role,python]=process.argv.slice(2);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const input=createInterface({input:process.stdin})[Symbol.asyncIterator]();
const send=row=>process.stdout.write(JSON.stringify(row)+'\n');
const canonical=require('./verbale-chiusura.cjs').canonical;
const {verifyClose}=require('./verbale-chiusura.cjs');

async function receive(){
    const item=await input.next();
    assert(!item.done&&Buffer.byteLength(item.value)<=16384);
    return JSON.parse(item.value);
}

async function main(){
    if(role==='observer'){
        const keys=crypto.generateKeyPairSync('ed25519');
        const spki=keys.publicKey.export({type:'spki',format:'der'});
        send({observerPublic:spki.toString('base64'),observerKeySha256:digest(spki)});
        const {challenge,subjectSha256,lease,ticket}=await receive();
        const probe=path.join(__dirname,'finestra-prova.py');
        const frame=path.join(__dirname,'observer','frame.png');
        const prove=respondWindowChallenge(challenge,{subjectSha256,readLease:()=>lease,readExpectedWindow:()=>ticket,
            verifyWin32(row){
                return digest(fs.readFileSync(frame))===row.frameSha256&&spawnSync(
                    python,['-I','-S','-B',probe,JSON.stringify(row)],{timeout:4000,windowsHide:true}).status===0;
            },sign:body=>crypto.sign(null,body,keys.privateKey)});
        send({packet:prove.toString('base64')});
        const {mandate,lease:atClose}=await receive();
        const check=verifyClose({mandate,ticket,lease:atClose,proofSha256:digest(prove)});
        assert.throws(()=>check({...mandate.closePacket,signature:Buffer.alloc(64).toString('base64')}),
            /DECAM_CLOSE_SIGNATURE/);
        assert.throws(()=>verifyClose({mandate,ticket:{...ticket,request:ticket.request+'-other'},
            lease:atClose,proofSha256:digest(prove)})(mandate.closePacket),/DECAM_CLOSE_SCOPE/);
        assert.throws(()=>check(mandate.closePacket,mandate.closePacket.body.expiresAtMs),/DECAM_CLOSE_EXPIRED/);
        assert(check(mandate.closePacket));
        assert.throws(()=>check(mandate.closePacket),/DECAM_CLOSE_REPLAY/);
        send({verified:true,badSignatureRejected:true,foreignRequestRejected:true,expiredRejected:true,
            replayRejected:true,mandateSha256:digest(Buffer.from(canonical(mandate.closePacket)))});
        return;
    }
    assert.equal(role,'service');
    let {subjectSha256,observerPublic,observerKeySha256,lease,ticket}=await receive();
    const observerPublicKey=crypto.createPublicKey({type:'spki',format:'der',key:Buffer.from(observerPublic,'base64')});
    const prepare=bindChallengeFactory({subjectSha256,observerKeySha256,observerPublicKey,readLease:()=>lease});
    const {challenge,verify}=prepare(ticket);
    send({challenge});
    const reply=await receive();
    lease=reply.lease;
    const packet=Buffer.from(reply.packet,'base64');
    assert.equal(verify(packet),true);
    assert.throws(()=>verify(packet),/DECAM_WINDOW_WITNESS_CHALLENGE_CONSUMED/);
    send({proofVerified:true,repeatRejected:true,challengeSha256:digest(Buffer.from(challenge.challenge,'hex')),
        packetSha256:digest(packet),frameSha256:ticket.frameSha256,hwnd:ticket.hwnd,pid:ticket.pid,session:ticket.session,
        creationFiletime:ticket.creationFiletime,reservation:ticket.reservation});
}

main().catch(error=>{console.error(error);process.exitCode=1;});
