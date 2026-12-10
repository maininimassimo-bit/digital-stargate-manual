'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const OPERATION = 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const TRUST = 'fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const RUNTIME = 'df2aa14bf30e68b1524da194e25d57120dfcf64c78c818599b7f5a8c091d67e6';
const MANIFEST = 'e5b0d4a0a930acdf5722480a378fb788cd1aeed42e0e97250c12b06c0a15b477';
const PARENT = '3b84a09a9a67dff97636934824b3b867f30a547b6fdd03e02e6688b075c63d8e';
const PARENT_ARCHIVE = '85a11495ccd3786afb3c33d01ad3270541d245e1bac122d392f846b2cb60fc7a';
const AUTH = '2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0';
const OBSERVER = 'e55d4df8523d928f4f7f52814731fe1f135a898bc7386066c217dd1aa5af683a';
const SESSION = 'c1b0af5f564e94359a95ece269ea2f50e59800e2b6e24f9bec0c7f10c96bb1a5';
const FIELDS = ['activeSha256', 'acquisitionSha256', 'dispatcherSha256', 'enrollmentSha256', 'expiresAtMs', 'handoffSha256', 'host',
    'launcherManifestSha256', 'launcherArchiveSha256',
    'manifestSha256', 'notBeforeMs', 'observerManifestSha256', 'operation', 'ownerCommentId',
    'reservation', 'runtimeSha256', 'schema', 'sessionManifestSha256', 'sessionNonce', 'subjectSha256'];
const HASH = /^[a-f0-9]{64}$/;
const UUID = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');

function need(value, reason) {
    if (!value) throw new Error(reason);
}

function exactly(row, fields) {
    return row && Object.getPrototypeOf(row) === Object.prototype
        && Object.keys(row).sort().join(',') === fields.slice().sort().join(',');
}

function canonical(row) {
    if (Array.isArray(row)) return '[' + row.map(canonical).join(',') + ']';
    if (row && typeof row === 'object') {
        return '{' + Object.keys(row).sort().map(key => JSON.stringify(key) + ':' + canonical(row[key])).join(',') + '}';
    }
    return JSON.stringify(row);
}

function bytes(row, max) {
    need(typeof row === 'string', 'DECAM_SCM_JOB_BASE64');
    const raw = Buffer.from(row, 'base64');
    need(raw.length > 0 && raw.length <= max && raw.toString('base64') === row, 'DECAM_SCM_JOB_BASE64');
    return raw;
}

function pinned(root, relative, expected) {
    const file = path.resolve(root, relative);
    need(hash(fs.readFileSync(file)) === expected, 'DECAM_SCM_JOB_MODULE');
    return require(file);
}

function verifyJob({ chain, job, trustObservation, installedRoot, installedDispatcherSha256 }, trustPin) {
    const { verifyChain } = pinned(installedRoot,
        'BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs', AUTH);
    const { inspectObserverFiles } = pinned(installedRoot,
        'BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs', OBSERVER);
    need(chain.trustSha256 === trustPin && trustObservation?.status === 'ATTESTED' &&
        trustObservation.schema === 'BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1' &&
        trustObservation.trustSha256 === trustPin && trustObservation.localAndPublishedTrustMatch === true &&
        trustObservation.selfProofsVerified === 5 && trustObservation.repositoryId === 1299488083 &&
        trustObservation.pullId === 5592595238 && trustObservation.ownerComment?.authorId === 304545711 &&
        Number.isSafeInteger(trustObservation.ownerComment.id) && trustObservation.ownerComment.id > 0,
    'DECAM_SCM_JOB_ATTESTATION');
    const observerManifestSha256 = hash(inspectObserverFiles(installedRoot));
    const converted = { ...chain, installedObserverManifestSha256: observerManifestSha256 };
    for (const key of ['trustRaw', 'subjectRaw', 'arbRaw', 'rqRaw', 'enrollmentRaw', 'ownerRaw']) {
        converted[key] = bytes(chain[key], 16384);
    }
    const reviewed = verifyChain(converted);
    const raw = bytes(job, 8192);
    const signed = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(raw));
    need(exactly(signed, ['body', 'signature']) && exactly(signed.body, FIELDS) &&
        raw.equals(Buffer.from(canonical(signed))), 'DECAM_SCM_JOB_FORMAT');
    const { body, signature } = signed;
    const sig = bytes(signature, 64);
    need(sig.length === 64 && crypto.verify(null, Buffer.from(canonical(body)), reviewed.keys.deployment, sig),
        'DECAM_SCM_JOB_SIGNATURE');
    need(body.schema === 'BKL046_DECAM_SCM_JOB_V2' && body.host === 'DSG-SHARED' && body.operation === OPERATION &&
        typeof installedDispatcherSha256 === 'string' && HASH.test(installedDispatcherSha256) &&
        body.dispatcherSha256 === installedDispatcherSha256 && body.sessionManifestSha256 === SESSION &&
        body.runtimeSha256 === RUNTIME && body.manifestSha256 === MANIFEST && body.launcherManifestSha256 === PARENT &&
        body.launcherArchiveSha256 === PARENT_ARCHIVE && reviewed.program.launcherSha256 === PARENT &&
        body.observerManifestSha256 === observerManifestSha256 && body.subjectSha256 === reviewed.subjectSha256 &&
        body.enrollmentSha256 === reviewed.enrollmentSha256 && body.sessionNonce === reviewed.enrollment.sessionNonce &&
        body.ownerCommentId === trustObservation.ownerComment.id && UUID.test(body.reservation) &&
        [body.activeSha256, body.acquisitionSha256, body.handoffSha256].every(
            value => typeof value === 'string' && HASH.test(value)),
    'DECAM_SCM_JOB_SCOPE');
    const now = Date.now();
    const authorityExpiresAtMs = Math.min(reviewed.owner.expiresAtMs, reviewed.enrollment.expiresAtMs);
    need([reviewed.owner.notBeforeMs, reviewed.owner.expiresAtMs, reviewed.enrollment.notBeforeMs,
        reviewed.enrollment.expiresAtMs].every(Number.isSafeInteger) &&
        reviewed.enrollment.notBeforeMs <= reviewed.owner.notBeforeMs &&
        body.expiresAtMs <= authorityExpiresAtMs && body.expiresAtMs - body.notBeforeMs <= 60000,
        'DECAM_SCM_JOB_DISPATCH_WINDOW');
    need(Number.isSafeInteger(body.notBeforeMs) && Number.isSafeInteger(body.expiresAtMs) &&
        body.notBeforeMs >= reviewed.owner.notBeforeMs && body.expiresAtMs <= reviewed.owner.expiresAtMs &&
        body.notBeforeMs <= now && now < body.expiresAtMs, 'DECAM_SCM_JOB_EXPIRED');
    return Object.freeze({ ...body, jobSha256: hash(raw), authorityExpiresAtMs,
        originalOwnerGrantSha256: reviewed.operatorGrantSha256 });
}

if (require.main === module) {
    try {
        const content = Buffer.alloc(98305);
        let length = 0;
        while (length < content.length) {
            const count = fs.readSync(0, content, length, content.length - length, null);
            if (!count) break;
            length += count;
        }
        need(length > 0 && length < content.length, 'DECAM_SCM_JOB_SIZE');
        const request = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(content.subarray(0, length)));
        process.stdout.write(JSON.stringify(verifyJob(request, TRUST)) + '\n');
    } catch (error) {
        const label = typeof error.message === 'string' && /^(?:DECAM|MARS_AUTH)_[A-Z0-9_]{1,70}$/.test(error.message);
        fs.writeSync(2, (label ? error.message : 'DECAM_SCM_JOB_REFUSED') + '\n');
        process.exitCode = 13;
    }
}

module.exports = { verifyJob };
