'use strict';

const crypto=require('node:crypto');
const {createReviewVerifier}=require('./review_authority.cjs');
const {createCoordinatorAuthority}=require('./coordinator_authority.cjs');
const {makeFrozenProbePackage}=require('./reviewed_probe_package.cjs');

const SHA=/^[a-f0-9]{64}$/;
function need(valid,reason) {
    if(!valid) throw Error('API_PROBE_R18_PERSISTENT_'+reason);
}
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function composePinnedLauncher(host,policyRaw,compiledPolicyPin,reviewPolicyRaw) {
    need(typeof compiledPolicyPin==='string'&&SHA.test(compiledPolicyPin),'PROTECTED_POLICY_UNATTESTED');
    need(Buffer.isBuffer(policyRaw)&&policyRaw.length>0&&policyRaw.length<=16384&&
         hash(policyRaw)===compiledPolicyPin,'PROTECTED_POLICY_BYTES');
    const policy=JSON.parse(policyRaw.toString('utf8'));
    need(policy&&Object.keys(policy).sort().join(',')==='coordination,machine,protocol,reviewPolicySha256'&&
         policy.protocol==='DSG_BKL051_R18_PERSISTENT_POLICY_V1'&&policy.machine==='DSG-SHARED'&&
         typeof process.env.COMPUTERNAME==='string'&&process.env.COMPUTERNAME.toUpperCase()===policy.machine&&
         typeof policy.reviewPolicySha256==='string'&&SHA.test(policy.reviewPolicySha256),'POLICY_SCOPE');
    const verifyReviews=createReviewVerifier(reviewPolicyRaw,policy.reviewPolicySha256);
    const coordination=createCoordinatorAuthority(host,policy.coordination);
    const ReviewedPackage=makeFrozenProbePackage(verifyReviews,coordination);
    const retained=new Map();

    function install(descriptorPin,reviewPins) {
        const packageInstance=new ReviewedPackage(host,descriptorPin,reviewPins);
        const operation=packageInstance.descriptor.scope.operationRef;
        need(!retained.has(operation),'OPERATION_ONCE');
        // Keep the candidate before constructing root or publication owners.
        const holder={packageInstance,root:null,publication:null};
        retained.set(operation,holder);
        holder.root=packageInstance.loadRoot();
        function bindPublication() {
            const root=holder.root, response=root.lastResponse;
            root.check();
            need(holder.publication===null&&response&&response===root.channel?.lastResponse&&
                 response.command==='prepare'&&response.result?.state==='PREPARED','ORIGINAL_PREPARE_REQUIRED_FOR_PUBLICATION');
            holder.publication=packageInstance.loadPublication(root);
            return holder.publication;
        }
        return Object.freeze({root:holder.root,bindPublication,
            observeArchivedRelease:reservation=>packageInstance.observeArchivedRelease(reservation)});
    }

    return Object.freeze({install});
}

module.exports={composePinnedLauncher};
