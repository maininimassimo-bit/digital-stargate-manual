'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const crypto = require('node:crypto');
const { once } = require('node:events');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');
const { manifest } = require('../BKL046-051-R4-Pubblicazione-Ripresa-20261209/catalogo.cjs');
const { resumeNext } = require('./ripresa.cjs');

const root = path.dirname(__dirname);
const fixture = path.join(root, 'BKL046-051-R4-Pubblicazione-Ripresa-20261209', 'replica-pubblicazione-8BGZR9');
const baseline = path.join(root, 'BKL046-051-R4-Baseline-Installazione-20261209', 'originali');
const authorityDirectory = path.join(fixture, 'firma-effimera');
const input = {
    authorityDirectory,
    commonTrustSha256: '02c18d8c7b90c0fe2277854a0fc9d447bcf9a46460e440f8d146e63fea38c77f',
    f06SubjectFile: path.join(root, 'BKL051-F06-PREPARE-Durata-Intera-20261209', 'replica-offline', 'review-subject.json'),
    f06SubjectSha256: 'a46dd17d497d840d9430ffe62b95857f735befbdff7c40c8d3c134a328d656a5',
    commonSubjectSha256: '9c9542b41ab7c074ad475965906005eb54925d40e0f27c94bdcf82db66b06fbb',
};
const policyId = 'HKLM:RegistryIdentity';
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

async function main(python) {
    const catalogue = manifest(input);
    const { steps, bytes, common } = catalogue;
    const sandbox = fs.mkdtempSync(path.join(__dirname, 'replica-custodia-'));
    const destination = leaf => path.join(sandbox, leaf);
    const state = destination('state');
    fs.mkdirSync(state);
    const lock = path.join(state, 'host.lock');
    fs.writeFileSync(lock, '', { flag: 'wx' });
    fs.chmodSync(lock, 0o444);
    for (const step of steps) {
        if (step.id === policyId) continue;
        const target = destination(step.id);
        fs.mkdirSync(path.dirname(target), { recursive: true });
        if (step.before !== null) fs.copyFileSync(path.join(baseline, step.id), target, fs.constants.COPYFILE_EXCL);
    }
    const worker = spawn(python, ['-I', '-S', '-B', path.join(__dirname, 'custodia_replica.py'),
        sandbox, sha(bytes.get(policyId))], { stdio: ['pipe', 'pipe', 'inherit'], windowsHide: true });
    const closed = once(worker, 'close');
    const lines = readline.createInterface({ input: worker.stdout })[Symbol.asyncIterator]();
    async function read() {
        const result = await lines.next();
        assert(!result.done, 'Custody process ended early');
        return JSON.parse(result.value);
    }
    async function request(operation, fields = {}) {
        worker.stdin.write(JSON.stringify({ operation, ...fields }) + '\n');
        return read();
    }
    let contention = 0;
    let writes = 0;
    let fixtureKeyRemoved = false;
    const backend = {
        async readHeld() {
            const result = await request('observe');
            return { observed: new Map(Object.entries(result.observed)), custody: result.custody };
        },
        async authorizeHeld(step, position) {
            assert.equal(steps[position], step);
            assert.deepEqual(await request('contend'), { winError: 32 });
            contention++;
            return true; // Fixture authority, scoped to this disposable directory.
        },
        destination,
        async writePolicyHeld(raw) {
            assert.deepEqual(await request('policy', { value: raw.toString('utf8') }), { policySha256: sha(raw) });
            writes++;
        },
    };

    try {
        assert.deepEqual(await read(), { fixtureOnly: true, ready: true });
        let checks = 0;
        await assert.rejects(() => resumeNext(catalogue, { ...backend, authorizeHeld: async () => ++checks === 1 }),
            /R4_RESUME_AUTHORITY/);
        assert.equal(checks, 2);
        assert.equal((await backend.readHeld()).observed.get(steps[0].id), null);
        for (let index = 0; index < steps.length; index++) {
            const after = await resumeNext(catalogue, backend);
            assert.equal(after.prefix, index + 1);
        }
        assert.equal((await resumeNext(catalogue, backend)).state, 'COMPLETE_BYTES_REOPEN_REQUIRES_AUTHORITY');
        assert.equal(writes, 1);
        assert.equal(contention, 45);
        const verify = require('../BKL046-051-Common-F06-Custody-Rebind-20261209/pacchetto/binding-comune.cjs').verify;
        const installed = verify({ read: leaf => fs.readFileSync(destination(leaf)),
            trustRaw: fs.readFileSync(path.join(authorityDirectory, 'COMMON-TRUST.json')),
            trustedTrustSha256: input.commonTrustSha256, trustedSubjectSha256: input.commonSubjectSha256,
            trustedCurrentSha256: common.currentSha256, expectedF06SubjectSha256: input.f06SubjectSha256,
            expectedRoot: 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1' });
        assert.equal(installed.fileCount, 17);
        assert.deepEqual(await request('close'), { closed: true, fixtureKeyRemoved: true });
        fixtureKeyRemoved = true;
    } finally {
        worker.stdin.end();
        assert.deepEqual(await closed, [0, null]);
    }
    fs.closeSync(fs.openSync(lock, 'r'));
    console.log(JSON.stringify({ fixtureOnly: true, realExclusiveHandleAcrossPhases: steps.length,
        contentionChecks: contention, nativeHkcuWrites: writes, fixtureKeyRemoved, signedCommonMembers: 17,
        authorityRevocationRejected: true, canonicalWritten: false, admissionRequested: false }));
}

main(process.argv[2]).catch(error => { console.error(error); process.exitCode = 1; });
