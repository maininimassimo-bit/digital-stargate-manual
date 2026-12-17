'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { createHash, randomBytes } = require('node:crypto');
const { createRequire } = require('node:module');
const { createInterface } = require('node:readline');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { openTransport, bindSessionSigner } = require('./trasporto.cjs');

const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const candidate = path.resolve(__dirname, '../BKL046-MARS-DECam-Cliente-Mandati-V4-20261210/collauda.cjs');
const bytes = fs.readFileSync(candidate);
assert.equal(createHash('sha256').update(bytes).digest('hex'),
    '232cdba9d186ab7841686613b9d3d78e88ffc44c01b82f059ee37dfe84c12337');
const edge = 'main().catch(error=>{console.error(error);process.exitCode=1;});';
assert.equal(bytes.toString('utf8').split(edge).length, 2);
const source = bytes.toString('utf8').replace(edge, 'module.exports={fixture,openAuthority,start,close,scope,program};');
const prepared = { exports: {} };
vm.runInThisContext('(function(module,require,__dirname,__filename){' + source + '\n})')(
    prepared, createRequire(candidate), path.dirname(candidate), candidate);
const { fixture, openAuthority, start, close, scope, program } = prepared.exports;
const sid = process.argv[2];
assert.match(sid, /^S-1-5-21-(\d+-){3}\d+$/);

async function exercise(mode) {
    const lease = { ...scope, currentSha256: program.currentSha256, r4ManifestSha256: program.r4ManifestSha256,
        activeSha256: '6'.repeat(64), originalSha256: '7'.repeat(64) };
    const { inputs, permit } = fixture(() => lease);
    const authority = openAuthority(inputs);
    const nonce = randomBytes(16).toString('hex');
    const server = spawn(python, ['-I', '-S', '-B', path.join(__dirname, 'fixture.py'), mode, nonce, sid],
        { windowsHide: true, stdio: ['pipe', 'pipe', 'inherit'] });
    server.stdin.on('error', () => {});
    const lines = createInterface({ input: server.stdout, crlfDelay: Infinity });
    const queue = lines[Symbol.asyncIterator]();
    const exited = new Promise((resolve, reject) => {
        server.once('close', (code, signal) => resolve({ code, signal }));
        server.once('error', reject);
    });
    const timeout = setTimeout(() => server.kill(), 24000);
    let transport;
    async function read() {
        const row = await queue.next();
        assert(!row.done);
        return JSON.parse(row.value);
    }

    try {
        const identity = await read();
        assert.equal(identity.server.facts.pid, server.pid);
        transport = await openTransport({ ...identity, nonce, fixture: true });
        const issue = bindSessionSigner(transport, inputs)({
            scope, claim: authority.acquire(), readLease: () => lease, live: () => true,
        });
        const acknowledgements = [];
        for (const request of [start, close]) {
            assert.deepEqual(await read(), { ready: request.action });
            let packet = permit(request, Date.now() + 10000);
            if (mode === 'altered_signature') {
                packet = Buffer.from(JSON.stringify({ ...JSON.parse(packet), signature: Buffer.alloc(64).toString('base64') }));
            }
            server.stdin.write(JSON.stringify({ bridgePid: transport.pid, request, packet: packet.toString('base64') }) + '\n');
            if (mode === 'healthy') {
                assert.deepEqual(await issue(request), packet);
                assert.deepEqual(await read(), { ack: true, peerMatched: true });
                acknowledgements.push(request.action);
            } else {
                const expected = mode === 'altered_signature' ? /DECAM_TRANSPORT_UNVERIFIED/ : /DECAM_TRANSPORT_BRIDGE_EXIT/;
                await assert.rejects(issue(request), expected);
                assert.deepEqual(await read(), { ack: false });
                await assert.rejects(issue(request), /DECAM_CLIENT_FENCED/);
                break;
            }
        }
        assert.deepEqual(await exited, { code: 0, signal: null });
        return { mode, acknowledgements };
    } finally {
        clearTimeout(timeout);
        lines.close();
        if (transport) await transport.close().catch(() => {});
        if (server.exitCode === null && server.signalCode === null) server.kill();
        await exited;
    }
}

async function main() {
    const checks = [];
    for (const mode of ['healthy', 'altered_signature', 'wrong_peer']) checks.push(await exercise(mode));
    console.log(JSON.stringify({ schema: 'BKL046_DECAM_V4_SESSION_TRANSPORT_FIXTURE_V1', checks,
        realNamedPipe: true, signerKeys: 'ephemeral', canonicalAdmissionRequested: false, pixInsightStarted: false }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
