'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const vm = require('node:vm');

const predecessor = path.resolve(__dirname, '../BKL046-MARS-DECam-Trasporto-Sessione-V4-20261210/collauda.cjs');
const transport = path.resolve(__dirname, '../BKL046-MARS-DECam-Legame-SCM-V4-20261210/trasporto.cjs');
const fixture = path.join(__dirname, 'fixture.py');
const pins = new Map([
    [predecessor, '0f6191a17c7af6c438875b1ae884f6567fdc1b9d3e2d27cd433aca6e86b7547b'],
    [transport, '077ddefb073964b5c210aa424d421ab9cede0f4d973b987aeecd446791c182ba'],
    [fixture, '1de17e558c77392dc1da6f17834005380a66d03791f2f4316addb1b1eb3ae6da'],
]);
for (const [file, pin] of pins) {
    assert.equal(createHash('sha256').update(readFileSync(file)).digest('hex'), pin);
}
let source = readFileSync(predecessor, 'utf8').replace(/\r\n/g, '\n');

function inject(edge, replacement) {
    assert.equal(source.split(edge).length, 2, 'Pinned transport fixture boundary differs');
    source = source.replace(edge, replacement);
}

inject("require('./trasporto.cjs')", "candidateTransport");
inject("path.join(__dirname, 'fixture.py')", "brokerFixture");
inject('        transport = await openTransport({ ...identity, nonce, fixture: true });', `        transport = await openTransport({ ...identity, nonce, fixture: true });
        const brokerScope = { ...scope, slot: program.slot, currentSha256: lease.currentSha256,
            r4ManifestSha256: lease.r4ManifestSha256 };
        server.stdin.write(JSON.stringify({bridgePid: transport.pid, scope: brokerScope, lease}) + '\\n');`);
inject('                assert.deepEqual(await read(), { ack: false });', `                const refusal = await read();
                assert.equal(refusal.ack, false);
                if (mode === 'lease_drift') assert.equal(refusal.reason, 'DECAM_BROKER_CONTINUITY');`);
inject("['healthy', 'altered_signature', 'wrong_peer']", "['healthy', 'altered_signature', 'wrong_peer', 'lease_drift']");
inject("BKL046_DECAM_V4_SESSION_TRANSPORT_FIXTURE_V1", "BKL046_DECAM_V4_BROKER_PIPE_FIXTURE_V1");

vm.runInThisContext('(function(require,__dirname,candidateTransport,brokerFixture){' + source + '\n})')(
    createRequire(predecessor), path.dirname(predecessor), require(transport), fixture,
);
