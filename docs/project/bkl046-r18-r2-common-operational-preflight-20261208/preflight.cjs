'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const base = 'O:\\';
const subjectRoot = path.join(base, 'BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208');
const reviewRoot = path.join(base, 'BKL046-API-probe-R4-Revisioni-Comune-R18-R2-20261208');
const assemblerRoot = path.join(base, 'BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208');
const installed = 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1';
const worker = 'C:\\Program Files\\DSG-MARS-v12-Signer\\worker.py';
const pins = {
    subject: 'accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478',
    arb: 'f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2',
    rq: '6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf',
    assembler: 'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6',
    entry: 'f55d58c1b882bf02a915113253f92b9108808218f9a7162c0d1972e99509a0ac',
    worker: '3a3d56efbd2fb2b5a02591efc2af7fb04c62a6afd1aed441eba40e79da0ad166'
};
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function exact(file, expected) {
    const bytes = fs.readFileSync(file);
    if (sha(bytes) !== expected.toLowerCase()) {
        throw Error('PIN_MISMATCH ' + file);
    }
    return bytes;
}

function readBack() {
    if (process.env.COMPUTERNAME?.toUpperCase() !== 'DSG-SHARED') throw Error('WRONG_HOST');
    const subject = JSON.parse(exact(path.join(subjectRoot, 'soggetto.json'), pins.subject));
    const {proposedManifestSha256: manifestPin, proposedCurrentSha256: currentPin} = subject;
    exact(path.join(subjectRoot, 'MANIFEST-R4.proposto.json'), manifestPin);
    exact(path.join(subjectRoot, 'CURRENT.proposto.json'), currentPin);
    for (const [file, pin] of Object.entries(subject.candidateSha256)) {
        exact(path.join(subjectRoot, file), pin);
    }
    for (const [file, pin] of Object.entries(subject.baselineSha256)) {
        exact(path.join(installed, file), pin);
    }
    const arb = JSON.parse(exact(path.join(reviewRoot, 'ARB-tecnica-r2.json'), pins.arb));
    const rq = JSON.parse(exact(path.join(reviewRoot, 'RQ-tecnica-r2.json'), pins.rq));
    for (const [record, role] of [[arb, 'ARB'], [rq, 'RQ']]) {
        if (record.role !== role || record.subjectSha256 !== pins.subject ||
            record.decision !== 'APPROVED_TECHNICAL' || record.signedReceipt !== false ||
            record.productionAuthorized !== false) throw Error('TECHNICAL_SCOPE_' + role);
    }
    if (rq.arbSha256 !== pins.arb) throw Error('TECHNICAL_RQ_ARB_LINK');

    const assembler = {exports: {}};
    const assemblerRaw = exact(path.join(assemblerRoot,'common_review.cjs'), pins.assembler);
    vm.runInNewContext(assemblerRaw.toString('utf8'), {
        module: assembler, Buffer, require(id) {
            if (id !== 'node:crypto') throw Error('ASSEMBLER_DEPENDENCY');
            return crypto;
        }
    });
    const entry = {exports: {}};
    const entryRaw = exact(path.join(assemblerRoot,'protected_entry.cjs'), pins.entry);
    vm.runInNewContext(entryRaw.toString('utf8'), {
        module: entry, require(id) {
            if (id !== './common_review.cjs') throw Error('ENTRY_DEPENDENCY');
            return assembler.exports;
        }
    });
    try {
        entry.exports.prepareCommonCandidate(Buffer.alloc(0), {});
        throw Error('PROTECTED_ENTRY_UNEXPECTEDLY_ACCEPTED');
    } catch (error) {
        if (error.message !== 'R4_COMMON_REVIEW_TRUST_ANCHOR_REQUIRED') throw error;
    }
    exact(worker, pins.worker);

    // Flat object in lexicographic key order, as required by the pinned assembler.
    const body = {
        decision: 'APPROVED',
        manifestSha256: manifestPin,
        protocol: 'DSG_R4_COMMON_SIGNED_REVIEW_V1',
        role: 'ARB',
        scope: 'DSG_PI_COMMON_COORDINATOR_R18_R2',
        subjectSha256: pins.subject,
        technicalReviewSha256: pins.arb
    };
    return {
        schema: 'BKL046_R18_R2_COMMON_OPERATIONAL_PREFLIGHT_V1',
        subjectSha256: pins.subject,
        proposedManifestSha256: manifestPin,
        installedBaselineFilesVerified: Object.keys(subject.baselineSha256).length,
        candidateFilesVerified: Object.keys(subject.candidateSha256).length,
        assemblerSha256: pins.assembler,
        entrySha256: pins.entry,
        installedCommissioningWorkerSha256: pins.worker,
        protectedEntryStatus: 'R4_COMMON_REVIEW_TRUST_ANCHOR_REQUIRED',
        arbDraft: body,
        arbDraftSha256: sha(Buffer.from(JSON.stringify(body))),
        arbDraftSigned: false,
        rqDraftIssued: false,
        rqRequiresExactSignedArb: true,
        deploymentAuthorized: false,
        registryAccessed: false,
        admissionRequested: false
    };
}

const report = readBack();
if (process.argv.length > 3 || (process.argv[2] && process.argv[2] !== 'arb-body')) {
    throw Error('USAGE preflight.cjs [arb-body]');
}
process.stdout.write(process.argv[2] ? JSON.stringify(report.arbDraft) : JSON.stringify(report,null,2)+'\n');