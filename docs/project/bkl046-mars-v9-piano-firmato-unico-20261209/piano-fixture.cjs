"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const [stage, proposalPath, bootstrapPath, directory] = process.argv.slice(2);
const digest = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const verifier = path.resolve(__dirname, "../BKL046-MARS-V9-Vincolo-Installazione-Piano-V2-20261209/verifica-installazione.cjs");
assert.equal(digest(fs.readFileSync(verifier)), "2b6a2c858f4713868f5f16e28b5e3e59ca9c28aa13e43ff84ed3fc1fedfcf4a4");
const {canonical, imagePath, verify} = require(verifier);
const wire = value => Buffer.from(canonical(value));
assert.equal(path.normalize(directory), directory);
assert.match(directory, /^O:\\/i);
const row = fs.lstatSync(directory,{bigint:true});
const claimIdentity = [row.dev,row.ino,row.birthtimeNs].map(String).join(":");
const roles = ["arb","rq","deployment","operator"];
const keys = Object.fromEntries(roles.map(role => [role,crypto.generateKeyPairSync("ed25519")]));
const pubs = Object.fromEntries(roles.map(role => [role,keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64")]));
const sign = (body,role) => wire({body,signature:crypto.sign(null,wire(body),keys[role].privateKey).toString("base64")});
const read = leaf => fs.readFileSync(path.join(stage,leaf));
const proposalRaw = fs.readFileSync(proposalPath);
assert.equal(digest(proposalRaw), "7b5fa282774910b3fb25cc2c40365cf93be129b2dfba5fa0582214a34a807342");
const proposal = JSON.parse(proposalRaw);
const bootstrapRaw = fs.readFileSync(bootstrapPath);
assert.equal(digest(bootstrapRaw), "57979a8a71a40b0d82847cde757aa98f9cd2327c379d265c2dc6e291051693bd");
const loaderRaw = read("carica_scm.py");
const manifestRaw = read("manifest-scm.json");
const manifestSha256 = digest(manifestRaw);
assert.equal(manifestSha256, "957321e33ae305c7445c3707fa9ccf5348ec10eb6019c8a81d2d366756a43cb1");
const interactiveRaw = read("probe/ingresso_interattivo.py");
const interactivePlanRaw = wire({schema:"ZTF_ORIENTATION_INTERACTIVE_PLAN_V2",profileSlot:221,profileDirectory:"C:/fixture",
    title:"Fixture",windowClass:null,maxArcsec:.05,seconds:10,observerBlob:"fixture",observerBlobSha256:"1".repeat(64),
    r4Proposal:proposalRaw.toString("base64"),r4ProposalSha256:digest(proposalRaw)});
const trustRaw = wire({schema:"ZTF_ORIENTATION_ROLE_TRUST_V1",...pubs});
const operation = "BKL046_MARS_ZTF_ORIENTATION_ONLY";
const installed = {launcherSha256:manifestSha256,pixInsightSha256:proposal.pixInsightSha256,
    r4ManifestSha256:proposal.manifestSha256,frozenInputsSha256:proposal.frozenInputsSha256};
const host = "DSG-SHARED";
const subjectRaw = wire({schema:"ZTF_ORIENTATION_SUBJECT_V1",operation,host,qualification:"READ_ONLY_ORIENTATION",...installed});
const subjectSha256 = digest(subjectRaw);
const trustSha256 = digest(trustRaw);
const review = {schema:"ZTF_ORIENTATION_REVIEW_V1",operation,subjectSha256,decision:"APPROVED"};
const arbRaw = sign({...review,role:"ARB"},"arb");
const rqRaw = sign({...review,role:"RQ",arbSha256:digest(arbRaw)},"rq");
const now = Date.now();
const times = {notBeforeMs:now-1000,expiresAtMs:now+60000};
const sessionNonce = "4".repeat(32);
const enrollmentRaw = sign({schema:"ZTF_ORIENTATION_ENROLLMENT_V1",operation,subjectSha256,sessionNonce,
    arbSha256:digest(arbRaw),rqSha256:digest(rqRaw),operatorPublic:pubs.operator,...times},"deployment");
const ownerRaw = sign({schema:"ZTF_ORIENTATION_OPERATOR_GRANT_V1",operation,sessionNonce,enrollmentSha256:digest(enrollmentRaw),
    maxStarts:1,actions:["ACQUIRE","START_ORIENTATION_PROBE","CLOSE_ORIENTATION_PROBE","RELEASE_ORIENTATION_PROBE"],...times},"operator");
const packets = {trustRaw,subjectRaw,arbRaw,rqRaw,enrollmentRaw,ownerRaw};
const configuration = {...Object.fromEntries(Object.entries(packets).map(([name,value]) => [name,value.toString("base64")])),
    installed,trustSha256,subjectSha256,claimIdentity,claimDirectory:directory};
const bridgeSha256 = digest(read("probe/ponte-sonda.cjs"));
const observer = Buffer.from("observer-fixture");
const plan = {schema:"ZTF_ORIENTATION_SCM_PLAN_V1",interactiveLauncherSha256:digest(interactiveRaw),
    interactivePlanSha256:digest(interactivePlanRaw),workBase:"O:/fixture",consumptionIdentity:[1,2,3],
    observerPublic:observer.toString("base64"),observerSha256:digest(observer),blobSha256:"a".repeat(64),
    bridgeSha256,logonSid:"S-1-5-5-7-8",seconds:10,configuration};

function installer(candidate) {
    const planRaw = wire(candidate);
    const scope = {service:"DSGMarsV13Operator",host,operation,subjectSha256,trustSha256,manifestSha256,
        bootstrapSha256:digest(bootstrapRaw),loaderSha256:digest(loaderRaw),planSha256:digest(planRaw),
        interactiveLauncherSha256:plan.interactiveLauncherSha256,interactivePlanSha256:plan.interactivePlanSha256};
    const configuredImagePath = imagePath(scope);
    const binding = {...scope,imagePathSha256:digest(Buffer.from(configuredImagePath,"utf8"))};
    const approval = {...binding,schema:"ZTF_ORIENTATION_SCM_INSTALL_REVIEW_V1",decision:"APPROVED"};
    const reviewArb = sign({...approval,role:"ARB"},"arb");
    const reviewRq = sign({...approval,role:"RQ",arbSha256:digest(reviewArb)},"rq");
    const deployment = sign({...binding,schema:"ZTF_ORIENTATION_SCM_INSTALL_MANDATE_V1",action:"CONFIGURE_ORIENTATION_SERVICE",
        arbSha256:digest(reviewArb),rqSha256:digest(reviewRq),...times},"deployment");
    const packet = {bootstrapRaw,loaderRaw,manifestRaw,planRaw,trustRaw,interactiveRaw,interactivePlanRaw,
        expectedTrustSha256:trustSha256,expectedSubjectSha256:subjectSha256,
        reviewArb,reviewRq,deployment,configuredImagePath};
    assert.deepEqual(verify(packet,now),binding);
    return {packet,planRaw:planRaw.toString("base64"),scope,configuredImagePath};
}

const valid = installer(plan);
const invalidOwner = JSON.parse(ownerRaw);
invalidOwner.signature = Buffer.alloc(64).toString("base64");
const altered = installer({...plan,configuration:{...configuration,ownerRaw:wire(invalidOwner).toString("base64")}});
assert.throws(() => verify({...valid.packet, planRaw:altered.packet.planRaw},now), {message:"SCM_INSTALL_IMAGE_PATH"});
const output = ({planRaw,scope,configuredImagePath}) => ({planRaw,scope,configuredImagePath});
console.log(JSON.stringify({valid:output(valid),altered:output(altered),changedUnsignedPlanRejected:true}));
