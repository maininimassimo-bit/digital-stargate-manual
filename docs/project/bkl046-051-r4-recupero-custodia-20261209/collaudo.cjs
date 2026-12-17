'use strict';

const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const crypto = require('node:crypto');
const {once} = require('node:events');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');
const mandate = require('../BKL046-051-R4-Mandato-Generazioni-20261209/mandato.cjs');
const installer = path.join(__dirname, '..', 'BKL046-051-R4-Pubblicatore-Generazioni-20261209', 'ripresa.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(installer)).digest('hex'),
    'f72443aa040842c68702aa626bb89908b18c65ef0fd09e97790eb8c9a9501cc3');
const {publisher} = require(installer);

const source = path.join(__dirname, '..', 'BKL046-051-R4-Descrittori-Generazioni-20261209', 'finali');
const commonVerifier = require(path.join(source, 'pacchetto', 'binding-comune.cjs'));
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') {
        return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    }
    return JSON.stringify(value);
}
const encode = value => Buffer.from(canonical(value));
const load = name => fs.readFileSync(path.join(source, name));
const pair = () => crypto.generateKeyPairSync('ed25519');
const publicOf = key => key.publicKey.export({type: 'spki', format: 'der'});
const sign = (body, key) => encode({body,
    signature: crypto.sign(null, encode(body), key.privateKey).toString('base64')});

function fixture({live, marker}, historical) {
    const subjectRaw = load('COMMON-SUBJECT.proposto.json');
    const subject = JSON.parse(subjectRaw);
    const subjectSha = sha(subjectRaw);
    const arb = pair(), rq = pair(), owner = pair();
    const review = {protocol: 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1', subjectSha256: subjectSha,
        manifestSha256: subject.manifestSha256, decision: 'APPROVED'};
    const arbRaw = sign({...review, role: 'ARB'}, arb);
    const rqRaw = sign({...review, role: 'RQ', arbSha256: sha(arbRaw)}, rq);
    const reviews = Object.fromEntries([['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw]]
        .map(([name, raw]) => [name, {path: subject.root + '\\' + name, sha256: sha(raw), result: 'APPROVED'}]));
    const currentRaw = encode({...JSON.parse(load('CURRENT.proposto.json')),
        state: 'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS', reviews, archiveObserver: {
            protocol: 'DSG_R4_ARCHIVE_OBSERVER_V1', stateIds: live.nextChain,
            lockId: live.nextLock, archiveId: live.archive,
        }});
    const bytes = new Map(Object.keys(subject.fileSha256).map(name => [name, load('pacchetto/' + name)]));
    for (const [name, raw] of [['CURRENT.json', currentRaw], ['COMMON-SUBJECT.json', subjectRaw],
        ['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw], ['MANIFEST-R4.json', load('MANIFEST-R4.proposto.json')]]) {
        bytes.set(name, raw);
    }
    const trustRaw = encode({protocol: 'DSG_R4_R11_F06_COMMON_TRUST_V1', arbPublic: publicOf(arb).toString('base64'),
        rqPublic: publicOf(rq).toString('base64')});
    const commonOptions = {trustRaw, trustedTrustSha256: sha(trustRaw), trustedSubjectSha256: subjectSha,
        trustedCurrentSha256: sha(currentRaw), expectedF06SubjectSha256: subject.f06SubjectSha256,
        expectedRoot: subject.root};
    const verified = commonVerifier.verify({...commonOptions, read: name => bytes.get(name)});
    const common = {commonSubjectSha256: verified.subjectSha256, currentSha256: verified.currentSha256};
    bytes.set('GENERATION.json', Buffer.from(marker));
    bytes.set('HKLM:RegistryIdentity', encode({protocol: 'DSG_R4_GENERATION_IDENTITY_V1',
        next: {protocol: 'DSG_R4_REGISTRY_IDENTITY_V1', statePath: live.state, stateChain: live.nextChain,
            lock: live.nextLock, currentSha256: verified.currentSha256},
        previousChain: live.previousChain, previousLock: live.previousLock, selectorId: live.selectorId,
        selectorSha256: sha(bytes.get('GENERATION.json'))}));
    const steps = [...bytes.keys()].filter(name => name !== 'CURRENT.json').concat('CURRENT.json')
        .map(id => ({id, before: id === 'CURRENT.json' ? sha(historical) : null, after: sha(bytes.get(id))}));
    const catalogue = {bytes, steps, common};
    const installerSha256 = sha(loadInstaller());
    const intent = mandate.buildIntent(catalogue, installerSha256);
    return {catalogue, installerSha256, commonOptions, trustedOwnerSpki: publicOf(owner).toString('base64'),
        trustedOwnerSha256: sha(publicOf(owner)), mandateRaw: sign({protocol: 'DSG_R4_GENERATION_PUBLICATION_MANDATE_V1',
            action: 'PUBLISH_WITH_BOTH_GENERATIONS_SEALED', intentSha256: mandate.intentSha256(intent),
            notBeforeMs: 1000, expiresAtMs: 2000}, owner)};
}
const loadInstaller = () => fs.readFileSync(installer);

async function main(python) {
    assert.equal(sha(fs.readFileSync(python)), 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
    const replica = fs.mkdtempSync(path.join(__dirname, 'fixture-'));
    const historical = Buffer.from('historical fixture CURRENT');
    for (const name of ['state','state-v2','archive-fixture','f06-release-v1']) fs.mkdirSync(path.join(replica,name));
    for (const name of ['state','state-v2']) {
        const lock = path.join(replica,name,'host.lock');
        fs.writeFileSync(lock, '', {flag: 'wx'});
        fs.chmodSync(lock, 0o444);
    }
    fs.writeFileSync(path.join(replica,'CURRENT.json'), historical, {flag: 'wx'});
    function start(mode) {
        const child = spawn(python, ['-I','-S','-B',path.join(__dirname,'custodia.py'),replica,mode],
            {stdio: ['pipe','pipe','inherit'], windowsHide: true});
        const closed = once(child,'close');
        const lines = readline.createInterface({input: child.stdout})[Symbol.asyncIterator]();
        async function read() {
            const row = await lines.next();
            if (row.done) throw Error('CUSTODY_PROCESS_EXITED');
            return JSON.parse(row.value);
        }
        return {pid: child.pid, closed, read, end: () => child.stdin.end(),
            async request(action, fields = {}) {
                assert(child.stdin.writable, 'Custody input closed');
                child.stdin.write(JSON.stringify({action,...fields}) + '\n');
                return read();
            }};
    }

    let custody = start('init');
    let interruption;
    let completed = 0;
    const interruptions = [{name: 'payloadAfter', index: 0, when: 'after'},
        {name: 'selectorBefore', index: 21, when: 'before'},
        {name: 'selectorAfter', index: 21, when: 'after'},
        {name: 'policyAfter', index: 22, when: 'after'},
        {name: 'currentAfter', index: 23, when: 'after'}];
    const recovered = [];
    let copiedSelectorRejected = false;
    try {
        const {ready, marker} = await custody.read();
        const inputs = fixture({live: ready.live, marker}, historical);
        const configure = () => custody.request('configure', {steps: inputs.catalogue.steps});
        assert.equal((await configure()).live.prefix, 0);
        const backend = {
            async readHeld() {
                const state = await custody.request('observe');
                return {...state, observed: new Map(Object.entries(state.observed))};
            },
            async writeHeld({step, raw, prefix}, confirm) {
                await confirm();
                const result = await custody.request('write', {step, prefix, hex: raw.toString('hex'),
                    interrupt: interruption?.when});
                assert.equal(result.live.prefix, prefix + 1);
            },
        };
        const authorizeInputs = {...inputs, now: () => 1500};
        let resume = publisher(authorizeInputs, backend);
        async function recover(expected) {
            custody = start('resume');
            const opened = await custody.read();
            assert.equal(opened.marker, marker);
            assert.equal((await configure()).live.prefix, expected);
            assert.deepEqual(await custody.request('contend'), [32,32]);
            resume = publisher(authorizeInputs, backend);
        }
        for (const cut of interruptions) {
            while (completed < cut.index) {
                assert.equal((await resume()).prefix, ++completed);
            }
            interruption = cut;
            await assert.rejects(resume, /CUSTODY_PROCESS_EXITED/);
            assert.deepEqual(await custody.closed, [73,null]);
            for (const name of ['state','state-v2']) {
                const lock = path.join(replica,name,'host.lock');
                assert.equal(fs.statSync(lock).mode & 0o222, 0, 'Seal did not survive termination');
                fs.closeSync(fs.openSync(lock,'r'));
            }
            interruption = undefined;
            completed = cut.index + (cut.when === 'after' ? 1 : 0);
            if (cut.name === 'selectorAfter') {
                const installed = path.join(replica,'GENERATION.json');
                const original = path.join(replica,'.original-fixture-selector');
                fs.renameSync(installed,original);
                fs.copyFileSync(original,installed,fs.constants.COPYFILE_EXCL);
                await recover(completed);
                await assert.rejects(resume, /R4_PUBLISH_IDENTITY:selectorId/);
                copiedSelectorRejected = true;
                custody.end();
                assert.deepEqual(await custody.closed,[0,null]);
                fs.renameSync(installed,path.join(replica,'.copied-fixture-selector'));
                fs.renameSync(original,installed);
            }
            await recover(completed);
            recovered.push({phase: cut.name, prefix: completed});
        }
        assert.deepEqual(await resume(), {state: 'COMPLETE_BOTH_GENERATIONS_SEALED', prefix: 24});
        assert.equal(commonVerifier.verify({...inputs.commonOptions,
            read: name => fs.readFileSync(path.join(replica, name))}).fileCount, 17);
        assert.deepEqual(await custody.request('close'), {fixtureKeyRemoved: true});
        assert.deepEqual(await custody.closed,[0,null]);
    } finally {
        custody.end();
        await custody.closed;
        for (const name of ['state','state-v2']) fs.chmodSync(path.join(replica,name,'host.lock'),0o666);
        // Keep the isolated replica available as a forensic record of the run.
    }
    console.log(JSON.stringify({fixtureOnly: true, publishedPhases: completed, recovered, copiedSelectorRejected,
        bothSealsSurvived: true, fixtureKeyRemoved: true, productionChanged: false,
        admissionRequested: false, pixInsightStarted: false}));
}

main(process.argv[2]).catch(error => { console.error(error); process.exitCode = 1; });
