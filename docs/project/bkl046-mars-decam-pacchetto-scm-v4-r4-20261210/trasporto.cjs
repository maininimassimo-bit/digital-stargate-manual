'use strict';

const { spawn } = require('node:child_process');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { TextDecoder } = require('node:util');
const { makeSignerClient } = require('../BKL046-MARS-DECam-Cliente-Mandati-V4-20261210/cliente.cjs');

const PYTHON = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const PYTHON_SHA = 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const SOURCE_SHA = 'ea10922954197a9a50ebca24fa4b8427c5097cf690a5759c932bb96248ad7b88';
const FRAME_LIMIT = 16384;
const ACTIONS = ['START_NATIVE', 'CLOSE_NATURAL'];

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function digest(file) {
    return createHash('sha256').update(fs.readFileSync(file)).digest('hex');
}

function only(row, name) {
    return row !== null && typeof row === 'object' && Object.keys(row).length === 1 && Object.hasOwn(row, name);
}

async function parkTransport({ parent, nonce, fixture = false }) {
    need(fixture === true || fixture === false, 'DECAM_TRANSPORT_MODE');
    need(parent?.facts?.pid === process.pid, 'DECAM_TRANSPORT_PARENT');
    need(typeof nonce === 'string' && /^[a-f0-9]{32}$/.test(nonce), 'DECAM_TRANSPORT_NONCE');
    const source = path.join(__dirname, 'ponte.py');
    need(digest(source) === SOURCE_SHA && digest(PYTHON) === PYTHON_SHA, 'DECAM_TRANSPORT_PIN');
    const child = spawn(PYTHON, ['-I', '-S', '-B', source],
        { windowsHide: true, stdio: ['pipe', 'pipe', 'ignore'] });
    const decoder = new TextDecoder('utf-8', { fatal: true });
    let buffer = Buffer.alloc(0);
    let pending, failed, exchanging = false, binding = false, bound = false, phase = 0;
    const exited = new Promise(resolve => child.once('close', (code, signal) => {
        if (phase !== ACTIONS.length || code !== 0 || signal !== null) {
            fail(new Error('DECAM_TRANSPORT_BRIDGE_EXIT'), false);
        }
        resolve({ code, signal });
    }));

    function fail(error, stop = true) {
        failed ??= error;
        if (pending) {
            const reject = pending.reject;
            pending = undefined;
            reject(failed);
        }
        if (stop && child.exitCode === null && child.signalCode === null) child.kill();
    }

    child.on('error', fail);
    child.stdin.on('error', fail);
    child.stdout.on('error', fail);
    child.stdout.on('data', chunk => {
        if (failed) return;
        buffer = Buffer.concat([buffer, chunk]);
        const end = buffer.indexOf(10);
        if (buffer.length > FRAME_LIMIT || end >= 0 && end !== buffer.length - 1) {
            fail(new Error('DECAM_TRANSPORT_FRAME_BOUND'));
        } else if (end >= 0) {
            if (!pending) {
                fail(new Error('DECAM_TRANSPORT_UNSOLICITED'));
                return;
            }
            try {
                const row = JSON.parse(decoder.decode(buffer.subarray(0, end)));
                buffer = Buffer.alloc(0);
                const resolve = pending.resolve;
                pending = undefined;
                resolve(row);
            } catch (error) {
                fail(error);
            }
        }
    });

    async function turn(message, signal, milliseconds = 10000) {
        if (failed) throw failed;
        need(!pending && !signal?.aborted, 'DECAM_TRANSPORT_CANCELLED_OR_BUSY');
        const data = Buffer.from(JSON.stringify(message) + '\n');
        need(data.length <= FRAME_LIMIT, 'DECAM_TRANSPORT_FRAME_BOUND');
        const cancel = () => fail(new Error('DECAM_TRANSPORT_CANCELLED'));
        const timeout = setTimeout(() => fail(new Error('DECAM_TRANSPORT_DEADLINE')), milliseconds);
        try {
            return await new Promise((resolve, reject) => {
                pending = { resolve, reject };
                signal?.addEventListener('abort', cancel, { once: true });
                if (signal?.aborted) cancel();
                else child.stdin.write(data, error => { if (error) fail(error); });
            });
        } finally {
            clearTimeout(timeout);
            signal?.removeEventListener('abort', cancel);
        }
    }

    let bridge;
    try {
        const parked = await turn({ parent, nonce, fixture });
        const facts = parked?.bridge?.facts;
        need(Object.keys(parked).length === 2 && parked.status === 'PARKED' && facts?.pid === child.pid &&
            facts.session === parent.facts.session && /^[1-9][0-9]{0,19}$/.test(facts.creationFiletime) &&
            path.normalize(facts.exe).toLowerCase() === path.normalize(PYTHON).toLowerCase() &&
            parked.bridge.imageSha256 === PYTHON_SHA, 'DECAM_TRANSPORT_PARKED');
        bridge = Object.freeze({ facts: Object.freeze({ ...facts }), imageSha256: parked.bridge.imageSha256 });
    } catch (error) {
        fail(error);
        await exited;
        throw failed;
    }

    async function bindServer({ server, scmImagePathSha256 = null }, signal) {
        need(!binding && !bound && !failed, 'DECAM_TRANSPORT_SERVICE_ALREADY_BOUND');
        need(fixture ? scmImagePathSha256 === null : typeof scmImagePathSha256 === 'string'
            && /^[a-f0-9]{64}$/.test(scmImagePathSha256), 'DECAM_TRANSPORT_SERVICE_IMAGE_PIN');
        binding = true;
        try {
            const ready = await turn({ server, scmImagePathSha256 }, signal, 15000);
            need(Object.keys(ready).length === 3 && ready.status === 'READY' && ready.pid === bridge.facts.pid,
                'DECAM_TRANSPORT_READY');
            need(ready.server?.facts?.pid === (fixture ? server?.facts?.pid : server) &&
                ready.server.facts.session === (fixture ? bridge.facts.session : 0) &&
                ready.server.imageSha256 === PYTHON_SHA, 'DECAM_TRANSPORT_SERVER_IDENTITY');
            bound = true;
            return Object.freeze({ facts: Object.freeze({ ...ready.server.facts }),
                imageSha256: ready.server.imageSha256 });
        } catch (error) {
            fail(error);
            await exited;
            throw failed;
        }
    }

    async function exchange({ request, verifyReply, signal }) {
        if (failed) throw failed;
        try {
            need(bound && !exchanging && request.action === ACTIONS[phase] && typeof verifyReply === 'function',
                'DECAM_TRANSPORT_PHASE');
            exchanging = true;
            const received = await turn({ request }, signal);
            if (only(received, 'error') && received.error === 'DECAM_PIPE_READY_DEADLINE') {
                throw new Error(received.error);
            }
            need(only(received, 'packet') && typeof received.packet === 'string', 'DECAM_TRANSPORT_PACKET');
            const packet = Buffer.from(received.packet, 'base64');
            need(packet.length > 0 && packet.length <= 4096 && packet.toString('base64') === received.packet,
                'DECAM_TRANSPORT_PACKET');
            need(!signal?.aborted && verifyReply(packet) === true, 'DECAM_TRANSPORT_UNVERIFIED');
            const ack = await turn({ verified: true }, signal);
            need(only(ack, 'acknowledged') && ack.acknowledged === true && !signal?.aborted,
                'DECAM_TRANSPORT_ACKNOWLEDGEMENT');
            phase++;
            if (phase === ACTIONS.length) await close();
            return true;
        } catch (error) {
            fail(error);
            throw failed;
        } finally {
            exchanging = false;
        }
    }

    async function close() {
        if (phase !== ACTIONS.length) fail(new Error('DECAM_TRANSPORT_CLOSED'));
        child.stdin.end();
        const timeout = setTimeout(() => fail(new Error('DECAM_TRANSPORT_EXIT_TIMEOUT')), 5000);
        try {
            const result = await exited;
            if (failed || result.code !== 0 || result.signal !== null) {
                throw failed ?? new Error('DECAM_TRANSPORT_BRIDGE_EXIT');
            }
        } finally {
            clearTimeout(timeout);
        }
    }

    return Object.freeze({ pid: child.pid, bridge, bindServer, exchange, close });
}

async function openTransport({ server, parent, nonce, fixture = false, scmImagePathSha256 = null }) {
    const transport = await parkTransport({ parent, nonce, fixture });
    try {
        await transport.bindServer({ server, scmImagePathSha256 });
        return transport;
    } catch (error) {
        await transport.close().catch(() => {});
        throw error;
    }
}

function bindSessionSigner(transport, chain) {
    need(typeof transport?.exchange === 'function', 'DECAM_TRANSPORT_CONFIGURATION');
    return ({ scope, claim, readLease, live }) =>
        makeSignerClient({ chain, scope, claim, readLease, live, exchange: transport.exchange });
}

module.exports = { parkTransport, openTransport, bindSessionSigner };
