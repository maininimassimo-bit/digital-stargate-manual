'use strict';

const {composePinnedLauncher}=require('./persistent_launcher.cjs');

// Independently attest and compile this value into the deployed entry.
// Neither the operation nor a supplied review may select this trust anchor.
const PRODUCTION_POLICY_SHA256=null;
let persistent=null;

function loadProtectedLauncher(host,policyRaw,reviewPolicyRaw) {
    if(persistent!==null) throw Error('API_PROBE_R18_PERSISTENT_ALREADY_INITIALIZED');
    persistent=composePinnedLauncher(host,policyRaw,PRODUCTION_POLICY_SHA256,reviewPolicyRaw);
    return persistent;
}
module.exports={loadProtectedLauncher};
