'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const vm=require('node:vm');
const cp=require('node:child_process');

const source='O:\\BKL046-R18-R2-Emittente-Firme-Comuni-20261208\\emittente.cjs';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const bytes=fs.readFileSync(source);
assert.equal(hash(bytes),'62b92df9181ec56b3f5883a33d5a819d71370a813ff05c3fd1572c1e2d7d9768');
const env={exports:{}};
vm.runInNewContext(bytes.toString('utf8'),{module:env,Buffer,require,process,Date},{filename:source});
const [action, root, packageRoot, anchoredContext, inherited, volume, fileId, python, runtimeHandles] = process.argv.slice(1);
const SCOPE='DSG_PI_COMMON_COORDINATOR_R18_R2';
const SUBJECT='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const MANIFEST='cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const ARB='f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2';
const RQ='6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf';
const encode=obj=>Buffer.from(JSON.stringify(obj,Object.keys(obj).sort()));
const fixture=path.join(root,'fixture.json');
const contextPath=path.join(root,'public-context.json');
const witnessSource=fs.readFileSync(path.join(packageRoot,'testimone.cjs'));
assert.equal(hash(witnessSource),'d40e75df0f05954a7409b6d9069ee30e3fea5fd07e01c6838da752d8ce6711d9');
const now=Date.parse('2026-12-08T20:00:00.000Z');
const custody=(()=>{
    const file=path.join(packageRoot,'custodia-avvio.cjs');
    const raw=fs.readFileSync(file);
    assert.equal(hash(raw),'6457c5f86eb1d9fb0b54d4da2da0ccb35bd575f82b1c216c731c92c1063bbb4a');
    const box={exports:{}};
    vm.runInNewContext(raw.toString('ascii'),{module:box,Buffer,require,process},{filename:file});
    return box.exports;
})();

const bundle=(()=>{
    const file=path.join(packageRoot,'recupera-custodia.cjs');
    const raw=fs.readFileSync(file);
    assert.equal(hash(raw),'08a85c404cdf385aee30a470d7a58ed261023a1d33426674dc0b870358ddb117');
    const box={exports:{}};
    vm.runInNewContext(raw.toString('ascii'),{module:box,Buffer,require},{filename:file});
    return box.exports;
})();

const externalStore=(()=>{
    const file=path.join(packageRoot,'registro-separato.cjs');
    const raw=fs.readFileSync(file);
    assert.equal(hash(raw),'61a399da2a59d85a811411494a3c3e7430e307a26bc1f6de7985d585b45a70b7');
    const box={exports:{}};
    vm.runInNewContext(raw.toString('ascii'),{module:box,Buffer,require},{filename:file});
    return box.exports;
})();

const journal=(()=>{
    const file=path.join(packageRoot,'registro-emissione.cjs');
    const raw=fs.readFileSync(file);
    assert.equal(hash(raw),'af11b4d140ed4376a71dd9c263e568e38878851641c2bfb07fe753e4c817b2e7');
    const box={exports:{}};
    vm.runInNewContext(raw.toString('ascii'),{module:box,Buffer,require},{filename:file});
    return box.exports;
})();

function authority(role, policyPin, arbReceipt) {
    const data={protocol:'DSG_R4_COMMON_ISSUE_AUTHORITY_V1',scope:SCOPE,role,
        decision:'APPROVED',subjectSha256:SUBJECT,manifestSha256:MANIFEST,
        trustSha256:policyPin,technicalReviewSha256:role==='RQ'?RQ:ARB,
        validFromUtc:'2026-12-08T19:00:00.000Z',validUntilUtc:'2026-12-08T21:00:00.000Z'};
    if (role==='RQ') data.signedArbSha256=arbReceipt;
    return encode(data);
}

function bind(role,policy,decision,sign) {
    return env.exports.prepareIssuer({role,policyRaw:policy,trustedPolicySha256:hash(policy),
        trustedDecisionSha256:hash(decision),protectedOutputRoot:root,clock:()=>now,signWithRoleKey:sign});
}

function create() {
    const arb=crypto.generateKeyPairSync('ed25519'), rq=crypto.generateKeyPairSync('ed25519');
    const wire=key=>key.export({type:'spki',format:'der'}).toString('base64');
    const policy=encode({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope:SCOPE,
                         arbPublic:wire(arb.publicKey),rqPublic:wire(rq.publicKey)});
    const request=authority('ARB',hash(policy));
    const prior=bind('ARB',policy,request,body=>crypto.sign(null,body,arb.privateKey))(request);
    assert.equal(prior.status,'PUBLISHED');
    const witness=cp.execFileSync(process.execPath,['-e',witnessSource.toString(),'prepare',root],{timeout:8000});
    const custodySource=fs.readFileSync(path.join(packageRoot,'custodia-avvio.cjs'));
    assert.equal(hash(custodySource),'6457c5f86eb1d9fb0b54d4da2da0ccb35bd575f82b1c216c731c92c1063bbb4a');
    const custodian=cp.execFileSync(process.execPath,['-e',custodySource.toString(),'custody-prepare',root],{timeout:8000});
    const rqDecision=authority('RQ',hash(policy),prior.receiptSha256);
    const external=externalStore.enroll(anchoredContext,prior.batchSha256,syncWrite);
    const primaryDevice=String(fs.statSync(root,{bigint:true}).dev);
    assert.notEqual(external.device,primaryDevice,'RQ_ANCHOR_VOLUME');
    const logEnrollment=journal.enroll(JSON.parse(inherited));
    const context=Buffer.from(JSON.stringify({journal:logEnrollment.context,policy:policy.toString('base64'),witness:witness.toString(),
        custodian:custodian.toString(),decision:rqDecision.toString('base64'),
        arbReceiptSha256:prior.receiptSha256,batch:prior.batchSha256,external}));
    externalStore.provision(external,hash(context),prior.batchSha256,syncWrite);
    logEnrollment.write(hash(context),prior.batchSha256,syncWrite);
    syncWrite(contextPath,context,'wx');
    fs.writeFileSync(fixture,JSON.stringify({
        rqPrivate:rq.privateKey.export({format:'pem',type:'pkcs8'})}),{flag:'wx'});
}

function syncWrite(file,raw,mode) {
    const handle=fs.openSync(file,mode);
    try {
        fs.writeFileSync(handle,raw);
        fs.fsyncSync(handle);
    } finally { fs.closeSync(handle); }
}

function pause(checkpoint) {
    syncWrite(path.join(root,'ready.json'), JSON.stringify({pid:process.pid,checkpoint,runtimeHandles:JSON.parse(runtimeHandles)}),'wx');
    const stopAt=Date.now()+15000;
    const view=new Int32Array(new SharedArrayBuffer(4));
    while (!fs.existsSync(path.join(root,'continue'))) {
        if (Date.now()>=stopAt) throw Error('FIXTURE_SIGNER_DEADLINE');
        Atomics.wait(view,0,0,25);
    }
}

function readContext() {
    const raw=fs.readFileSync(contextPath);
    assert.equal(hash(raw),anchoredContext,'CONTEXT_PIN_DRIFT');
    return JSON.parse(raw);
}

function checkedView(status,phase) {
    return {status,phase,authenticatedCustody:false,hold:true,retryAllowed:false,releaseAllowed:false};
}

function inspected(allowPendingJournal=false) {
    const context=readContext();
    let journalState;
    try {
        journalState=journal.verify(context.journal,anchoredContext,context.batch).state;
    } catch (error) {
        return checkedView('EVIDENCE_REJECTED','JOURNAL');
    }
    const policyRaw=Buffer.from(context.policy,'base64');
    const decisionRaw=Buffer.from(context.decision,'base64');
    const witnessPublicRaw=Buffer.from(context.witness,'base64');
    const readOptional=(file)=>{
        try { return fs.readFileSync(file); }
        catch (error) {
            if (error.code==='ENOENT') return null;
            throw error;
        }
    };
    const sourcePath='O:\\BKL046-R18-R2-Intento-RQ-Autenticato-20261208\\recupera.cjs';
    const raw=fs.readFileSync(sourcePath);
    assert.equal(hash(raw),'551dbf9d59954d23a881c957363beae8bd24e22fa7d7600281506c52c49b3fed');
    const box={exports:{}};
    vm.runInNewContext(raw.toString(),{module:box,Buffer,require},{filename:sourcePath});
    let intentRaw=readOptional(path.join(root,'rq',context.batch+'.intent'));
    const receiptRaw=readOptional(path.join(root,'rq',context.batch+'.json'));
    let snapshot;
    try {
        snapshot=externalStore.observe(context.external,anchoredContext,context.batch);
    } catch (error) {
        return checkedView('EVIDENCE_REJECTED','ANCHOR');
    }
    const {permit,mirror}=snapshot;
    if (permit==='ready' && (mirror!==null || intentRaw!==null || receiptRaw!==null)) {
        return checkedView('EVIDENCE_REJECTED','PERMIT_STATE');
    }
    if (permit==='spent' && mirror===null && intentRaw===null && receiptRaw===null) {
        return checkedView('EVIDENCE_REJECTED','PERMIT_SPENT');
    }
    if (mirror!==null && intentRaw===null) return checkedView('EVIDENCE_REJECTED','PRIMARY_MISSING');
    if (mirror===null && (intentRaw!==null || receiptRaw!==null)) {
        return checkedView('EVIDENCE_REJECTED','ANCHOR_MISSING');
    }
    let authenticatedCustody=false;
    const originalIntent=intentRaw;
    try {
        if (intentRaw!==null) {
            const policy=JSON.parse(policyRaw);
            const keys=[policy.arbPublic,policy.rqPublic,context.witness,context.custodian];
            assert.equal(new Set(keys).size,4,'RQ_RECOVERY_ROLE_ALIAS');
            const pinned=keys.map(custody.publicKeyExact);
            intentRaw=bundle.open(intentRaw,anchoredContext,pinned[2],context.custodian,custody);
            authenticatedCustody=true;
        }
    } catch (error) {
        return checkedView('EVIDENCE_REJECTED','CUSTODY');
    }
    if (mirror!==null && !mirror.equals(originalIntent)) return checkedView('EVIDENCE_REJECTED','ANCHOR_DIFFERS');
    const result=box.exports.inspect({policyRaw,decisionRaw,witnessPublicRaw,
        policyPin:hash(policyRaw),decisionPin:hash(decisionRaw),witnessPin:hash(witnessPublicRaw),
        arbRaw:fs.readFileSync(path.join(root,'arb',context.batch+'.json')),
        intentRaw,receiptRaw});
    if (result.status==='INTENT_ABSENT' && journalState==='CONSUMED') {
        return checkedView('EVIDENCE_REJECTED','JOURNAL_CONSUMED');
    }
    if (receiptRaw!==null && journalState!=='CONSUMED') {
        return checkedView('EVIDENCE_REJECTED','JOURNAL_INCONSISTENT');
    }
    if (result.status==='SIGNING_OUTCOME_UNCERTAIN' && journalState!=='CONSUMED' && !allowPendingJournal) {
        return checkedView('EVIDENCE_REJECTED','JOURNAL_NOT_CONSUMED');
    }
    return {...result,authenticatedCustody,externalAnchorVerified:mirror!==null};
}

function readLaunch() {
    const buffer=Buffer.alloc(701);
    let used=0;
    while (used<buffer.length) {
        const got=fs.readSync(0,buffer,used,buffer.length-used,null);
        if (!got) break;
        used+=got;
    }
    assert(used>0 && used<buffer.length,'RQ_LAUNCH_FRAME_LENGTH');
    const wire=buffer.subarray(0,used);
    const {body}=custody.decode(wire);
    assert(body.pid===process.pid,'RQ_LAUNCH_PID');
    return {wire,created:body.creationFiletime};
}

function issue(mode) {
    const {wire,created}=readLaunch();
    const context=readContext();
    const policy=Buffer.from(context.policy,'base64');
    const decision=Buffer.from(context.decision,'base64');
    assert(decision.equals(authority('RQ',hash(policy),context.arbReceiptSha256)));
    const previous=inspected();
    if (previous.status!=='RECEIPT_VERIFIED' && previous.status!=='INTENT_ABSENT') {
        process.stdout.write(JSON.stringify({status:previous.status,hold:true,retryAllowed:false})+'\n');
        return;
    }
    const issuer=bind('RQ',policy,decision,content => {
        const leaf=path.join(root,'rq',context.batch+'.intent');
        if (fs.existsSync(leaf)) throw Error('RQ_SIGNING_INTENT_PRESENT');
        const intent=encode({protocol:'DSG_R4_COMMON_SIGNED_INTENT_V1',scope:SCOPE,role:'RQ',
            phase:'BEFORE_SIGN',subjectSha256:SUBJECT,manifestSha256:MANIFEST,batchSha256:context.batch,
            bodySha256:mode==='wrong-witness-decision' ? '0'.repeat(64) : hash(content),decisionSha256:hash(decision),arbReceiptSha256:context.arbReceiptSha256,
            trustSha256:hash(policy),recordedAtUtc:new Date(now).toISOString()});
        const proxy=fs.readFileSync(path.join(packageRoot,'testimone-avvio.py'));
        assert.equal(hash(proxy),'035694561dadd25fc81e5bc1436f18db96c8903716060b3d5b2da8cfc1594480');
        const sender=mode==='wrong-witness-parent' ? process.pid+1 : process.pid;
        const expectedFile=mode==='wrong-witness-lock' ? '0'.repeat(32) : fileId;
        const args=['-I','-S','-B','-c',proxy.toString(),packageRoot,root,String(sender),created,inherited,volume,
                    expectedFile,anchoredContext,hash(witnessSource)];
        const request=encode({intent:intent.toString('base64'),launch:wire.toString('base64')});
        const witness=cp.spawnSync(python,args,{input:request,timeout:10000});
        if (witness.status!==0) throw Error('RQ_WITNESS_REJECTED '+String(witness.stderr??''));
        const attested=witness.stdout;
        const mover=fs.readFileSync(path.join(packageRoot,'consuma-permesso.py'));
        assert.equal(hash(mover),'365e8fae66cb09c7ab836716ce9d47a750c20a8c6759e18ed73d8055b51e42b7');
        externalStore.spend(context.external,anchoredContext,context.batch,folder=>{
            const move=cp.spawnSync(python,['-I','-S','-B','-c',mover.toString('ascii'),folder],{timeout:8000});
            if (move.status!==0) throw Error('RQ_PERMIT_MOVE '+String(move.stderr??''));
        });
        if (mode==='after-permit') pause(mode);
        try {
            syncWrite(leaf,attested,'wx');
        } catch (error) {
            if (error.code==='EEXIST') throw Error('RQ_SIGNING_INTENT_PRESENT');
            throw error;
        }
        externalStore.commit(context.external,anchoredContext,context.batch,attested,syncWrite);
        const pending=inspected(true);
        assert.equal(pending.status,'SIGNING_OUTCOME_UNCERTAIN');
        assert.equal(pending.externalAnchorVerified,true);
        assert.equal(pending.authenticatedIntent,true);
        assert.equal(pending.authenticatedCustody,true);
        journal.consume(context.journal,anchoredContext,context.batch);
        const check=inspected();
        assert.deepEqual(check,pending);
        if (mode==='before-sign' || mode==='after-journal') pause(mode);
        const material=JSON.parse(fs.readFileSync(fixture,'utf8'));
        const sig=crypto.sign(null,content,material.rqPrivate);
        syncWrite(path.join(root,'invocations.log'),process.pid+'\n','a');
        if (mode==='after-sign' || mode==='held' || mode.startsWith('recovery-') || mode.startsWith('total-loss-') || mode==='journal-rollback-receipt-present') pause(mode);
        return sig;
    });
    let result;
    try {
        result=issuer(decision);
    } catch (error) {
        if (error.message!=='RQ_SIGNING_INTENT_PRESENT') throw error;
        result={status:'SIGNING_OUTCOME_UNCERTAIN',hold:true,retryAllowed:false};
    }
    if (mode==='held' || mode==='recovery-missing-local-after-publication' || mode.startsWith('total-loss-') || mode==='journal-rollback-receipt-present') {
        syncWrite(path.join(root,'published.json'),JSON.stringify(result),'wx');
    }
    process.stdout.write(JSON.stringify(result)+'\n');
}

if (action==='prepare') create();
else if (action==='read-attestation') process.stdout.write(JSON.stringify(inspected())+'\n');
else {
    assert(['held','issue','before-sign','after-sign','wrong-witness-parent',
            'wrong-witness-lock','wrong-witness-decision','wrong-witness-object','linked-witness-lock','wrong-launch-created','wrong-launch-pid','missing-launch','altered-launch-signature','foreign-launch-key',
            'wrong-launch-context','recovery-replaced-launch','recovery-changed-intent','recovery-truncated','recovery-missing-local-after-sign',
            'recovery-missing-local-after-publication','recovery-missing-anchor','recovery-missing-provision',
            'after-permit','total-loss-with-spent','total-loss-without-spent','total-loss-recreated-ready',
            'after-journal','total-loss-restored-original-ready','total-loss-journal-torn',
            'journal-rollback-receipt-present'].includes(action),'FIXTURE_ACTION');
    issue(action);
}