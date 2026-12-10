'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { TextDecoder } = require('node:util');
const ISSUER = path.resolve(__dirname, '../BKL046-MARS-DECam-Firmatario-Operativo-V4-20261210/firmatario.cjs');
const ISSUER_SHA = '0c3b09d95849ea7204b230b1c954c72432e4cd9011e722881b05952a64dc6cda';

const MAX = 65536;
const ACTIONS = ['START_NATIVE', 'CLOSE_NATURAL'];
const BUFFERS = ['trustRaw', 'subjectRaw', 'arbRaw', 'rqRaw', 'enrollmentRaw', 'ownerRaw'];

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function exact(value, fields) {
    return value !== null && typeof value === 'object'
        && Object.keys(value).sort().join(',') === fields.slice().sort().join(',');
}

function base64(text, limit) {
    need(typeof text === 'string', 'DECAM_WORKER_BYTES');
    const data = Buffer.from(text, 'base64');
    need(data.length > 0 && data.length <= limit && data.toString('base64') === text,
        'DECAM_WORKER_BYTES');
    return data;
}

function stdio() {
    let pending = Buffer.alloc(0);
    const chunk = Buffer.alloc(4096);
    const decoder = new TextDecoder('utf-8', { fatal: true });
    function receive() {
        let delimiter;
        while ((delimiter = pending.indexOf(10)) < 0) {
            const count = fs.readSync(0, chunk, 0, chunk.length, null);
            need(count > 0, 'DECAM_WORKER_EOF');
            pending = Buffer.concat([pending, chunk.subarray(0, count)]);
            need(pending.length <= MAX, 'DECAM_WORKER_FRAME_BOUND');
        }
        const row = JSON.parse(decoder.decode(pending.subarray(0, delimiter)));
        pending = pending.subarray(delimiter + 1);
        return row;
    }

    function send(value) {
        const raw = Buffer.from(JSON.stringify(value) + '\n');
        need(raw.length <= MAX, 'DECAM_WORKER_FRAME_BOUND');
        let offset = 0;
        while (offset < raw.length) {
            const written = fs.writeSync(1, raw, offset, raw.length - offset);
            need(written > 0, 'DECAM_WORKER_WRITE');
            offset += written;
        }
    }
    return { receive, send };
}

function run(bind) {
    const { send, receive } = stdio();
    const configuration = receive();
    need(exact(configuration, ['kind', 'chain', 'root', 'trustObservation']) &&
        configuration.kind === 'configure' && path.isAbsolute(configuration.root), 'DECAM_WORKER_CONFIGURE');
    const chain = { ...configuration.chain };
    for (const key of BUFFERS) chain[key] = base64(chain[key], 16384);
    let phase = 0, step = 0;
    const lookup = (verb, data = null) => {
        const turn = ++step;
        send({ kind: 'lookup', phase, step: turn, verb, data });
        const response = receive();
        need(exact(response, ['kind', 'phase', 'step', 'value']) && response.kind === 'value'
            && response.phase === phase && response.step === turn, 'DECAM_WORKER_CORRELATION');
        return response.value;
    };

    const issue = bind({
        chain, root: configuration.root, trustObservation: configuration.trustObservation,
        checkService: () => lookup('service') === true,
        readClaim: () => lookup('claim'),
        readReservation: () => lookup('lease'),
        readLease: () => lookup('lease'),
        readPreparedStart: () => lookup('startMaterial'),
        readWindow(verify) {
            const window = lookup('window');
            need(verify(window) === true, 'DECAM_WORKER_WINDOW_VERIFY');
            return window;
        },
        exchange: challenge => base64(lookup('windowChallenge', challenge), 16384),
        actionStore: { claim: value => lookup('consume', value) },
    });
    need(typeof issue === 'function', 'DECAM_WORKER_ISSUER');
    send({ kind: 'ready' });
    for (const action of ACTIONS) {
        phase++;
        step = 0;
        const message = receive();
        need(exact(message, ['kind', 'phase', 'request']) && message.kind === 'issue'
            && message.phase === phase && message.request.action === action, 'DECAM_WORKER_PHASE');
        const permit = issue(message.request);
        need(Buffer.isBuffer(permit) && permit.length > 0 && permit.length <= 4096, 'DECAM_WORKER_PERMIT');
        send({ kind: 'permit', phase, packet: permit.toString('base64'),
            sha256: createHash('sha256').update(permit).digest('hex') });
    }
}

if (require.main === module) {
    try {
        need(createHash('sha256').update(fs.readFileSync(ISSUER)).digest('hex') === ISSUER_SHA,
            'DECAM_WORKER_ISSUER_PIN');
        run(require(ISSUER).bindOperatingIssuer);
    }
    catch (error) {
        const known = typeof error.message === 'string' && /^DECAM_[A-Z0-9_]{1,70}$/.test(error.message);
        fs.writeSync(2, (known ? error.message : 'DECAM_WORKER_REFUSED') + '\n');
        process.exitCode = 1;
    }
}
module.exports = { run };
