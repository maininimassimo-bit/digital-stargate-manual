'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const ROOT = path.dirname(__dirname);
const MAX = 393216;
const HASH = /^[a-f0-9]{64}$/;
const hash = data => createHash('sha256').update(data).digest('hex');

function need(ok, reason) {
    if (!ok) throw Error(reason);
}

function pinned(relative, pin) {
    const file = path.join(ROOT, relative);
    need(fs.realpathSync.native(file).toLowerCase() === file.toLowerCase() &&
        hash(fs.readFileSync(file)) === pin, 'DECAM_REVIEW_PREFLIGHT_DEPENDENCY');
    return require(file);
}

function decode(text, limit) {
    need(typeof text === 'string' && text.length <= Math.ceil(limit / 3) * 4, 'DECAM_REVIEW_PREFLIGHT_ENCODING');
    const bytes = Buffer.from(text, 'base64');
    need(bytes.length > 0 && bytes.length <= limit && bytes.toString('base64') === text,
        'DECAM_REVIEW_PREFLIGHT_ENCODING');
    return bytes;
}

function verifyScope(policyRaw, policySha256, indexSha256) {
    const policy = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(policyRaw));
    need(HASH.test(indexSha256) && hash(policyRaw) === policySha256 &&
        policy.fascicoloSha256 === indexSha256, 'DECAM_REVIEW_PREFLIGHT_INSTALLED_SCOPE');
}

function validateIssuance(request, prepared, authority, issueReviews) {
    const kinds = ['science', 'composition', 'release'];
    const inputs = request.inputs;
    need(inputs && typeof inputs === 'object' && !Array.isArray(inputs), 'DECAM_REVIEW_PREFLIGHT_INPUTS');
    let arb;
    if (request.role === 'rq') {
        need(Object.keys(inputs).length === 1 && inputs.arb && Object.keys(inputs.arb).length === kinds.length,
            'DECAM_REVIEW_PREFLIGHT_ARB_RECEIPTS');
        arb = Object.fromEntries(kinds.map(kind => [kind, decode(inputs.arb[kind], 16384)]));
    } else {
        need(request.role === 'arb' && Object.keys(inputs).length === 0, 'DECAM_REVIEW_PREFLIGHT_INPUTS');
    }
    // The production issuer verifies all prerequisite receipts before its first guard.
    // Stop at that guard after checking the exact administrative subject triplet.
    const validated = Error('Read-only issuance validation finished');
    const disabled = () => { throw Error('DECAM_REVIEW_PREFLIGHT_MUTATION'); };
    try {
        issueReviews(prepared, {role: request.role, arb, authority: {
            guard(envelope) {
                need(authority.guard(envelope) === true, 'DECAM_REVIEW_PREFLIGHT_APPROVAL_SUBJECTS');
                throw validated;
            },
            consume: disabled,
            sign: disabled,
        }});
    } catch (error) {
        if (error === validated) return;
        throw error;
    }
    throw Error('DECAM_REVIEW_PREFLIGHT_ISSUANCE_UNREACHED');
}

function main(raw) {
    need(raw.length > 0 && raw.length <= MAX, 'DECAM_REVIEW_PREFLIGHT_LENGTH');
    const state = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(raw));
    const requestRaw = decode(state.request, 262144);
    const request = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(requestRaw));
    const policyRaw = decode(state.policy, 4096);
    verifyScope(policyRaw, state.policySha256, state.indexSha256);
    const {installedPins} = pinned('BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs',
        'd98fb9f26a9a5292dc9b097f891a76e248879db40e1b514cbe63a40905b7b8e4');
    const {prepareCandidate, issueReviews} = pinned('BKL046-MARS-DECam-Emissione-Ricevute-R5-20261210/ricevute.cjs',
        'f6a7e9ed8b74420ec3f9550fc9247493b294b85ba7c38ad6d1b210f70dd03236');
    const {bind} = pinned('BKL046-MARS-DECam-Guardia-Verdetti-R5-20261210/guardia.cjs',
        'db0eb195feb7e0f60cdabd566e21309710567feb543b3a1d57599c68f8a9e13d');
    const prepared = prepareCandidate({pins: installedPins(), trustRaw: decode(request.trustRaw, 8192),
        compositionRaw: decode(request.compositionRaw, 65536), releaseRaw: decode(request.releaseRaw, 65536)});
    const review = decode(state.approval, 8192);
    const evidence = decode(state.verdict, 4096);
    const report = decode(state.report, 8192);
    const authority = bind({roleRoot: path.join(ROOT, 'roles', request.role), requestRaw,
        requestSha256: state.requestSha256, review, prepared, policyRaw, policySha256: state.policySha256,
        readApproval: () => review, readVerdict: () => evidence, readReport: () => report});
    validateIssuance(request, prepared, authority, issueReviews);
    return {requestSha256: state.requestSha256, approvalSha256: authority.authorizationSha256,
        indexSha256: state.indexSha256};
}

if (require.main === module) {
    try { console.log(JSON.stringify(main(fs.readFileSync(0)))); }
    catch (error) {
        console.error(/^DECAM_[A-Z0-9_]+$/.test(error.message) ? error.message : 'DECAM_REVIEW_PREFLIGHT_FAILED');
        process.exitCode = 13;
    }
}
module.exports = {verifyScope, validateIssuance};
