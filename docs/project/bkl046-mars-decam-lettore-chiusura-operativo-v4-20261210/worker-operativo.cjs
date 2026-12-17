'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const SOURCE = path.resolve(__dirname, '../BKL046-MARS-DECam-Lettura-Materiali-Operativa-V4-20261210/materiale-operativo.cjs');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const EXPECTED = 'c3db153b64c467c68b6c9c9276e52f533e9a57a697a9bce8b30ff2b4304431cf';

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function verifiedCloseProposal(readWindow, verify) {
    let accepted;
    const proposed = readWindow(ticket => {
        need(accepted === undefined && !Object.hasOwn(ticket, 'originalHandleVerified') &&
            !Object.hasOwn(ticket, 'startPermitConsumed'), 'DECAM_CLOSE_WORKER_EXTERNAL_PROOF');
        if (verify(ticket) === true) {
            accepted = ticket;
            return true;
        }
        return false;
    });
    need(accepted !== undefined && accepted === proposed, 'DECAM_CLOSE_WORKER_PROOF_NOT_RETAINED');
    return Object.freeze({ ...proposed, originalHandleVerified: true, startPermitConsumed: true });
}

function runOperatingWorker() {
    need(hash(fs.readFileSync(SOURCE)) === EXPECTED, 'DECAM_START_WRAPPER_PIN');
    const { sibling, bindPreparedStart, INSTALLED_WORK_ROOT } = require(SOURCE);
    const { run } = sibling('BKL046-MARS-DECam-Canale-Firmatario-V4-20261210/worker.cjs',
        'cd4ba860b87440217d0fd441c5eb7013145b72eebf95091b64dd3cd1b0f67423');
    const { bindOperatingIssuer } = sibling('BKL046-MARS-DECam-Firmatario-Operativo-V4-20261210/firmatario.cjs',
        '0c3b09d95849ea7204b230b1c954c72432e4cd9011e722881b05952a64dc6cda');
    run(({ chain: { preparedScope, ...chain }, readPreparedStart: omitted, readWindow, ...options }) => {
        need(preparedScope && Object.getPrototypeOf(preparedScope) === Object.prototype &&
            Object.keys(preparedScope).sort().join(',') ===
            'descriptorSha256,nonce,operation,originalParentPid,request,reservation,session',
        'DECAM_START_WRAPPER_SCOPE');
        let observe;
        return bindOperatingIssuer({
            ...options, chain,
            readWindow: verify => verifiedCloseProposal(readWindow, verify),
            readPreparedStart() {
                observe ??= bindPreparedStart({ chain, trustRoot: options.root, workRoot: INSTALLED_WORK_ROOT,
                    scope: preparedScope, readLease: options.readLease });
                return observe();
            },
        });
    });
}

if (require.main === module) {
    try { runOperatingWorker(); }
    catch (error) {
        const label = typeof error.message === 'string' && /^DECAM_[A-Z0-9_]{1,70}$/.test(error.message);
        fs.writeSync(2, (label ? error.message : 'DECAM_START_WORKER_REFUSED') + '\n');
        process.exitCode = 1;
    }
}
module.exports = { verifiedCloseProposal };
