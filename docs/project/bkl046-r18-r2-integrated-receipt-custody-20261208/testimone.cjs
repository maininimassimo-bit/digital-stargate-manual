'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openRoleEmitter}=require('./emettitore.cjs');

const role=process.argv[2];
if(!['ARB','RQ'].includes(role)||typeof process.send!=='function') throw Error('R18_FIXTURE_MODE');
const key=crypto.generateKeyPairSync('ed25519');
const spki=key.publicKey.export({format:'der',type:'spki'}).toString('base64');
const technical=fs.readFileSync(path.join('O:/BKL046-API-probe-R4-Revisioni-Comune-R18-R2-20261208',
    role+'-tecnica-r2.json'));
process.send({ready:true,role,pid:process.pid,spki});

process.on('message',request=>{
    let vaultReads=0;
    let owner={...request.owner};
    let token={role,pid:process.pid,lab:true};
    const expectedToken={...token};
    if(request.fault==='foreignOwner') owner.author='another-account';
    if(request.fault==='wrongToken') token={...token,role:role==='ARB'?'RQ':'ARB'};
    const policyRaw=Buffer.from(request.policyRaw,'base64');
    try{
        const emitter=openRoleEmitter({role,policyRaw,attestedPolicySha256:request.attestedPolicySha256,
            readOwnerDecision:()=>owner,readRoleToken:()=>token,expectedRoleToken:expectedToken,
            readTechnical:()=>request.fault==='technicalDrift'?Buffer.from('{}'):technical,
            signInsideVault(body){
                vaultReads++;
                if(request.fault==='ownerDrift') owner={...owner,id:owner.id+1,url:owner.url.replace(/-\d+$/,'-'+(owner.id+1))};
                if(request.fault==='tokenDrift') token={...token,lab:false};
                const signer=request.fault==='wrongVaultKey'?crypto.generateKeyPairSync('ed25519').privateKey:key.privateKey;
                return crypto.sign(null,body,signer);
            }});
        const input={bodyRaw:Buffer.from(request.bodyRaw,'base64')};
        if(request.signedArbRaw!==undefined) input.signedArbRaw=Buffer.from(request.signedArbRaw,'base64');
        const receipt=emitter.issue(input);
        let replay;
        try{
            emitter.issue(input);
        }catch(error){
            replay=error.message;
        }
        process.send({ok:true,vaultReads,receipt:receipt.toString('base64'),replay});
    }catch(error){
        process.send({ok:false,reason:error.message,vaultReads});
    }
});