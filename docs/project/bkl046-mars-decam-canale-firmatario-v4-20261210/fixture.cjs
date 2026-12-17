'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { run } = require('./worker.cjs');

run(api => {
    assert.equal(api.checkService(), true);
    const { privateKey, publicKey } = crypto.generateKeyPairSync('ed25519');
    return request => {
        assert.equal(api.readClaim().active, true);
        assert.equal(api.readLease().reservation, request.reservation);
        if (request.action === 'START_NATIVE') {
            assert.equal(api.readPreparedStart().binding, request.bindingSha256);
        } else {
            const window = api.readWindow(observed =>
                api.exchange({ pid: observed.pid }).toString('ascii') === 'observed');
            assert.equal(window.pid, request.pid);
        }

        assert.equal(api.actionStore.claim({ action: request.action }).consumed, true);
        if (api.trustObservation.status === 'REPEATED_CONSUME') {
            api.actionStore.claim({ action: request.action });
        }

        const body = { ...request };
        if (api.trustObservation.status === 'ALTERED_PERMIT') body.reservation = 'altered';
        const signed = Buffer.from(JSON.stringify(body));
        const signature = crypto.sign(null, signed, privateKey);
        assert.equal(crypto.verify(null, signed, publicKey, signature), true);
        return Buffer.from(JSON.stringify({ body, signature: signature.toString('base64') }));
    };
});
