const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const {verifyDeployment} = require(process.argv[2]);

const operation = "BKL046_G191B2B_9661_DSG_SHARED_001";
const subjectSha256 = "deac26f8f2921b62504630b7f3a3a76e5b0ab2b8fa8c50d5b0667ba35a3c219e";
const reviewArchiveSha256 = "b13b327929d0800384c7dd6269368ad107840c032c865befe96b0e7042f12104";
const inputManifestSha256 = "5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19";
const actual = {host:"DSG-SHARED",session:1,bootId:24,subjectSha256,reviewArchiveSha256,inputManifestSha256,
    launcherSha256:"1".repeat(64),pixInsightSha256:"2".repeat(64),coordinatorSha256:"3".repeat(64),
    nodeSha256:"4".repeat(64),pythonSha256:"5".repeat(64)};
const now = 1796300000000;
const bytes = value => Buffer.from(JSON.stringify(value));
const digest = value => crypto.createHash("sha256").update(value).digest("hex");
const keys = Object.fromEntries(["arb","rq","supervisor"].map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
const publicKey = role => keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64");

function inputs({reuseKey=false,patchARB={},patchRQ={},patchDeployment={},rqSigner="rq"}={}) {
    const trustBytes=bytes({schema:"BKL046_G191B2B_DEPLOYMENT_TRUST_V1",operation,subjectSha256,
        arbPublic:publicKey("arb"),rqPublic:publicKey(reuseKey?"arb":"rq"),supervisorPublic:publicKey("supervisor")});
    const trustSha256=digest(trustBytes);
    const common={schema:"BKL046_G191B2B_REVIEW_V1",decision:"APPROVED",operation,subjectSha256,
        launcherSha256:actual.launcherSha256,trustSha256,reviewArchiveSha256,inputManifestSha256};
    function signed(value, role) {
        return bytes({body:value,signature:crypto.sign(null,bytes(value),keys[role].privateKey).toString("base64")});
    }
    const arbBytes=signed({...common,role:"ARB",arbSha256:null,...patchARB},"arb");
    const arbSha256=digest(arbBytes);
    const rqBytes=signed({...common,role:"RQ",arbSha256,...patchRQ},rqSigner);
    const descriptorBytes=bytes({schema:"BKL046_G191B2B_DEPLOYMENT_V1",operation,...actual,
        startsMs:now-1000,expiresMs:now+1000,trustSha256,arbSha256,rqSha256:digest(rqBytes),...patchDeployment});
    return {descriptorBytes,anchor:digest(descriptorBytes),trustBytes,arbBytes,rqBytes,actual,now};
}

const ok=verifyDeployment(inputs());
assert.equal(ok.reviewArchiveSha256,reviewArchiveSha256);
assert.equal(ok.inputManifestSha256,inputManifestSha256);
assert.equal(ok.supervisorPublic,publicKey("supervisor"));
const rejects = [
    ["wrongAnchor", {...inputs(),anchor:"6".repeat(64)}, /DEPLOY_ANCHOR/],
    ["otherBoot", {...inputs(),actual:{...actual,bootId:25}}, /DEPLOY_RUNTIME/],
    ["otherRuntime", {...inputs(),actual:{...actual,nodeSha256:"0".repeat(64)}}, /DEPLOY_RUNTIME/],
    ["expired", {...inputs(),now:now+1000}, /DEPLOY_TIME/],
    ["sharedReviewerKey", inputs({reuseKey:true}), /ROLE_SEPARATION/],
    ["rqNotBoundToArb", inputs({patchRQ:{arbSha256:"6".repeat(64)}}), /REVIEW_SCOPE/],
    ["wrongRQSinger", inputs({rqSigner:"arb"}), /REVIEW_SIGNATURE/],
    ["reviewOtherBundle", inputs({patchARB:{reviewArchiveSha256:"6".repeat(64)}}), /REVIEW_SCOPE/],
    ["reviewOtherFixture", inputs({patchRQ:{inputManifestSha256:"6".repeat(64)}}), /REVIEW_SCOPE/],
    ["runtimeOtherFixture", {...inputs(),actual:{...actual,inputManifestSha256:"6".repeat(64)}}, /EXACT_REVIEW_INPUTS/],
    ["descriptorOtherOperation", inputs({patchDeployment:{operation:"BKL046_SATURATION_CAL9560_DSG_SHARED_001"}}), /DEPLOY_RUNTIME/],
];
for(const [,test,error] of rejects) assert.throws(()=>verifyDeployment(test),error);
console.log(JSON.stringify({emulatedTrust:true,validDescriptorAccepted:true,refusals:rejects.map(([name])=>name),
    productionAnchorInstalled:false,productionSignerQualified:false,nativeAdmission:false,pixInsightStarted:false}));
