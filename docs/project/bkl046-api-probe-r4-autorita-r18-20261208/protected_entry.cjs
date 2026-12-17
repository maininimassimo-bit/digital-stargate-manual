'use strict';

const {createReviewVerifier} = require('./review_authority.cjs');
const {makeFrozenProbePackage} = require('./reviewed_probe_package.cjs');

// Replace only in the independently reviewed persistent entry installed with
// the production policy. Never derive it from a descriptor, review or request.
const PRODUCTION_POLICY_SHA256 = null;

function loadProtectedEntry(policyRaw) {
    return makeFrozenProbePackage(createReviewVerifier(policyRaw, PRODUCTION_POLICY_SHA256));
}

module.exports = {loadProtectedEntry};

