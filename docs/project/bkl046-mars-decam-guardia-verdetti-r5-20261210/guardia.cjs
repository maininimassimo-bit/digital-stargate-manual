'use strict';
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const hash = raw => createHash('sha256').update(raw).digest('hex');
const HASH = /^[a-f0-9]{64}$/;
const kinds = ['science', 'composition', 'release'];

function need(ok, reason) {
    if (!ok) throw Error(reason);
}

function pinned(relative, pin) {
    const file = path.join(path.dirname(__dirname), relative);
    need(fs.realpathSync.native(file).toLowerCase() === file.toLowerCase() &&
        hash(fs.readFileSync(file)) === pin, 'DECAM_REVIEW_GATE_DEPENDENCY');
    return require(file);
}

const {verifier} = pinned('BKL046-MARS-DECam-Prova-Verdetti-R5-20261210/verdetto.cjs',
    'd9498649e883a8b0117d9a480712e8a057c37e42f2790f324c39a2de72e0b410');
const {bindRegister} = pinned('BKL046-MARS-DECam-Dispatch-Ricevute-R5-20261210/registro.cjs',
    'e2d0d045613d2de38e65b501d6468aba82c28a5c29c61f9c300b5b49fef7d220');

function priorArb(receipts) {
    need(receipts && Object.keys(receipts).length === kinds.length, 'DECAM_REVIEW_GATE_ARB_SET');
    const pins = kinds.map(kind => {
        const encoded = receipts[kind];
        need(typeof encoded === 'string' && encoded.length <= 21848, 'DECAM_REVIEW_GATE_ARB_SET');
        const raw = Buffer.from(encoded, 'base64');
        need(0 < raw.length && raw.length <= 16384 && raw.toString('base64') === encoded,
            'DECAM_REVIEW_GATE_ARB_SET');
        return [kind, hash(raw)];
    });
    return hash(Buffer.from(JSON.stringify(pins)));
}

function bind({roleRoot, requestRaw, requestSha256, review, prepared, policyRaw, policySha256,
    readApproval, readVerdict, readReport, clock = Date.now}) {
    need(Buffer.isBuffer(requestRaw) && 0 < requestRaw.length && requestRaw.length <= 262144 &&
        typeof requestSha256 === 'string' && HASH.test(requestSha256) && hash(requestRaw) === requestSha256,
        'DECAM_REVIEW_GATE_REQUEST_PIN');
    const request = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(requestRaw));
    need(['arb', 'rq'].includes(request.role) && request.operation === 'review' &&
        Buffer.isBuffer(review) && typeof readVerdict === 'function' &&
        typeof readReport === 'function' && typeof readApproval === 'function', 'DECAM_REVIEW_GATE_SCOPE');
    const scope = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(review));
    const priorArbSha256 = request.role === 'rq' ? priorArb(request.inputs.arb) : null;
    const expectedSubjects = Object.fromEntries(kinds.map(kind => [kind, hash(prepared.subjects[kind])]));
    const check = verifier(policyRaw, policySha256);

    function current() {
        const verdict = readVerdict();
        need(Buffer.isBuffer(verdict) && hash(verdict) === scope.evidenceSha256, 'DECAM_REVIEW_GATE_EVIDENCE');
        const result = check(verdict, {role: request.role, requestSha256, expectedSubjects, priorArbSha256,
            reportRaw: readReport(), now: clock()});
        need(Number.isSafeInteger(scope.expiresAtMs) && scope.expiresAtMs <= result.expiresAtMs,
            'DECAM_REVIEW_GATE_APPROVAL_TIME');
        return readApproval();
    }

    return bindRegister({root: path.join(roleRoot, 'consumed'), role: request.role, operation: request.operation,
        requestSha256, review, readReview: current, clock});
}

module.exports = {bind, priorArb};
