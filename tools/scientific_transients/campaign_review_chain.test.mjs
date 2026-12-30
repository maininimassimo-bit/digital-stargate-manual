import test from 'node:test';
import assert from 'node:assert/strict';
import {generateKeyPairSync, sign, createHash} from 'node:crypto';
import {inspectReviews, inspectPossession, inspectServiceScope, possessionChallenge} from './campaign_review_chain.mjs';

function enrollment(expiresMs = 2000, nonce = sha('challenge')) {
    const {trustRaw,trustSha256} = fixture();
    const roles = ['arb','rq','owner','supervisor'];
    const services = Object.fromEntries(roles.map((role,i) =>
        [role,{sid:'S-1-5-80-123-456-789-1-'+(i+1),workerSha256:sha('worker'+i)}]));
    const contextRaw = bytes({protocol:'DSG_BKL051_S1_ENROLLMENT_V1',host:'DSG-SHARED',
        trustSha256,currentSha256:sha('current'),nonce,issuedMs:1000,expiresMs,services});
    const inputs = {trustRaw,trustSha256,contextRaw,contextSha256:sha(contextRaw),nowMs:1500};
    const packets = Object.fromEntries(roles.map((role,i) =>
        [role,packet(JSON.parse(possessionChallenge(inputs,role)),i)]));
    return {inputs,packets};
}

test('four service possession proofs confer no authority', () => {
    const {inputs,packets} = enrollment();
    const result = inspectPossession(inputs,packets);
    assert.equal(result.productionQualified,false);
    assert.equal(result.launchAuthorized,false);
    assert.equal(result.admissionRequested,false);
    assert.equal(result.contextSha256,inputs.contextSha256);
    assert.throws(() => inspectPossession(inputs,{...packets,arb:packets.rq}),/SCOPE/);
    const altered = packet(JSON.parse(possessionChallenge(inputs,'owner')),3);
    assert.throws(() => inspectPossession(inputs,{...packets,owner:altered}),/SIGNATURE/);
    delete packets.supervisor;
    assert.throws(() => inspectPossession(inputs,packets),/FIELDS/);
});

test('rejects stale enrollment and substitutions across hosts, workers or roles', () => {
    const {inputs,packets} = enrollment();
    for (const nowMs of [999,2000]) {
        assert.throws(() => inspectPossession({...inputs,nowMs},packets),/TIME/);
    }
    for (const mutate of [
        c => c.host = 'OTHER',
        c => c.nonce = sha('fresh'),
        c => c.currentSha256 = sha('new'),
        c => c.services.arb.sid = c.services.owner.sid,
        c => c.services.rq.workerSha256 = sha('replaced'),
        c => c.services.owner.sid = 'S-1-5-80-1-2-3-4-4294967296',
        c => c.protocol = 'DSG_BKL051_F06_TRUST_ATTESTATION_V1',
    ]) {
        const ctx = JSON.parse(inputs.contextRaw);
        mutate(ctx);
        const contextRaw = bytes(ctx);
        assert.throws(() => inspectPossession({...inputs,contextRaw,contextSha256:sha(contextRaw)},packets),
                      /S1_REVIEW/);
    }
});
import { DatabaseSync } from 'node:sqlite';
import { mkdtempSync, lstatSync, realpathSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fork } from 'node:child_process';
import { once } from 'node:events';
import { consumeReviews, consumeServiceReviews, consumeWindowedServiceReviews, consumePlannedServiceReviews, inspectServiceClaims } from './campaign_custody.mjs';
import {readFileSync} from 'node:fs';

function ledger(t) {
    const dir = mkdtempSync(join(tmpdir(), 's1-consume-'));
    t.after(() => rmSync(dir, {recursive:true,force:true}));
    const path = join(dir,'ledger.sqlite');
    const db = new DatabaseSync(path);
    const ledgerRef = 'c'.repeat(32);
    try {
        db.exec(`CREATE TABLE metadata(protocol TEXT NOT NULL,ledger TEXT NOT NULL) STRICT;
                 CREATE TABLE claims(id TEXT PRIMARY KEY,review TEXT NOT NULL,
                    owner TEXT NOT NULL,consumed INTEGER NOT NULL) STRICT;`);
        db.prepare('INSERT INTO metadata VALUES (?,?)').run('DSG_S1_CONSUMPTION_V1',ledgerRef);
    } finally { db.close(); }
    const stat = lstatSync(path,{bigint:true});
    return {path:realpathSync.native(path),identity:[stat.dev,stat.ino,stat.birthtimeNs].join(':'),
        ledgerRef,reviews:fixture()};
}

function count(path) {
    const db = new DatabaseSync(path,{readOnly:true});
    try { return db.prepare('SELECT count(*) AS n FROM claims').get().n; }
    finally { db.close(); }
}

test('bad ledger, signatures and expiry cannot commit claims', t => {
    const input = ledger(t);
    const clock = () => 1100;
    for (const change of [{identity:'wrong'}, {ledgerRef:'d'.repeat(32)},
        {reviews:{...input.reviews,rqRaw:input.reviews.arbRaw}}, {clock:() => 2000},
        {clock:() => 0}]) {
        assert.throws(() => consumeReviews({...input,clock,...change}));
    }
    const times = [1100,2000];
    assert.throws(() => consumeReviews({...input,clock:() => times.shift()}));
    assert.equal(count(input.path),0);
});

test('a late collision rolls back all earlier inserts and keeps the original claim', t => {
    const input = ledger(t);
    const id = JSON.parse(input.reviews.subjectRaw).frames[2].reservationRef;
    const db = new DatabaseSync(input.path);
    try { db.prepare('INSERT INTO claims VALUES (?,?,?,?)').run(id,'old','old',900); }
    finally { db.close(); }
    assert.throws(() => consumeReviews({...input,clock:() => 1100}));
    assert.equal(count(input.path),1);
    const read = new DatabaseSync(input.path,{readOnly:true});
    try { assert.equal(read.prepare('SELECT review FROM claims WHERE id=?').get(id).review,'old'); }
    finally { read.close(); }
});

test('expired postcommit observation leaves all claims spent', t => {
    const input = ledger(t);
    const times = [1100,1200,2000];
    assert.throws(() => consumeReviews({...input,clock:() => times.shift()}));
    assert.equal(count(input.path),12);
    assert.throws(() => consumeReviews({...input,clock:() => 1500}));
});

async function contender(t) {
    const child = fork(new URL('./campaign_custody_child.mjs',import.meta.url),[],
        {serialization:'advanced',stdio:['ignore','ignore','inherit','ipc']});
    const exit = once(child,'exit');
    t.after(() => { if (child.exitCode === null) child.kill(); });
    await once(child,'message');
    return {child,exit};
}

test('two processes can commit the same review only once', {timeout:30000}, async t => {
    const input = ledger(t);
    const pair = await Promise.all([contender(t),contender(t)]);
    for (const {child} of pair) child.send({input});
    const outcomes = await Promise.all(pair.map(async p => (await p.exit)[0]));
    assert.deepEqual(outcomes.sort(),[0,1]);
    assert.equal(count(input.path),12);
});

test('process exit before or after commit is distinguishable', {timeout:30000}, async t => {
    for (const crashAt of [2,3]) {
        const input = ledger(t);
        const {child,exit} = await contender(t);
        child.send({input,crashAt});
        assert.equal((await exit)[0],37);
        assert.equal(count(input.path),crashAt === 2 ? 0 : 12);
    }
});

const sha = x => createHash('sha256').update(x).digest('hex');
const bytes = x => Buffer.from(JSON.stringify(x, (_, v) =>
    v && typeof v === 'object' && !Array.isArray(v)
        ? Object.fromEntries(Object.entries(v).sort(([a],[b]) => a < b ? -1 : 1)) : v));
const keys = Array.from({length:4}, () => generateKeyPairSync('ed25519'));
const pub = keys.map(k => k.publicKey.export({format:'der',type:'spki'}).toString('base64'));
function packet(body, index) {
    return bytes({body, signature:sign(null, bytes(body), keys[index].privateKey).toString('base64')});
}

function fixture(reserved = ['f'.repeat(32)], plans) {
    const [arb,rq,owner,supervisor] = pub;
    const trustRaw = bytes({protocol:'DSG_BKL051_S1_TRUST_V1',arb,rq,owner,supervisor});
    const subject = {protocol:'DSG_BKL051_TRIPLET_REVIEW_V1', milestone:'BKL-051',
        currentSha256:sha('current'), reservedOperationsSha256:sha(bytes(reserved)), selectionSha256:sha('selection'),
        proposalSha256:sha('proposal'), handoffSha256:sha('handoff'), intentSha256:sha('intent'),
        launchAuthorized:false, scientificValidation:'NOT_VALIDATED',
        frames:[0,1,2].map(ordinal => ({ordinal, operationRef:String(ordinal).repeat(32),
            reservationRef:String(ordinal+3).repeat(32), operatorPlanSha256:sha(plans?.[ordinal] ?? 'plan'+ordinal),
            manifestSha256:sha('manifest'+ordinal),requestSelectionSha256:sha('job'+ordinal)}))};
    const subjectSha256 = sha(bytes(subject));
    const subjectRaw = bytes({...subject,subjectSha256});
    const trustSha256 = sha(trustRaw), reviewRef = 'a'.repeat(32);
    const common = {protocol:'DSG_BKL051_S1_REVIEW_V1',scope:'DSG_BKL051_S1_TRIPLET_REVIEW',
        subjectSha256,trustSha256,reviewRef};
    const arbRaw = packet({...common,role:'ARB',decision:'APPROVED'},0);
    const rqRaw = packet({...common,role:'RQ',decision:'APPROVED',arbSha256:sha(arbRaw)},1);
    const ownerRaw = packet({...common,role:'OWNER',decision:'SUBMIT_FOR_R4',
        arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),issuedMs:1000,expiresMs:plans ? 10000 : 2000},2);
    return {subjectRaw,subjectSha256,trustRaw,trustSha256,reviewRef,arbRaw,rqRaw,ownerRaw,nowMs:1000};
}

function serviceLedger(t, reservedOperations = ['f'.repeat(32)], deadline = 1700, plans, nonce) {
    const input = ledger(t);
    const db = new DatabaseSync(input.path);
    try { db.exec("UPDATE metadata SET protocol='DSG_S1_SERVICE_CONSUMPTION_V1'"); }
    finally { db.close(); }
    const reviews = fixture(reservedOperations, plans);
    const {inputs,packets} = enrollment(deadline, nonce);
    const {contextSha256,contextRaw,trustSha256} = inputs;
    const {proofSetSha256} = inspectPossession(inputs,packets);
    const activationSha256 = sha(bytes({protocol:'DSG_BKL051_S1_SERVICE_SCOPE_V1',
        ledgerRef:input.ledgerRef,reviewRef:reviews.reviewRef,subjectSha256:reviews.subjectSha256,
        contextSha256,trustSha256,proofSetSha256}));
    return {...input,reviews,clock:()=>1300,
        service:{contextSha256,contextRaw,packets,activationSha256,reservedOperations}};
}

function planned(t, seconds = [2,3,900], overhead = 500, mutate = ()=>{}, nonce) {
    const plans = seconds.map((timeoutSeconds,i)=>bytes({protocol:'DSG_TRANSIENT_OPERATOR_PLAN_V1',
        operationRef:String(i).repeat(32),reservationRef:String(i+3).repeat(32),
        manifestSha256:sha('manifest'+i),timeoutSeconds}));
    mutate(plans);
    const input = serviceLedger(t,undefined,6801,plans,nonce);
    const pin = sha(bytes(['DSG_S1_WINDOW_V1',input.ledgerRef,input.reviews.reviewRef,
        input.reviews.subjectSha256,input.service.activationSha256,overhead]));
    return {plans,input,pin};
}

test('valid possession and approval signatures are not interchangeable at consumption', t => {
    const {plans,input,pin} = planned(t);
    const consume = candidate => consumePlannedServiceReviews(candidate,plans,500,pin);
    for (const role of ['arb','rq','owner']) {
        const field = role+'Raw';
        const reviews = {...input.reviews,[field]:input.service.packets[role]};
        assert.throws(() => inspectReviews(reviews), /S1_REVIEW_SCOPE/);
        assert.throws(() => consume({...input,reviews}), /S1_CUSTODY_UNCONFIRMED_NO_RETRY/);
        assert.equal(count(input.path),0);
        const packets = {...input.service.packets,[role]:input.reviews[field]};
        const service = {...input.service,packets};
        assert.throws(() => inspectServiceScope(input.reviews,service,input.ledgerRef,input.clock()),
            /S1_REVIEW_SCOPE/);
        assert.throws(() => consume({...input,service}), /S1_CUSTODY_UNCONFIRMED_NO_RETRY/);
        assert.equal(count(input.path),0);
    }
    const receipt = consume(input);
    assert.equal(receipt.admissionRequested,false);
    assert.equal(count(input.path),16);
    assert.throws(() => consume(input));
    assert.equal(count(input.path),16);
});

test('ordered plan bytes and protected overhead bind the third launch budget', t => {
    const {plans,input,pin} = planned(t);
    for (const bad of [plans.slice(0,2),[...plans].reverse(),[...plans,plans[0]],
        [plans[0],plans[1],Buffer.concat([plans[2],Buffer.from(' ')])]]) {
        assert.throws(()=>consumePlannedServiceReviews(input,bad,500,pin));
    }
    assert.throws(()=>consumePlannedServiceReviews(input,plans,499,pin));
    assert.throws(()=>consumePlannedServiceReviews(input,plans,500,sha('foreign')));
    assert.throws(()=>consumePlannedServiceReviews({...input,clock:()=>1301},plans,500,pin));
    assert.equal(count(input.path),0);
    const receipt = consumePlannedServiceReviews(input,plans,500,pin);
    assert.equal(receipt.expiresMs,6801);
    assert.equal(receipt.windowPolicySha256,pin);
    assert.equal(receipt.requiredMs,5500);
    assert.equal(count(input.path),16);
});

test('repinned duplicate timeout or swapped operation is refused', t => {
    for (const change of [s=>s.replace('{','{"timeoutSeconds":900,'),s=>s.replace('0'.repeat(32),'9'.repeat(32))]) {
        const {plans,input,pin} = planned(t,undefined,500,p=>{p[0]=Buffer.from(change(p[0].toString()));});
        assert.throws(()=>consumePlannedServiceReviews(input,plans,500,pin));
        assert.equal(count(input.path),0);
    }
});

test('even a reviewed timeout must fit operator bounds and the remaining window', t => {
    for (const seconds of [[2,4,1],[0,3,1],[1,true,1],[1,1,901],[1,1,1.5]]) {
        const {plans,input,pin} = planned(t,seconds);
        assert.throws(()=>consumePlannedServiceReviews(input,plans,500,pin));
        assert.equal(count(input.path),0);
    }
});

test('protected budget must fit strictly before either service or Owner expiry', t => {
    for (const deadline of [1700,2200]) {
        const input = serviceLedger(t, undefined, deadline);
        const left = Math.min(deadline,2000)-1300;
        for (const budget of [undefined,0,-1,true,1.5,'1',Number.MAX_SAFE_INTEGER+1,left,left+1]) {
            assert.throws(() => consumeWindowedServiceReviews({...input,requiredMs:1},budget));
            assert.equal(count(input.path),0);
        }
        const receipt = consumeWindowedServiceReviews(input,left-1);
        assert.equal(receipt.expiresMs,1300+left);
        assert.equal(count(input.path),16);
    }
});

test('budget lost before commit rolls back, after commit stays spent', t => {
    for (const after of [false,true]) {
        const input = serviceLedger(t);
        const ticks = after ? [1300,1301,1302] : [1300,1302];
        assert.throws(() => consumeWindowedServiceReviews({...input,clock:()=>ticks.shift()},398));
        assert.equal(ticks.length,0);
        assert.equal(count(input.path),after ? 16 : 0);
        if (after) assert.throws(() => consumeWindowedServiceReviews(input,1));
    }
});

test('service consumption binds four proofs and caps validity at the earliest expiry', t => {
    const input = serviceLedger(t);
    assert.throws(() => consumeReviews(input));
    assert.throws(() => consumeServiceReviews({...ledger(t),service:input.service,clock:input.clock}));
    assert.equal(count(input.path),0);
    const receipt = consumeServiceReviews(input);
    assert.equal(receipt.expiresMs,1700);
    assert.equal(receipt.serviceActivationSha256,input.service.activationSha256);
    assert.equal(receipt.launchAuthorized,false);
    assert.equal(receipt.admissionRequested,false);
    assert.equal(count(input.path),16);
    assert.throws(() => consumeServiceReviews(input));
    assert.equal(count(input.path),16);
});

test('missing, foreign, expired or reserved service inputs leave no claims', t => {
    const input = serviceLedger(t);
    const {service} = input;
    for (const patch of [{packets:{}},{contextSha256:sha('other')},{activationSha256:sha('other')},
        {reservedOperations:[]},{reservedOperations:['d'.repeat(32)]},
        {packets:{...service.packets,supervisor:service.packets.owner}}]) {
        assert.throws(() => consumeServiceReviews({...input,service:{...service,...patch}}));
    }
    const conflict = serviceLedger(t,['0'.repeat(32)]);
    assert.throws(() => consumeServiceReviews(conflict));
    assert.equal(count(conflict.path),0);
    let at = 1300;
    assert.throws(() => consumeServiceReviews({...input,clock:()=>{const n=at; at=1700; return n;}}));
    assert.equal(count(input.path),0);
});

test('planned reviews, service proofs, plans and policy cannot cross triplets', t => {
    const {input, plans, pin} = planned(t);
    const alt = planned(t, [3,2,900], 500, undefined, sha('second challenge'));
    assert.notEqual(input.service.contextSha256, alt.input.service.contextSha256);
    assert.notDeepEqual(input.service.packets, alt.input.service.packets);
    assert.notEqual(input.reviews.subjectSha256, alt.input.reviews.subjectSha256);
    for (const [candidate, files, policy] of [
        [{...input, reviews:alt.input.reviews}, plans, pin],
        [{...input, service:alt.input.service}, plans, pin],
        [{...input, service:{...input.service, packets:alt.input.service.packets}}, plans, pin],
        [{...input, service:{...input.service, activationSha256:alt.input.service.activationSha256}}, plans, pin],
        [input, alt.plans, pin],
        [input, plans, alt.pin],
    ]) {
        assert.throws(() => consumePlannedServiceReviews(candidate, files, 500, policy),
            /S1_CUSTODY_UNCONFIRMED_NO_RETRY/);
        assert.equal(count(input.path), 0);
    }
    for (const valid of [{input, plans, pin}, alt]) {
        consumePlannedServiceReviews(valid.input, valid.plans, 500, valid.pin);
        assert.equal(count(valid.input.path), 16);
    }
});

test('each planned claim collision rolls back the entire transaction', t => {
    const {input, plans, pin} = planned(t);
    const submit = () => consumePlannedServiceReviews(input, plans, 500, pin);
    const subject = JSON.parse(input.reviews.subjectRaw);
    const scope = inspectServiceScope(input.reviews, input.service, input.ledgerRef, input.clock());
    const ids = [
        input.reviews.reviewRef, subject.subjectSha256, subject.intentSha256,
        subject.selectionSha256, subject.handoffSha256, sha(input.reviews.ownerRaw),
        ...subject.frames.flatMap(frame => [frame.operationRef, frame.reservationRef]),
        scope.nonce, scope.contextSha256, scope.proofSetSha256, scope.activationSha256,
    ];
    assert.equal(new Set(ids).size, 16);
    function snapshot(path) {
        const db = new DatabaseSync(path, {readOnly:true});
        try { return db.prepare('SELECT * FROM claims ORDER BY id').all(); }
        finally { db.close(); }
    }
    for (const id of ids) {
        const {path, identity, ledgerRef} = serviceLedger(t);
        assert.equal(ledgerRef, input.ledgerRef);
        const db = new DatabaseSync(path);
        try {
            db.prepare('INSERT INTO claims VALUES (?,?,?,?)').run(id, 'previous', 'different', 1200);
        } finally { db.close(); }
        const before = snapshot(path);
        assert.throws(() => consumePlannedServiceReviews({...input, path, identity}, plans, 500, pin),
            /S1_CUSTODY_UNCONFIRMED_NO_RETRY/);
        assert.deepEqual(snapshot(path), before);
    }
    submit();
    const after = snapshot(input.path);
    assert.deepEqual(after.map(row => row.id), ids.sort());
    assert.throws(submit, /S1_CUSTODY_UNCONFIRMED_NO_RETRY/);
    assert.deepEqual(snapshot(input.path), after);
});

test('historical service claims are read without issuing another receipt', t => {
    const {input, plans, pin} = planned(t);
    assert.throws(() => inspectServiceClaims(input));
    consumePlannedServiceReviews(input, plans, 500, pin);
    const before = readFileSync(input.path);
    const expected = {state:'MATCHED_HISTORICAL_CLAIMS', count:16,
        implicitReplay:false, launchAuthorized:false, releaseAuthorized:false};
    assert.deepEqual(inspectServiceClaims({...input, clock:() => assert.fail()}), expected);
    for (const change of [{identity:'bad'}, {ledgerRef:'0'.repeat(32)},
        {reviews:{...input.reviews, arbRaw:input.reviews.rqRaw}},
        {service:{...input.service, activationSha256:sha('foreign')}}]) {
        assert.throws(() => inspectServiceClaims({...input, ...change}));
    }
    assert.deepEqual(readFileSync(input.path), before);
    assert.throws(() => consumePlannedServiceReviews(input, plans, 500, pin));
});

test('incomplete or conflicting history never implies a retry', t => {
    for (const sql of [
        "DELETE FROM claims WHERE id=review",
        "DELETE FROM claims WHERE id<>review",
        "UPDATE claims SET owner='other' WHERE id=review",
        "UPDATE claims SET review='other' WHERE id=review",
        "UPDATE claims SET consumed=consumed+1 WHERE id=review",
        "UPDATE claims SET consumed=6801",
        "UPDATE claims SET id='other' WHERE id=owner",
        "INSERT INTO claims SELECT 'extra',review,'foreign',consumed FROM claims LIMIT 1",
        "INSERT INTO claims SELECT 'extra','foreign',owner,consumed FROM claims LIMIT 1",
        "UPDATE metadata SET protocol='DSG_S1_CONSUMPTION_V1'",
    ]) {
        const {input, plans, pin} = planned(t);
        consumePlannedServiceReviews(input, plans, 500, pin);
        const db = new DatabaseSync(input.path);
        try { db.exec(sql); } finally { db.close(); }
        const before = readFileSync(input.path);
        assert.throws(() => inspectServiceClaims(input), /S1_(CUSTODY|REVIEW)_/, sql);
        assert.deepEqual(readFileSync(input.path), before);
    }
});

test('a different campaign cannot reuse a committed challenge', t => {
    const input = serviceLedger(t);
    const db = new DatabaseSync(input.path);
    try {
        db.prepare('INSERT INTO claims VALUES (?,?,?,?)').run(
            JSON.parse(input.service.contextRaw).nonce,'other','other',1100);
    } finally { db.close(); }
    assert.throws(() => consumeServiceReviews(input));
    assert.equal(count(input.path),1);
});

test('inspection does not admit or start', () => {
    const f = fixture();
    const result = inspectReviews(f);
    assert.equal(result.ownerSha256,sha(f.ownerRaw));
    assert.equal(result.launchAuthorized,false);
    assert.equal(result.admissionRequested,false);
    assert.equal(result.scientificValidation,'NOT_VALIDATED');
    assert.deepEqual(inspectReviews(f),result);
});

test('rejects stale, foreign and noncanonical inputs', () => {
    const f = fixture();
    for (const change of [{nowMs:999},{nowMs:2000},{nowMs:NaN},{reviewRef:'b'.repeat(32)},
        {subjectSha256:sha('other')},{trustSha256:sha('other')},
        {arbRaw:Buffer.concat([f.arbRaw,Buffer.from(' ')])},
        {trustRaw:Buffer.from('{"arb":1,"arb":1}')}])
        assert.throws(() => inspectReviews({...f,...change}),/S1_REVIEW/);
});

test('rejects wrong signers, F06 scope, broken links and launch escalation', () => {
    const f = fixture();
    for (const [name,index,change] of [['arbRaw',1,{}],['rqRaw',0,{}],['ownerRaw',3,{}],
        ['arbRaw',0,{scope:'DSG_BKL051_F06_COMPLETE_VM_LAUNCHER'}],
        ['rqRaw',1,{arbSha256:sha('other')}],['ownerRaw',2,{rqSha256:sha('other')}],
        ['ownerRaw',2,{decision:'START'}]]) {
        const raw = packet({...JSON.parse(f[name]).body,...change},index);
        assert.throws(() => inspectReviews({...f,[name]:raw}),/S1_REVIEW_(SIGNATURE|SCOPE)/);
    }
});

test('rejects reused public keys and repeated operation IDs even if repinned', () => {
    const f = fixture();
    const trustRaw = bytes({...JSON.parse(f.trustRaw),supervisor:pub[0]});
    assert.throws(() => inspectReviews({...f,trustRaw,trustSha256:sha(trustRaw)}),/ROLES/);
    const {subjectSha256:old,...subject} = JSON.parse(f.subjectRaw);
    subject.frames[1].operationRef = subject.frames[0].reservationRef;
    const subjectSha256 = sha(bytes(subject));
    const subjectRaw = bytes({...subject,subjectSha256});
    assert.throws(() => inspectReviews({...f,subjectRaw,subjectSha256}),/IDENTITY/);
});
