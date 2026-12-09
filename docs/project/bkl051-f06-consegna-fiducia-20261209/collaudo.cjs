'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {acquire} = require('./acquisisci.cjs');
const [verifier, candidate, material, sentinel] = process.argv.slice(2).map(p=>path.resolve(p));
const sha = bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
assert.equal(sha(fs.readFileSync(verifier)), '504fc17fb14f0a0f5b6fb73be98bfe1971c4cd26ece607919306942745004185');
const {verify, canonical, scope, roles} = require(verifier);
const encode = value=>Buffer.from(canonical(value));
const keys = Object.fromEntries(Object.values(roles).map(key=>[
    key,crypto.generateKeyPairSync('ed25519').publicKey.export({format:'der',type:'spki'}).toString('base64'),
]));
const trust = encode({protocol:'DSG_BKL051_F06_TRUST_V2', ...keys});
const nowMs = 1796400000000;
const statement = {
    protocol:'DSG_BKL051_F06_TRUST_ATTESTATION_V1', ...scope, trustSha256:sha(trust),
    notBeforeMs:nowMs-5000, expiresAtMs:nowMs+5000,
    roleBindings:Object.fromEntries(Object.entries(roles).map(([role, key])=>[
        role,{principal:'fixture:'+role.toLowerCase(), spkiSha256:sha(Buffer.from(keys[key],'base64'))},
    ])),
};

const commit='1'.repeat(40), id=777;
const dir='docs/project/bkl051-f06-trust/';
function api({statementRaw=encode(statement), trustRaw=trust, update={}, author=304545711}={}) {
    let reads=0;
    const content=raw=>({type:'file', encoding:'base64', size:raw.length, content:raw.toString('base64')});
    return suffix=>{
        if (suffix==='pulls/659') return {number:659,base:{repo:{id:1299488083,owner:{id:304545711}}}};
        if (suffix==='commits/'+commit) return {sha:commit};
        if (suffix==='issues/comments/'+id) return {id, user:{id:author,login:'maininimassimo-bit'},
            issue_url:'https://api.github.com/repos/maininimassimo-bit/digital-stargate-manual/issues/659',
            author_association:'OWNER', body:`DSG BKL051 F06 TRUST V1 ${commit} ${sha(statementRaw)}`,
            updated_at:'2026-12-09T12:00:00Z', ...(++reads===2?update:{})};
        for (const [file, raw] of [['attestation.json',statementRaw],['trust.json',trustRaw]])
            if (suffix==='contents/'+dir+file+'?ref='+commit) return {path:dir+file,...content(raw)};
        throw Error('Endpoint inatteso');
    };
}
const run=(config={},check=verify,clock=nowMs)=>acquire(api(config),id,check,{candidateDir:candidate,materialPath:material,nowMs:clock});
const bundle=run();
assert.equal(bundle.protocol,'DSG_BKL051_F06_FREEZE_INPUT_V1');
assert.equal(bundle.receipt.operationRef,scope.operationRef);
assert.equal(bundle.receipt.verificationOnly,true);
assert.deepEqual(Buffer.from(bundle.publicInputs.trustBase64,'base64'),trust);
assert.deepEqual(Buffer.from(bundle.publicInputs.attestationBase64,'base64'),encode(statement));
assert.throws(()=>run({author:0}), /F06_GITHUB_COMMENT_OWNER_ID/);
assert.throws(()=>run({update:{updated_at:'2026-12-09T13:00:00Z'}}), /F06_GITHUB_ATTESTATION_EDITED/);
assert.throws(()=>run({trustRaw:Buffer.from('{}')}), /F06_ATTESTATION_TRUST_PIN/);
const invalid=fs.readFileSync(sentinel);
assert.throws(()=>run({trustRaw:invalid,statementRaw:encode({...statement,trustSha256:sha(invalid)})}), /F06_AUTHORITY_FIELDS/);
assert.throws(()=>run({},verify,statement.expiresAtMs), /F06_ATTESTATION_TIME/);
assert.throws(()=>run({},args=>({...verify(args),reviewOrGrantIssued:true})), /F06_GITHUB_RECEIPT_SCOPE/);
assert.throws(()=>run({statementRaw:encode({...statement,operationRef:'5'.repeat(32)})}), /F06_ATTESTATION_SCOPE/);
console.log(JSON.stringify({genuineVerifierFixture:true, exactPublicBytes:true,
    rejectedCases:['wrong-author','comment-edited','wrong-trust-bytes','placeholder','expired','wrong-receipt-scope','wrong-operation'],
    productionTrustAcquired:false, reviewOrGrantIssued:false, admissionRequested:false, pixInsightStarted:false}));
