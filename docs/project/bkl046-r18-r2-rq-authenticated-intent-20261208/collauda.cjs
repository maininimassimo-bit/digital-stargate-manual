'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const cp=require('node:child_process');
const pin='551dbf9d59954d23a881c957363beae8bd24e22fa7d7600281506c52c49b3fed';
const scope='DSG_PI_COMMON_COORDINATOR_R18_R2';
const subjectSha256='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const manifestSha256='cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const reviews={ARB:'f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2',
    RQ:'6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf'};
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const flat=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));
const fixtureCases=[
    ['verified','RECEIPT_VERIFIED',null],
    ['uncertain','SIGNING_OUTCOME_UNCERTAIN',null],
    ['missing-intent','INTENT_ABSENT',null],
    ['altered-intent','EVIDENCE_REJECTED','INTENT'],
    ['foreign-witness','EVIDENCE_REJECTED','INTENT'],
    ['wrong-role','EVIDENCE_REJECTED','INTENT'],
    ['wrong-batch','EVIDENCE_REJECTED','INTENT'],
    ['wrong-decision-pin','EVIDENCE_REJECTED','INTENT'],
    ['expired-intent','EVIDENCE_REJECTED','INTENT'],
    ['substituted-arb','EVIDENCE_REJECTED','PREDECESSOR'],
    ['untrusted-witness-pin','EVIDENCE_REJECTED','TRUST'],
    ['aliased-witness','EVIDENCE_REJECTED','TRUST'],
    ['rq-for-other-arb','EVIDENCE_REJECTED','RECEIPT'],
    ['malformed-receipt','EVIDENCE_REJECTED','RECEIPT'],
    ['decision-other-scope','EVIDENCE_REJECTED','DECISION']
];

function signed(body,key) {
    const raw=flat(body);
    const signature=crypto.sign(null,raw,key).toString('base64');
    return Buffer.concat([Buffer.from('{"body":'),raw,Buffer.from(',"signature":"'+signature+'"}')]);
}

function produce(folder) {
    const pairs={};
    for (const role of ['arb','rq','witness','other']) {
        pairs[role]=crypto.generateKeyPairSync('ed25519');
    }
    const pub=role=>pairs[role].publicKey.export({format:'der',type:'spki'});
    const policyRaw=flat({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope,
        arbPublic:pub('arb').toString('base64'),rqPublic:pub('rq').toString('base64')});
    const policyPin=sha(policyRaw);
    const witnessPublicRaw=pub('witness');
    const witnessPin=sha(witnessPublicRaw);
    const review=role=>({protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1',scope,role,decision:'APPROVED',
        subjectSha256,manifestSha256,technicalReviewSha256:reviews[role]});
    const arb=review('ARB');
    const arbRaw=signed(arb,pairs.arb.privateKey);
    const rq={...review('RQ'),signedArbSha256:sha(arbRaw)};
    const receiptRaw=signed(rq,pairs.rq.privateKey);
    const decision={...rq,protocol:'DSG_R4_COMMON_ISSUE_AUTHORITY_V1',trustSha256:policyPin,
        validFromUtc:'2026-12-08T19:00:00.000Z',validUntilUtc:'2026-12-08T21:00:00.000Z'};
    const decisionRaw=flat(decision);
    const decisionPin=sha(decisionRaw);
    const batchSha256=sha(flat({scope,subjectSha256,manifestSha256,trustSha256:policyPin}));
    const intent={protocol:'DSG_R4_COMMON_SIGNED_INTENT_V1',scope,role:'RQ',phase:'BEFORE_SIGN',
        subjectSha256,manifestSha256,batchSha256,bodySha256:sha(flat(rq)),decisionSha256:decisionPin,
        arbReceiptSha256:sha(arbRaw),trustSha256:policyPin,recordedAtUtc:'2026-12-08T20:00:00.000Z'};
    const mark=(patch,key='witness')=>signed({...intent,...patch},pairs[key].privateKey);
    const intentRaw=mark({});
    const basis={policyRaw,decisionRaw,witnessPublicRaw,arbRaw,intentRaw,receiptRaw};
    const fallbackDecision=flat({...decision,scope:'MARS_V12'});
    const forged=Buffer.from(intentRaw.toString().replace('BEFORE_SIGN','AFTER_SIGN'));
    const changes={
        verified:{},uncertain:{receiptRaw:null},'missing-intent':{intentRaw:null},
        'altered-intent':{intentRaw:forged},'foreign-witness':{intentRaw:mark({},'other')},
        'wrong-role':{intentRaw:mark({role:'ARB'})},
        'wrong-batch':{intentRaw:mark({batchSha256:'0'.repeat(64)})},
        'wrong-decision-pin':{intentRaw:mark({decisionSha256:'1'.repeat(64)})},
        'expired-intent':{intentRaw:mark({recordedAtUtc:decision.validUntilUtc})},
        'substituted-arb':{arbRaw:signed({...arb,subjectSha256:'2'.repeat(64)},pairs.arb.privateKey)},
        'untrusted-witness-pin':{},'aliased-witness':{witnessPublicRaw:pub('rq')},
        'rq-for-other-arb':{receiptRaw:signed({...rq,signedArbSha256:'3'.repeat(64)},pairs.rq.privateKey)},
        'malformed-receipt':{receiptRaw:Buffer.from('{}')},
        'decision-other-scope':{decisionRaw:fallbackDecision}
    };
    const external={};
    for (const [name] of fixtureCases) {
        const input={...basis,...changes[name]};
        const wire=Object.fromEntries(Object.entries(input).map(([field,raw])=>[field,raw===null?null:raw.toString('base64')]));
        const handle=fs.openSync(path.join(folder,name+'.json'),'wx');
        try {
            fs.writeFileSync(handle,JSON.stringify(wire));
            fs.fsyncSync(handle);
        } finally { fs.closeSync(handle); }
        external[name]={policyPin,decisionPin,witnessPin};
    }
    external['untrusted-witness-pin'].witnessPin='4'.repeat(64);
    external['aliased-witness'].witnessPin=sha(pub('rq'));
    external['decision-other-scope'].decisionPin=sha(fallbackDecision);
    process.stdout.write(JSON.stringify(external)+'\n');
}

function readCase(folder,name) {
    assert(fixtureCases.some(([value])=>value===name));
    const file=path.join(folder,name+'.json');
    const raw=fs.readFileSync(file);
    assert(raw.length<65536);
    const expected=JSON.parse(fs.readFileSync(0,'utf8'));
    const input=Object.fromEntries(Object.entries(JSON.parse(raw)).map(([field,b64])=>
        [field,b64===null?null:Buffer.from(b64,'base64')]));
    const modulePath=path.join(__dirname,'recupera.cjs');
    const bytes=fs.readFileSync(modulePath);
    assert.equal(sha(bytes),pin);
    const env={exports:{}};
    vm.runInNewContext(bytes.toString('utf8'),{module:env,Buffer,require},{filename:modulePath});
    process.stdout.write(JSON.stringify(env.exports.inspect({...input,...expected}))+'\n');
}

function suite() {
    const folder=fs.mkdtempSync(path.join(__dirname,'replica-'));
    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(__dirname));
    try {
        const run=(mode,args,options)=>cp.execFileSync(process.execPath,[__filename,mode,folder,...args],{
            ...options,timeout:15000
        });
        const pins=JSON.parse(run('produce',[]));
        const digest=()=>Object.fromEntries(fs.readdirSync(folder).sort().map(file=>[file,sha(fs.readFileSync(path.join(folder,file)))]));
        const before=digest();
        const results=fixtureCases.map(([name,status,phase])=>{
            const result=JSON.parse(run('read',[name],{input:JSON.stringify(pins[name])}));
            assert.equal(result.status,status,name);
            assert.equal(result.phase??null,phase,name);
            assert.equal(result.hold,true,name);
            assert.equal(result.retryAllowed,false,name);
            assert.equal(result.releaseAllowed,false,name);
            if (status==='RECEIPT_VERIFIED') assert.match(result.receiptSha256,/^[a-f0-9]{64}$/);
            if (['RECEIPT_VERIFIED','SIGNING_OUTCOME_UNCERTAIN'].includes(status)) {
                assert.equal(result.authenticatedIntent,true,name);
            }
            return {name,status,phase};
        });
        assert.deepEqual(digest(),before);
        process.stdout.write(JSON.stringify({schema:'BKL046_R18_R2_RQ_AUTHENTICATED_INTENT_REPLICA_V1',
            results,fixtureProducerExitedBeforeReadback:true,independentReaderPerCase:true,
            evidenceFilesUnchanged:true,alwaysHold:true,externalTrustFixtureOnly:true,
            serviceTokensQualified:false,scmTouched:false,powerLossTested:false,
            canonicalRegistryAccessed:false,admissionRequested:false,pixInsightStarted:false},null,2)+'\n');
    } finally {
        for (const [name] of fixtureCases) {
            const file=path.join(folder,name+'.json');
            if (fs.existsSync(file)) fs.unlinkSync(file);
        }
        fs.rmdirSync(folder);
    }
}

if (process.env.COMPUTERNAME?.toUpperCase()!=='DSG-SHARED') throw Error('Wrong host');
if (process.argv.length===2) suite();
else {
    const [mode,folder,name]=process.argv.slice(2);
    const root=fs.realpathSync(folder);
    assert.equal(path.dirname(root),fs.realpathSync(__dirname));
    assert(path.basename(root).startsWith('replica-'));
    if (mode==='produce') produce(root);
    else {
        assert.equal(mode,'read');
        readCase(root,name);
    }
}