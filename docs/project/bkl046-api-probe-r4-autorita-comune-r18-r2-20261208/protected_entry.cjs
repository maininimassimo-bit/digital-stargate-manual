'use strict';

const {createCommonReviewAssembler}=require('./common_review.cjs');

// Compiled into a protected entry only after a trusted attestation for this scope.
const COMMON_REVIEW_POLICY_SHA256=null;

function prepareCommonCandidate(policyRaw,reviewedInput) {
    return createCommonReviewAssembler(policyRaw,COMMON_REVIEW_POLICY_SHA256)(reviewedInput);
}

module.exports={prepareCommonCandidate};
