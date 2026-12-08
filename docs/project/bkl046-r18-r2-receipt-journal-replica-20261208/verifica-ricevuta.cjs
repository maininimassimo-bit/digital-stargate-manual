'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const {encode,candidatePolicy,sha,openRequests}=require('./richieste.cjs');

const mode=process.argv[2];
if(mode==='fixture'){
    const arb=crypto.generateKeyPairSync('ed25519'),rq=crypto.generateKeyPairSync('ed25519');
    const publicDer=key=>key.publicKey.export({format:'der',type:'spki'}).toString('base64');
    const policy=candidatePolicy(publicDer(arb),publicDer(rq));
    const requests=openRequests(policy,sha(policy));
    const arbBody=requests.arbRequest();
    const sign=(body,key)=>encode({body:JSON.parse(body),signature:crypto.sign(null,body,key.privateKey).toString('base64')});
    const arbReceipt=sign(arbBody,arb);
    const rqBody=requests.rqRequest(arbReceipt);
    const rqReceipt=sign(rqBody,rq);
    console.log(JSON.stringify({policy:policy.toString('base64'),arbBody:arbBody.toString('base64'),
        arbReceipt:arbReceipt.toString('base64'),rqBody:rqBody.toString('base64'),rqReceipt:rqReceipt.toString('base64')}));
}else if(mode==='verify'){
    const input=JSON.parse(fs.readFileSync(0,'utf8'));
    if(!['ARB','RQ'].includes(input.role)) process.exit(1);
    const policyRaw=Buffer.from(input.policy,'base64');
    const requests=openRequests(policyRaw,input.policySha256);
    const policy=JSON.parse(policyRaw);
    const raw=Buffer.from(input.receipt,'base64');
    const packet=JSON.parse(raw);
    const expected=input.role==='ARB'?requests.arbRequest():requests.rqRequest(Buffer.from(input.arbReceipt,'base64'));
    const signature=Buffer.from(packet.signature,'base64');
    const publicKey=crypto.createPublicKey({key:Buffer.from(input.role==='ARB'?policy.arbPublic:policy.rqPublic,'base64'),
        format:'der',type:'spki'});
    const ok=Object.keys(packet).sort().join(',')==='body,signature'&&encode(packet).equals(raw)&&
        expected.equals(Buffer.from(input.expected,'base64'))&&encode(packet.body).equals(expected)&&
        signature.length===64&&signature.toString('base64')===packet.signature&&
        crypto.verify(null,expected,publicKey,signature);
    process.stdout.write(ok?'PASS':'REFUSE');
}else{
    process.exitCode=2;
}