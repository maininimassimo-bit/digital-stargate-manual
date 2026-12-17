'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const vm = require('node:vm');
const { bindReviewedCustody } = require('./firmatario.cjs');

const prior = path.resolve(__dirname, '../BKL046-MARS-DECam-Cliente-Mandati-V4-20261210/collauda.cjs');
const raw = readFileSync(prior);
const digest = value => createHash('sha256').update(value).digest('hex');
assert.equal(digest(raw), '232cdba9d186ab7841686613b9d3d78e88ffc44c01b82f059ee37dfe84c12337');
const edge = 'main().catch(error=>{console.error(error);process.exitCode=1;});';
assert.equal(raw.toString('utf8').split(edge).length, 2);
const source = raw.toString('utf8').replace(edge, 'module.exports={fixture,start,scope,program};');
const loaded = { exports: {} };
vm.runInThisContext('(function(module,require,__dirname,__filename){' + source + '\n})')(
    loaded, createRequire(prior), path.dirname(prior), prior,
);
const { fixture, start, scope, program } = loaded.exports;

function exercise(kind, error, expectedClaims) {
    const lease = { ...scope, currentSha256: program.currentSha256, r4ManifestSha256: program.r4ManifestSha256,
        activeSha256: '6'.repeat(64), originalSha256: '7'.repeat(64) };
    const { inputs, sessionNonce } = fixture(() => lease);
    let active = kind !== 'serviceMissing', claims = 0, opens = 0, materialReads = 0;
    const issue = bindReviewedCustody({
        chain: inputs, root: path.dirname(path.dirname(prior)), checkService: () => active,
        openCustody() { opens++; throw Error('CUSTODY_SHOULD_STAY_CLOSED'); },
        readClaim: () => ({ operation: scope.operation, sessionNonce,
            enrollmentSha256: digest(inputs.enrollmentRaw), operatorGrantSha256: digest(inputs.ownerRaw),
            subjectSha256: inputs.subjectSha256 }),
        readReservation: () => lease, readLease: () => lease,
        readPreparedStart() {
            if (++materialReads === 2 && kind === 'serviceLost') active = false;
            return { reservation: scope.reservation, originalParentPid: scope.originalParentPid,
                entrySha256: start.entrySha256, bindingSha256: start.bindingSha256,
                librarySha256: program.librarySha256, timeBudgetSha256: program.timeBudgetSha256,
                profileContractSha256: program.profileContractSha256,
                profileFragmentSha256: program.profileFragmentSha256 };
        },
        readWindow() { throw Error('WINDOW_SHOULD_STAY_UNREAD'); },
        exchange() { throw Error('OBSERVER_SHOULD_STAY_UNUSED'); },
        actionStore: { claim(row) {
            claims++;
            return { sessionNonce: row.sessionNonce, recordSha256: '8'.repeat(64) };
        } },
    });
    const request = kind === 'wrongMaterial' ? { ...start, entrySha256: '0'.repeat(64) } : start;
    assert.throws(() => issue(request), error);
    assert.throws(() => issue(request), /DECAM_OPERATING_ISSUER_FENCED/);
    assert.equal(opens, 0);
    assert.equal(claims, expectedClaims);
    return { kind, opens, claims };
}

console.log(JSON.stringify({ schema: 'BKL046_DECAM_ISSUER_REFUSAL_BEFORE_CUSTODY_V1', checks: [
    exercise('serviceMissing', /DECAM_OPERATING_ISSUER_SERVICE/, 0),
    exercise('wrongMaterial', /DECAM_ISSUER_START_SCOPE/, 0),
    exercise('serviceLost', /DECAM_OPERATING_ISSUER_SERVICE/, 1),
] }, null, 2));
