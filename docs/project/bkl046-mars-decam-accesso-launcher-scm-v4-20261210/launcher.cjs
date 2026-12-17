'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { spawn, spawnSync } = require('node:child_process');
const OPERATOR = path.resolve(__dirname, '../BKL046-MARS-DECam-Custodia-Senza-Handle-20261209/operatore.cjs');
const HELPER = path.join(__dirname, 'accesso.py');
const OPERATOR_PIN = 'e313b4b0932d4c15e78e2cfbcc65a4fde64fc4c9e06e3c5e6ecce5d896f319f3';
const HELPER_PIN = 'b822b765b1f6da1b433a1cebd47b86e2c0805df2663c5df0e6eb0da4a3ec9648';

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function pin(file, expected) {
    need(crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex') === expected,
        'DECAM_LAUNCHER_ACCESS_DEPENDENCY');
}

function grant(python, request) {
    const result = spawnSync(python, ['-I', '-S', '-B', HELPER], {
        input: JSON.stringify(request), timeout: 5000, maxBuffer: 8192, windowsHide: true,
    });
    if (result.status !== 0 || result.error) {
        const label = result.stderr?.toString('ascii').match(/\bDECAM_PROCESS_ACL_[A-Z_]{1,60}\b/);
        throw Error(label ? label[0] : 'DECAM_LAUNCHER_ACCESS_HELPER');
    }
    return JSON.parse(result.stdout);
}

function runBoundWithAccess(options, spawnGuardian) {
    pin(OPERATOR, OPERATOR_PIN);
    pin(HELPER, HELPER_PIN);
    const { runBound, inspectInstalled, loadAdapter } = require(OPERATOR);
    const raw = inspectInstalled(options.python);
    let guardian, scientific, proof;
    const startOriginal = loadAdapter(raw, (...args) => {
        need(guardian === undefined, 'DECAM_LAUNCHER_ACCESS_GUARDIAN');
        guardian = spawnGuardian(...args);
        return guardian;
    });
    return runBound({
        ...options,
        startOriginal,
        spawnParent() {
            scientific = options.spawnParent();
            return scientific;
        },
        async collectBound(ack) {
            const result = await options.collectBound(ack);
            need(guardian?.exitCode === null && scientific?.exitCode === null &&
                guardian.pid === result.guardian_pid && scientific.pid === result.scope.originalParentPid &&
                ack.pid === scientific.pid && ack.callerPid === process.pid &&
                ack.creationFiletime === result.scope.originalParentFiletime, 'DECAM_LAUNCHER_ACCESS_SCOPE');
            proof = grant(options.python, { callerPid: process.pid, guardianPid: guardian.pid,
                parentPid: scientific.pid, parentFiletime: ack.creationFiletime });
            need(proof.accessMask === 0x101000 && proof.caller.pid === process.pid &&
                proof.guardian.pid === guardian.pid && proof.originalParent.pid === scientific.pid &&
                proof.originalParent.creationFiletime === ack.creationFiletime &&
                [proof.caller, proof.guardian, proof.originalParent].every(row => row.session === result.scope.session),
            'DECAM_LAUNCHER_ACCESS_READBACK');
            return result;
        },
        attachBound(child, collected, claim) {
            need(proof && child === scientific && child.exitCode === null && guardian.exitCode === null,
                'DECAM_LAUNCHER_ACCESS_UNPROVEN');
            return options.attachBound(child, collected, claim, Object.freeze(proof));
        },
    });
}

function runInstalledWithAccess(options) {
    return runBoundWithAccess(options, spawn);
}

module.exports = { runInstalledWithAccess, runBoundWithAccess };
