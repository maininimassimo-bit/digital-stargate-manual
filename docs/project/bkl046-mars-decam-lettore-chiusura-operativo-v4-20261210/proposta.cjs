'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const OBSERVE = path.resolve(__dirname, '../BKL046-MARS-DECam-Terminale-Differenziale-20261209/osserva.cjs');
const OBSERVE_SHA = 'c8e952a3313affabb0fdcf5db05f41e2cf60efcc4eab9c6d89824aff86f21fba';

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function propose({ root, scope, start, captureImageSha256 }) {
    need(crypto.createHash('sha256').update(fs.readFileSync(OBSERVE)).digest('hex') === OBSERVE_SHA,
        'DECAM_CLOSE_PROPOSAL_READER');
    const { observeClose } = require(OBSERVE);
    // This process verifies files only. The Win32 proof is obtained by the signer.
    const observed = observeClose({
        root, scope, verifiedStart: { ...start, startPermitConsumed: true }, captureImageSha256,
        leaseStillLive: row => row === scope,
        verifyOriginal: row => row.originalParentPid === scope.originalParentPid
            && row.pid !== scope.originalParentPid && row.session === scope.session,
    });
    const { originalHandleVerified, startPermitConsumed, ...candidate } = observed;
    return candidate;
}

if (require.main === module) {
    try {
        const content = Buffer.alloc(12289);
        let length = 0;
        while (length < content.length) {
            const count = fs.readSync(0, content, length, content.length - length, null);
            if (!count) break;
            length += count;
        }
        need(length > 0 && length < content.length, 'DECAM_CLOSE_PROPOSAL_SIZE');
        const option = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(content.subarray(0, length)));
        process.stdout.write(JSON.stringify(propose(option)) + '\n');
    } catch (error) {
        const known = typeof error.message === 'string' && /^DECAM_[A-Z0-9_]{1,70}$/.test(error.message);
        fs.writeSync(2, (known ? error.message : 'DECAM_CLOSE_PROPOSAL_REFUSED') + '\n');
        process.exitCode = 13;
    }
}

module.exports = { propose };
