"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {canonical, imagePath, verify} = require("./verifica-installazione.cjs");

const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const raw = value => Buffer.from(canonical(value));
const roles = ["arb", "rq", "deployment", "operator"];
const keys = Object.fromEntries(roles.map(role => [role, crypto.generateKeyPairSync("ed25519")]));
const pubs = Object.fromEntries(roles.map(role => [role,
    keys[role].publicKey.export({format:"der", type:"spki"}).toString("base64")]));
const signed = (body, role) => raw({body,
    signature:crypto.sign(null,raw(body),keys[role].privateKey).toString("base64")});
const op = "BKL046_MARS_ZTF_ORIENTATION_ONLY";
const trustRaw = raw({schema:"ZTF_ORIENTATION_ROLE_TRUST_V1", ...pubs});
const manifestRaw = fs.readFileSync(process.argv[2]);
const loaderRaw = fs.readFileSync(process.argv[3]);
const bootstrapRaw = fs.readFileSync(process.argv[4]);
const interactiveRaw=fs.readFileSync(process.argv[5]);
const proposalRaw=fs.readFileSync(process.argv[6]);
const proposal=JSON.parse(proposalRaw);
const interactivePlan={schema:"ZTF_ORIENTATION_INTERACTIVE_PLAN_V2",profileSlot:221,
    profileDirectory:"C:/fixture",title:"Fixture",windowClass:null,maxArcsec:.05,seconds:10,
    observerBlob:"fixture",observerBlobSha256:"1".repeat(64),r4Proposal:proposalRaw.toString("base64"),
    r4ProposalSha256:sha(proposalRaw)};
const interactivePlanRaw=raw(interactivePlan);
const subjectRaw = raw({schema:"ZTF_ORIENTATION_SUBJECT_V1", operation:op, host:"DSG-SHARED",
    qualification:"READ_ONLY_ORIENTATION", launcherSha256:sha(manifestRaw), pixInsightSha256:proposal.pixInsightSha256,
    r4ManifestSha256:proposal.manifestSha256, frozenInputsSha256:proposal.frozenInputsSha256});
const expectedTrustSha256=sha(trustRaw), expectedSubjectSha256=sha(subjectRaw);
const observer=Buffer.from("observer-fixture");
const planRaw = raw({schema:"ZTF_ORIENTATION_SCM_PLAN_V1",interactiveLauncherSha256:sha(interactiveRaw),
    interactivePlanSha256:sha(interactivePlanRaw),workBase:"O:/dsg-shared-runtime-v3",
    consumptionIdentity:[1,2,3],observerPublic:observer.toString("base64"),observerSha256:sha(observer),
    blobSha256:"a".repeat(64),bridgeSha256:"b".repeat(64),logonSid:"S-1-5-5-7-8",seconds:10,configuration:{
    trustRaw:trustRaw.toString("base64"), trustSha256:expectedTrustSha256,
    subjectRaw:subjectRaw.toString("base64"), subjectSha256:expectedSubjectSha256}});
const scope = {operation:op, host:"DSG-SHARED",service:"DSGMarsV13Operator",subjectSha256:expectedSubjectSha256,
    trustSha256:expectedTrustSha256, bootstrapSha256:sha(bootstrapRaw), loaderSha256:sha(loaderRaw),
    manifestSha256:sha(manifestRaw), planSha256:sha(planRaw),
    interactiveLauncherSha256:sha(interactiveRaw),interactivePlanSha256:sha(interactivePlanRaw)};
const configuredImagePath=imagePath(scope);
const binding={...scope,imagePathSha256:sha(Buffer.from(configuredImagePath,"utf8"))};
const review={...binding,schema:"ZTF_ORIENTATION_SCM_INSTALL_REVIEW_V1",decision:"APPROVED"};
const reviewArb=signed({...review,role:"ARB"},"arb");
const reviewRq=signed({...review,role:"RQ",arbSha256:sha(reviewArb)},"rq");
const now = Date.now();
const mandate={...binding,schema:"ZTF_ORIENTATION_SCM_INSTALL_MANDATE_V1",
    action:"CONFIGURE_ORIENTATION_SERVICE",arbSha256:sha(reviewArb),rqSha256:sha(reviewRq),
    notBeforeMs:now-1000,expiresAtMs:now+60000};
const packet={bootstrapRaw,loaderRaw,manifestRaw,planRaw,trustRaw,interactiveRaw,interactivePlanRaw,expectedTrustSha256,
    expectedSubjectSha256,reviewArb,reviewRq,deployment:signed(mandate,"deployment"),configuredImagePath};
assert.deepEqual(verify(packet,now),binding);

function reject(changes, reason) {
    assert.throws(() => verify({...packet,...changes},now), {message:reason});
    return reason;
}

const changedPlan = raw({...JSON.parse(planRaw), extra:"unreviewed"});
const changedManifest = raw({...JSON.parse(manifestRaw), extra:"unreviewed"});
const changedInteractive=Buffer.concat([interactiveRaw,Buffer.from("\n")]);
function replaceInteractive(changed) {
    const bytes=raw(changed);
    const plan=raw({...JSON.parse(planRaw),interactivePlanSha256:sha(bytes)});
    return {interactivePlanRaw:bytes,planRaw:plan,configuredImagePath:imagePath({...scope,planSha256:sha(plan)})};
}
const foreign=raw({...proposal,manifestSha256:"0".repeat(64)});
const anotherCurrent=raw({...proposal,currentSha256:"9".repeat(64)});
const results = {
    replacedProposalAndPlan:reject(replaceInteractive({...interactivePlan,r4Proposal:anotherCurrent.toString("base64"),
        r4ProposalSha256:sha(anotherCurrent)}),"SCM_INSTALL_ARB"),
    foreignManifestProposal:reject(replaceInteractive({...interactivePlan,r4Proposal:foreign.toString("base64"),
        r4ProposalSha256:sha(foreign)}),"SCM_INSTALL_R4_PROPOSAL_SCOPE"),
    wrongProposalPin:reject(replaceInteractive({...interactivePlan,r4ProposalSha256:"0".repeat(64)}),
        "SCM_INSTALL_R4_PROPOSAL_PIN"),
    historicalButRehashedPlan:reject(replaceInteractive({...interactivePlan,schema:"ZTF_ORIENTATION_INTERACTIVE_PLAN_V1"}),
        "SCM_INSTALL_INTERACTIVE_BIND"),
    exactBundleVerified:true,
    changedInteractiveLauncher:reject({interactiveRaw:changedInteractive},"SCM_INSTALL_INTERACTIVE_BIND"),
    changedInteractivePlan:reject({interactivePlanRaw:raw({schema:"ZTF_ORIENTATION_INTERACTIVE_PLAN_V1",profileSlot:222})},"SCM_INSTALL_INTERACTIVE_BIND"),
    differentExternalTrust:reject({expectedTrustSha256:"0".repeat(64)},"SCM_INSTALL_EXTERNAL_TRUST"),
    wrongSubject:reject({expectedSubjectSha256:"0".repeat(64)},"SCM_INSTALL_PLAN_BIND"),
    changedPlanAndImage:reject({planRaw:changedPlan,configuredImagePath:imagePath(
        {...scope,planSha256:sha(changedPlan)})},"SCM_INSTALL_ARB"),
    changedManifestAndImage:reject({manifestRaw:changedManifest,configuredImagePath:imagePath(
        {...scope,manifestSha256:sha(changedManifest)})},"SCM_INSTALL_PLAN_BIND"),
    differentLoader:reject({loaderRaw:Buffer.concat([loaderRaw,Buffer.from("\n")])},"SCM_INSTALL_IMAGE_PATH"),
    changedBootstrap:reject({bootstrapRaw:Buffer.concat([bootstrapRaw,Buffer.from("\n")])},"SCM_INSTALL_IMAGE_PATH"),
    reversedReviews:reject({reviewArb:reviewRq,reviewRq:reviewArb},"SCM_INSTALL_SIGNATURE"),
    wrongArbLink:reject({reviewRq:signed({...review,role:"RQ",arbSha256:"0".repeat(64)},"rq")},"SCM_INSTALL_RQ"),
    wrongMandateAction:reject({deployment:signed({...mandate,action:"START"},"deployment")},"SCM_INSTALL_MANDATE"),
    expired:reject({deployment:signed({...mandate,expiresAtMs:now},"deployment")},"SCM_INSTALL_MANDATE_TIME"),
    arbitraryImagePath:reject({configuredImagePath:configuredImagePath+" --other"},"SCM_INSTALL_IMAGE_PATH")
};
const output=path.resolve(process.argv[7]);
for (const [file,bytes] of [["interactive.json",interactivePlanRaw],["service.json",planRaw]]) {
    fs.writeFileSync(path.join(output,file),bytes,{flag:"wx"});
}
console.log(JSON.stringify({results,fixtureKeys:true,interactivePlanSha256:sha(interactivePlanRaw),
    servicePlanSha256:sha(planRaw),installedServiceChanged:false,
    serviceStarted:false,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));

