'use strict';
const assert = require('node:assert/strict');
const {execFile} = require('node:child_process');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {promisify} = require('node:util');
const {packageSubject} = require('./operatore.cjs');
const {runDirectoryFor} = require('./provider_enrollment.cjs');

const EXECUTABLE = 'C:\\Program Files\\PixInsight\\bin\\PixInsight.exe';
const sha256 = raw => createHash('sha256').update(raw).digest('hex');
const execute = promisify(execFile);

function makeRunObserver(enrollment) {
    const directory = runDirectoryFor(enrollment);
    const candidate = path.join(__dirname, '..');
    const subject = packageSubject(candidate, enrollment);
    const {python, runtimePins} = subject;
    const executableSha256 = runtimePins[EXECUTABLE];
    assert(/^[a-f0-9]{64}$/.test(executableSha256), 'PixInsight executable pin missing');
    const reader = path.join(__dirname, 'ricevuta.py');
    const env = Object.fromEntries(Object.entries(process.env)
        .filter(([name]) => !name.toUpperCase().startsWith('PYTHON')));
    const recheckPython = () => {
        assert.equal(fs.realpathSync.native(python), path.normalize(python), 'inspector Python redirected');
        assert.equal(sha256(fs.readFileSync(python)), runtimePins[python], 'inspector Python differs');
    };
    const recheckReader = () => {
        assert.equal(fs.realpathSync.native(reader), reader, 'receipt inspector redirected');
        assert.equal(sha256(fs.readFileSync(reader)), subject.memberSha256['runtime/ricevuta.py'],
            'receipt inspector differs');
    };
    recheckPython();
    recheckReader();
    let firstProof;
    async function read(ticket) {
        recheckPython();
        recheckReader();
        const remaining = ticket.expires - Date.now();
        assert(remaining > 0, 'independent run observation expired');
        const args = ['-I', '-B', '-S', reader, candidate, enrollment.subjectSha256, directory,
            String(enrollment.witnessSession), EXECUTABLE, executableSha256];
        const {stdout} = await execute(python, args, {env, timeout: Math.min(remaining, 5000),
            windowsHide: true, maxBuffer: 32768, encoding: 'utf8'});
        assert(Date.now() < ticket.expires, 'independent run observation expired');
        const {identity, context, app, receiptSha256, receiptBase64} = JSON.parse(stdout);
        const receipt = Buffer.from(receiptBase64, 'base64');
        assert(receipt.length > 0 && receipt.length <= 4096 &&
            receipt.toString('base64') === receiptBase64 && sha256(receipt) === receiptSha256,
        'independent receipt bytes differ');
        const proof = {identity, context, app, receiptSha256};
        if (firstProof) assert.deepEqual(proof, firstProof, 'independent run observation changed');
        else firstProof = proof;
        return {identity, context, app, receipt};
    }

    return {
        async inspectOriginal(ticket) {
            const {identity, context, app} = await read(ticket);
            return {identity, context, app};
        },
        async readReceipt(ticket) {
            return (await read(ticket)).receipt;
        },
    };
}

module.exports = {makeRunObserver};
