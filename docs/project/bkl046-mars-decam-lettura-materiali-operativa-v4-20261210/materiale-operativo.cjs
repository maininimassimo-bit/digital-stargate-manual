'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const pin = bytes => createHash('sha256').update(bytes).digest('hex');
const OPERATION = 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const INSTALLED_WORK_ROOT = 'O:/BKL046-MARS-DECam-operazioni-v4';
const PIN = /^[a-f0-9]{64}$/;
const UUID = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const LIVE_FIELDS = ['operation', 'reservation', 'session', 'originalParentPid', 'originalParentFiletime',
    'currentSha256', 'r4ManifestSha256', 'activeSha256', 'originalSha256'];

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function sibling(relative, expected) {
    const source = path.resolve(__dirname, '..', relative);
    need(pin(fs.readFileSync(source)) === expected, 'DECAM_START_CODE_PIN');
    return require(source);
}

function bindPreparedStart({ chain, trustRoot, workRoot, scope, readLease }) {
    const { observePreparedStart } = sibling('BKL046-MARS-DECam-Firmatario-V3-20261209/materiale.cjs',
        '68780a2b4af14ba13adeb6bea409daab6a699807eea6a4771a53ff2d8b50c5f6');
    const { verifyChain } = sibling('BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs',
        '2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
    const { inspectObserverFiles } = sibling('BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs',
        '67e0be4ee00d2177abf680dd8229b5d0f0eb3354e5c9a999dae58e731aab75ce');
    const subject = verifyChain({ ...chain, installedObserverManifestSha256: pin(inspectObserverFiles(trustRoot)) });
    const { program } = subject;
    const target = Object.freeze({ ...scope });
    const location = path.resolve(workRoot);
    need(/^O:[\\/]/i.test(location) && target.operation === OPERATION &&
        UUID.test(target.reservation) && typeof target.request === 'string' &&
        /^[A-Za-z0-9_-]{1,128}$/.test(target.request) && typeof target.nonce === 'string' &&
        /^[a-f0-9]{32}$/.test(target.nonce) && target.descriptorSha256 === program.descriptorSha256 &&
        Number.isSafeInteger(target.originalParentPid) && target.originalParentPid > 0 &&
        Number.isSafeInteger(target.session) && target.session > 0 && typeof readLease === 'function',
    'DECAM_START_MATERIAL_SCOPE');

    function rootIdentity() {
        const info = fs.lstatSync(location, { bigint: true });
        need(info.isDirectory() && !info.isSymbolicLink() &&
            fs.realpathSync.native(location).toLowerCase() === location.toLowerCase(), 'DECAM_START_MATERIAL_ROOT');
        return [info.dev, info.ino, info.birthtimeNs].join(':');
    }

    const rootPin = rootIdentity();
    let baseline, failure = false;
    return () => {
        need(!failure, 'DECAM_START_MATERIAL_FENCED');
        try {
            const lease = readLease();
            need(['operation', 'reservation', 'session', 'originalParentPid'].every(key => lease[key] === target[key])
                && typeof lease.originalParentFiletime === 'string'
                && /^[1-9][0-9]{0,19}$/.test(lease.originalParentFiletime)
                && PIN.test(lease.activeSha256) && PIN.test(lease.originalSha256)
                && lease.currentSha256 === program.currentSha256 && lease.r4ManifestSha256 === program.r4ManifestSha256,
            'DECAM_START_MATERIAL_LEASE');
            baseline ??= Object.freeze(Object.fromEntries(LIVE_FIELDS.map(key => [key, lease[key]])));
            const leaseLive = () => {
                const current = readLease();
                return rootIdentity() === rootPin && LIVE_FIELDS.every(key => current[key] === baseline[key]);
            };
            const projection = { ...baseline, request: target.request, nonce: target.nonce };
            const readback = observePreparedStart({ root: location, scope: projection, program, leaseLive });
            const manifestPath = path.join(location, baseline.reservation, 'launch-binding.json');
            const fd = fs.openSync(manifestPath, 'r');
            try {
                const bytes = Buffer.alloc(65537);
                const size = fs.fstatSync(fd).size;
                need(size > 0 && size < bytes.length && fs.readSync(fd, bytes, 0, bytes.length, 0) === size,
                    'DECAM_START_MATERIAL_MANIFEST_SIZE');
                const raw = bytes.subarray(0, size);
                need(pin(raw) === readback.bindingSha256 &&
                    JSON.parse(raw).authority.parentFiletime === baseline.originalParentFiletime && leaseLive(),
                'DECAM_START_MATERIAL_PARENT_TIME');
            } finally {
                fs.closeSync(fd);
            }
            return readback;
        } catch (error) {
            failure = true;
            throw error;
        }
    };
}

module.exports = { bindPreparedStart, INSTALLED_WORK_ROOT, sibling };
