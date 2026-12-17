"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const [integrated, prior, proposalPath, out] = process.argv.slice(2);
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const verifier = path.resolve(__dirname, "../BKL046-MARS-V9-Vincolo-Installazione-Piano-V2-20261209/verifica-installazione.cjs");
assert.equal(sha(fs.readFileSync(verifier)), "2b6a2c858f4713868f5f16e28b5e3e59ca9c28aa13e43ff84ed3fc1fedfcf4a4");
const {canonical, imagePath, verify} = require(verifier);
const raw = value => Buffer.from(canonical(value));
const roles = ["arb", "rq", "deployment", "operator"];
const keys = Object.fromEntries(roles.map(role => [role, crypto.generateKeyPairSync("ed25519")]));
const pubs = Object.fromEntries(roles.map(role => [role,
    keys[role].publicKey.export({format:"der", type:"spki"}).toString("base64")]));
const signed = (body, role) => raw({body,
    signature:crypto.sign(null,raw(body),keys[role].privateKey).toString("base64")});
const op = "BKL046_MARS_ZTF_ORIENTATION_ONLY";
const trustRaw = raw({schema:"ZTF_ORIENTATION_ROLE_TRUST_V1", ...pubs});
const bootstrapRaw = Buffer.from("# Test bootstrap placeholder. Not executable in production.\n");
const proposalRaw = fs.readFileSync(proposalPath);
assert.equal(sha(proposalRaw), "7b5fa282774910b3fb25cc2c40365cf93be129b2dfba5fa0582214a34a807342");
const proposal = JSON.parse(proposalRaw);
const observer = Buffer.from("observer-fixture");
const interactivePlanRaw = raw({schema:"ZTF_ORIENTATION_INTERACTIVE_PLAN_V2", profileSlot:221,
    profileDirectory:"C:/fixture", title:"Fixture", windowClass:null, maxArcsec:.05, seconds:10,
    observerBlob:"fixture", observerBlobSha256:"1".repeat(64), r4Proposal:proposalRaw.toString("base64"),
    r4ProposalSha256:sha(proposalRaw)});
const now = Date.now();

function packet(stage, manifestPin) {
    const read = leaf => fs.readFileSync(path.join(stage,leaf));
    const manifestRaw = read("manifest-scm.json");
    assert.equal(sha(manifestRaw), manifestPin);
    const loaderRaw = read("carica_scm.py");
    const interactiveRaw = read("probe/ingresso_interattivo.py");
    const subjectRaw = raw({schema:"ZTF_ORIENTATION_SUBJECT_V1", operation:op, host:"DSG-SHARED",
        qualification:"READ_ONLY_ORIENTATION", launcherSha256:manifestPin, pixInsightSha256:proposal.pixInsightSha256,
        r4ManifestSha256:proposal.manifestSha256, frozenInputsSha256:proposal.frozenInputsSha256});
    const expectedTrustSha256 = sha(trustRaw), expectedSubjectSha256 = sha(subjectRaw);
    const planRaw = raw({schema:"ZTF_ORIENTATION_SCM_PLAN_V1", interactiveLauncherSha256:sha(interactiveRaw),
        interactivePlanSha256:sha(interactivePlanRaw), workBase:"O:/dsg-shared-runtime-v3",
        consumptionIdentity:[1,2,3], observerPublic:observer.toString("base64"), observerSha256:sha(observer),
        blobSha256:"a".repeat(64), bridgeSha256:"b".repeat(64), logonSid:"S-1-5-5-7-8", seconds:10,
        configuration:{trustRaw:trustRaw.toString("base64"), trustSha256:expectedTrustSha256,
            subjectRaw:subjectRaw.toString("base64"), subjectSha256:expectedSubjectSha256}});
    const scope = {operation:op, host:"DSG-SHARED", service:"DSGMarsV13Operator", subjectSha256:expectedSubjectSha256,
        trustSha256:expectedTrustSha256, bootstrapSha256:sha(bootstrapRaw), loaderSha256:sha(loaderRaw),
        manifestSha256:manifestPin, planSha256:sha(planRaw),
        interactiveLauncherSha256:sha(interactiveRaw), interactivePlanSha256:sha(interactivePlanRaw)};
    const configuredImagePath = imagePath(scope);
    const binding = {...scope, imagePathSha256:sha(Buffer.from(configuredImagePath,"utf8"))};
    const review = {...binding, schema:"ZTF_ORIENTATION_SCM_INSTALL_REVIEW_V1", decision:"APPROVED"};
    const reviewArb = signed({...review,role:"ARB"},"arb");
    const reviewRq = signed({...review,role:"RQ",arbSha256:sha(reviewArb)},"rq");
    const deployment = signed({...binding, schema:"ZTF_ORIENTATION_SCM_INSTALL_MANDATE_V1",
        action:"CONFIGURE_ORIENTATION_SERVICE", arbSha256:sha(reviewArb), rqSha256:sha(reviewRq),
        notBeforeMs:now-1000, expiresAtMs:now+60000}, "deployment");
    return {bootstrapRaw,loaderRaw,manifestRaw,planRaw,trustRaw,interactiveRaw,interactivePlanRaw,
        expectedTrustSha256,expectedSubjectSha256,reviewArb,reviewRq,deployment,configuredImagePath};
}

const updated = packet(integrated,"957321e33ae305c7445c3707fa9ccf5348ec10eb6019c8a81d2d366756a43cb1");
const old = packet(prior,"15af25d51703f750b28e68f3f3ab44fb8f1c4bbb5422da6d1db5f9707306c510");
assert.equal(verify(updated,now).manifestSha256, sha(updated.manifestRaw));
assert.equal(verify(old,now).manifestSha256, sha(old.manifestRaw));
for (const [changes,reason] of [
    [{reviewArb:old.reviewArb,reviewRq:old.reviewRq,deployment:old.deployment},"SCM_INSTALL_ARB"],
    [{reviewRq:old.reviewRq},"SCM_INSTALL_RQ"],
    [{deployment:old.deployment},"SCM_INSTALL_MANDATE"],
    [{manifestRaw:old.manifestRaw},"SCM_INSTALL_PLAN_BIND"],
    [{configuredImagePath:old.configuredImagePath},"SCM_INSTALL_IMAGE_PATH"],
]) {
    assert.throws(() => verify({...updated,...changes},now), {message:reason});
}
for (const [name,bytes] of [["interactive.json",updated.interactivePlanRaw],["service.json",updated.planRaw]]) {
    fs.writeFileSync(path.join(out,name),bytes,{flag:"wx"});
}
console.log(JSON.stringify({exactCandidateInstallBinding:true,replayRejections:5,fixtureKeys:true,bootstrapSimulated:true,
    manifestSha256:sha(updated.manifestRaw),productionAuthorization:false,serviceStarted:false}));
