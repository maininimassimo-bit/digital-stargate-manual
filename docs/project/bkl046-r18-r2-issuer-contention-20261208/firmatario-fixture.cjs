'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const vm=require('node:vm');

const source='O:\\BKL046-R18-R2-Emittente-Firme-Comuni-20261208\\emittente.cjs';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const bytes=fs.readFileSync(source);
assert.equal(hash(bytes),'62b92df9181ec56b3f5883a33d5a819d71370a813ff05c3fd1572c1e2d7d9768');
const env={exports:{}};
vm.runInNewContext(bytes.toString('utf8'),{module:env,Buffer,require,process,Date},{filename:source});
const [action, root] = process.argv.slice(1);
const SCOPE='DSG_PI_COMMON_COORDINATOR_R18_R2';
const SUBJECT='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const MANIFEST='cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const ARB='f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2';
const encode=obj=>Buffer.from(JSON.stringify(obj,Object.keys(obj).sort()));
const fixture=path.join(root,'fixture.json');
const now=Date.parse('2026-12-08T20:00:00.000Z');

function create() {
    const arb=crypto.generateKeyPairSync('ed25519'), rq=crypto.generateKeyPairSync('ed25519');
    const wire=key=>key.export({type:'spki',format:'der'}).toString('base64');
    const policyRaw=encode({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope:SCOPE,
                            arbPublic:wire(arb.publicKey),rqPublic:wire(rq.publicKey)});
    fs.writeFileSync(fixture,JSON.stringify({policy:policyRaw.toString('base64'),
        arbPrivate:arb.privateKey.export({format:'pem',type:'pkcs8'})}),{flag:'wx'});
}

function issue(mode) {
    const material=JSON.parse(fs.readFileSync(fixture,'utf8'));
    const policyRaw=Buffer.from(material.policy,'base64');
    const policyPin=hash(policyRaw);
    const decision=encode({protocol:'DSG_R4_COMMON_ISSUE_AUTHORITY_V1',scope:SCOPE,role:'ARB',
        decision:'APPROVED',subjectSha256:SUBJECT,manifestSha256:MANIFEST,
        trustSha256:policyPin,technicalReviewSha256:ARB,
        validFromUtc:'2026-12-08T19:00:00.000Z',validUntilUtc:'2026-12-08T21:00:00.000Z'});
    const issuer=env.exports.prepareIssuer({role:'ARB',policyRaw,trustedPolicySha256:policyPin,
        trustedDecisionSha256:hash(decision),protectedOutputRoot:root,clock:()=>now,
        signWithRoleKey(content) {
            const signature=crypto.sign(null,content,material.arbPrivate);
            const log=fs.openSync(path.join(root,'invocations.log'),'a');
            try {
                fs.writeSync(log,process.pid+'\n');
                fs.fsyncSync(log);
            } finally { fs.closeSync(log); }
            if (mode==='held') {
                fs.writeFileSync(path.join(root,'ready.json'), JSON.stringify({pid:process.pid}),{flag:'wx'});
                const stopAt=Date.now()+15000;
                const view=new Int32Array(new SharedArrayBuffer(4));
                while (!fs.existsSync(path.join(root,'continue'))) {
                    if (Date.now()>=stopAt) throw Error('FIXTURE_SIGNER_DEADLINE');
                    Atomics.wait(view,0,0,25);
                }
            }
            return signature;
        }});
    const result=issuer(decision);
    if (mode==='held') {
        fs.writeFileSync(path.join(root,'published.json'),JSON.stringify(result),{flag:'wx'});
    }
    process.stdout.write(JSON.stringify(result)+'\n');
}

if (action==='prepare') create();
else {
    assert(['held','issue'].includes(action),'FIXTURE_ACTION');
    issue(action);
}