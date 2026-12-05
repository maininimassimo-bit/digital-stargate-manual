'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { createHash } = require('node:crypto');
const { once } = require('node:events');
const fs = require('node:fs/promises');
const path = require('node:path');

const transportPin = 'd1d4b6e35d3ac1ebf9345f8b89c06ede733b1c877b92964246946dd3eee2a425';
const manifestPin = '3d5ccac6e9e68e97a01e281926ae5293527eb7fd674e2a60f390b06673ad8296';
const subjectPin = '0211ebfec1c87316fc9cb476bcebd6b1c10dd9d53f8a1f3394c5a19365c1608a';

const witness = String.raw`
const read = require('node:readline').createInterface({ input: process.stdin });
const scenario = process.argv[1];
const payload = Buffer.from(JSON.stringify({ kind: 'witness', note: 'é' }) + '\n');
const close = () => { read.close(); process.disconnect(); process.stdin.pause(); };
read.once('line', line => {
    const message = JSON.parse(line);
    if (message.command !== 'STATUS') process.exit(19);
    if (scenario === 'exit-after-final-line') return process.stdout.write(payload, () => process.exit(0));
    if (scenario === 'exit-without-response') return process.exit(7);
    if (scenario === 'late') return setTimeout(() => process.stdout.write(payload, close), 700);
    if (scenario === 'oversized') return process.stdout.write(Buffer.alloc(16385, 65), close);
    if (scenario === 'duplicate') return process.stdout.write(Buffer.concat([payload, payload]), close);
    if (scenario === 'invalid-utf8') return process.stdout.write(Buffer.from([123, 34, 128, 34, 125, 10]), close);
    if (scenario === 'fragmented') {
        const split = payload.indexOf(195) + 1;
        process.stdout.write(payload.subarray(0, split));
        return setTimeout(() => process.stdout.write(payload.subarray(split), close), 75);
    }
    process.exit(21);
});
process.on('message', value => { if (value === 'close') close(); });
process.send('ready');
`;

const sha = bytes => createHash('sha256').update(bytes).digest('hex');

async function pinned(location, pin) {
    const bytes = await fs.readFile(location);
    assert.equal(sha(bytes), pin, path.basename(location));
    return bytes;
}

async function runCase(attachTransport, scratch, name, expected) {
    const folder = await fs.mkdtemp(path.join(scratch, 'f06-' + name + '-'));
    if (name === 'journal-denied') await fs.mkdir(path.join(folder, 'commands.jsonl'));
    const child = spawn(process.execPath, ['-e', witness, name], {
        windowsHide: true, stdio: ['pipe', 'pipe', 'pipe', 'ipc'],
    });
    const closed = once(child, 'close');
    const transport = attachTransport(child, folder, { maxWaitMs: name === 'late' ? 350 : 3000 });
    let outcome;
    try {
        const [ready] = await once(child, 'message');
        assert.equal(ready, 'ready');
        try {
            const answer = await transport.send({ command: 'STATUS' });
            assert.deepEqual(answer, { kind: 'witness', note: 'é' });
            outcome = 'ACCEPTED';
        } catch (error) {
            outcome = error.code || error.message;
        }
        if (name === 'journal-denied') {
            assert.ok(['EISDIR', 'EPERM', 'EACCES'].includes(outcome), outcome);
            outcome = 'JOURNAL_DENIED';
            child.send('close');
        }
        assert.equal(outcome, expected);
        if (expected !== 'ACCEPTED') {
            assert.equal(transport.responses.length, 0);
            assert.throws(() => transport.send({ command: 'STATUS' }), /TRANSPORT_NOT_ACTIONABLE/);
        }
        const [code, signal] = await closed;
        assert.equal(signal, null);
        assert.equal(code, name === 'exit-without-response' ? 7 : 0);
        await transport.exitJournal;
        // A fenced response may still be journaled asynchronously for diagnosis.
        let stdoutBytes = 0;
        for (let attempt = 0; attempt < 30; attempt++) {
            try {
                stdoutBytes = (await fs.stat(path.join(folder, 'parent-stdout.bin'))).size;
                break;
            } catch (error) {
                if (error.code !== 'ENOENT') throw error;
                if (name === 'journal-denied' || name === 'exit-without-response') break;
                await new Promise(resolve => setTimeout(resolve, 10));
            }
        }
        if (name === 'late') assert.ok(stdoutBytes > 0);
        if (name === 'journal-denied') assert.equal(stdoutBytes, 0);
        return { case: name, outcome, childExit: code, acceptedResponses: transport.responses.length,
                 journaledStdout: stdoutBytes > 0 };
    } finally {
        if (child.exitCode === null && child.signalCode === null) child.kill();
        await closed.catch(() => {});
    }
}

async function main(candidate, scratch, out) {
    const launcher = path.join(candidate, 'launcher');
    await pinned(path.join(candidate, 'review-subject.json'), subjectPin);
    const manifest = JSON.parse(await pinned(path.join(launcher, 'launcher-manifest.json'), manifestPin));
    assert.equal(manifest['original-parent-transport.cjs'], transportPin);
    const entry = path.join(launcher, 'original-parent-transport.cjs');
    await pinned(entry, transportPin);
    const { attachTransport } = require(entry);
    const cases = [];
    for (const [name, expected] of [
        ['fragmented', 'ACCEPTED'],
        ['exit-after-final-line', 'ACCEPTED'],
        ['exit-without-response', 'ORIGINAL_PARENT_EXIT'],
        ['late', 'ORIGINAL_PARENT_RESPONSE_TIMEOUT:STATUS'],
        ['oversized', 'RESPONSE_TOO_LARGE'],
        ['duplicate', 'UNSOLICITED_RESPONSE'],
        ['invalid-utf8', 'ERR_ENCODING_INVALID_ENCODED_DATA'],
        ['journal-denied', 'JOURNAL_DENIED'],
    ]) cases.push(await runCase(attachTransport, scratch, name, expected));
    const report = { schema: 'BKL051_F06_TRANSPORT_BOUNDARIES_V1', subjectPin, transportPin,
                     exercisedCommand: 'STATUS', syntheticChild: true, cases,
                     admissionRequested: false, pixInsightStarted: false };
    await fs.writeFile(out, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
}

main(...process.argv.slice(2)).catch(error => {
    console.error(error);
    process.exitCode = 1;
});
