'use strict';

const crypto = require('node:crypto');
const path = require('node:path');
const fs = require('node:fs');
const {spawnSync} = require('node:child_process');
const {verify} = require('./verifica-chiave.cjs');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const keys = crypto.generateKeyPairSync('ed25519');
const publicDer = keys.publicKey.export({format:'der',type:'spki'});
const fixture = spawnSync(process.argv[2],['-I','-S','-B',path.join(__dirname,'fixture.py'),sha(publicDer)],
                          {encoding:'utf8',timeout:8000});
if(fixture.status!==0) throw Error(fixture.stderr || 'FIXTURE_FAILED');
const {scope,nowFiletime,receiptRefusals} = JSON.parse(fixture.stdout);
function encode(value) {
    return Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(value).sort(([a],[b])=>a<b?-1:a>b?1:0)))+'\n');
}
const original = {schema:scope.schema,candidateSha256:scope.candidateSha256,receiptSha256:scope.receiptSha256,
                  witnessSha256:scope.witnessSha256,nonce:'be'.repeat(32),
                  issuedFiletime:String(BigInt(nowFiletime)-100n),expiresFiletime:String(BigInt(nowFiletime)+5000n)};
const challengeBytes=encode(original);
const input={scope,challengeBytes,challengePin:sha(challengeBytes),publicDer,
             signature:crypto.sign(null,challengeBytes,keys.privateKey),nowFiletime};
const accepted=verify(input);
if(!accepted.challengeSignatureValid || accepted.authorizesRecovery) throw Error('LAB_POSITIVE');
const badPublic=crypto.generateKeyPairSync('ed25519').publicKey.export({format:'der',type:'spki'});
const changedNonce=encode({...original,nonce:'ab'.repeat(32)});
const changedBinding=encode({...original,witnessSha256:'2'.repeat(64)});
const badSignature=Buffer.from(input.signature);
badSignature[0]^=1;
const cases={
    nonceReplay:{challengeBytes:changedNonce,challengePin:sha(changedNonce)},
    foreignWitness:{challengeBytes:changedBinding,challengePin:sha(changedBinding),
                    signature:crypto.sign(null,changedBinding,keys.privateKey)},
    expired:{nowFiletime:original.expiresFiletime},
    anotherKey:{publicDer:badPublic},
    signatureAltered:{signature:badSignature},
    challengeUnauthenticated:{challengePin:'0'.repeat(64)}
};
const proofRefusals={};
for(const [name,patch] of Object.entries(cases)){
    try{verify({...input,...patch});}
    catch(error){proofRefusals[name]=error.message;continue;}
    throw Error('UNEXPECTED_ACCEPT:'+name);
}
const result={schema:'BKL046_MARS_V12_SCM_RECEIPT_KEY_LAB_V1',receiptRefusals,proofRefusals,
              exactUint64IdentityChecks:true,syntheticWitness:true,ephemeralKey:true,
              realServiceTokenVerified:false,authorizesRecovery:false};
fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2)+'\n',{flag:'wx'});