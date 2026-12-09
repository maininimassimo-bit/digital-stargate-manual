"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {loadStage,request} = require("./consegna.cjs");
const digest = value => crypto.createHash("sha256").update(value).digest("hex");
function canonical(value) {
    if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
    if (value !== null && typeof value === "object")
        return "{" + Object.keys(value).sort().map(key => JSON.stringify(key) + ":" + canonical(value[key])).join(",") + "}";
    return JSON.stringify(value);
}

const root = path.dirname(__dirname);
const factory = path.join(root,"BKL051-F06-Congelamento-Automatico-20261209","congela.cjs");
assert.equal(digest(fs.readFileSync(factory)),"93283387662a012ec720fd4b362327fa51aa79058ff2671809a53c080764c3fc");
const factoryRoot = fs.mkdtempSync(path.join(__dirname,"f06-fixture-"));
const trustFixture = fs.readFileSync(path.join(root,"BKL051-F06-Ricongelamento-Replica-Fisica-20261209","trust-fixture.json"));
const publicAttestation = Buffer.from("public common-review fixture");
const attestation = {commentId:777,commit:"a".repeat(40),attestationSha256:digest(publicAttestation),
    status:"VERIFIED_INPUT_FOR_NEW_FREEZE",verificationOnly:true,reviewOrGrantIssued:false,admissionRequested:false,
    gateWritten:false,operationRef:"05664aa9514d4debb235d72284e00693",
    trustSha256:digest(trustFixture),expiresAtMs:Date.now()+120000};
const created = require(factory).stageFixture({protocol:"DSG_BKL051_F06_FREEZE_INPUT_V1",receipt:attestation,
    publicInputs:{attestationBase64:publicAttestation.toString("base64"),trustBase64:trustFixture.toString("base64")}},factoryRoot);
const stage = path.dirname(created.target);
const expected = {...attestation,now:Date.now()};
const scope = loadStage(stage,expected,true);
assert.throws(() => loadStage(stage,expected), /R4_HANDOFF_STAGE_SCOPE/);
assert.throws(() => loadStage(stage,{...expected,now:attestation.expiresAtMs},true), /R4_HANDOFF_STAGE/);
assert.throws(() => loadStage(stage,{...expected,commentId:123},true), /R4_HANDOFF_STAGE/);
const keys = Object.fromEntries(["arb","rq"].map(role => [role,crypto.generateKeyPairSync("ed25519")]));
const pub = role => keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64");
const authority = fs.mkdtempSync(path.join(__dirname,"authority-fixture-"));
try {
    const trust = canonical({protocol:"DSG_R4_R11_F06_COMMON_TRUST_V1",arbPublic:pub("arb"),rqPublic:pub("rq")});
    const save = (file, raw) => fs.writeFileSync(path.join(authority,file),raw);
    save("COMMON-TRUST.json",trust);
    const pin = digest(trust);
    assert.throws(() => request(scope,authority,"0".repeat(64)),/R4_HANDOFF_FILE_PIN/);
    const sign = (raw, role) => {
        const body = JSON.parse(raw);
        return canonical({body,signature:crypto.sign(null,Buffer.from(raw),keys[role].privateKey).toString("base64")});
    };
    const arb = request(scope,authority,pin);
    assert.equal(arb.stage,"REQUEST_ARB");
    save("COMMON-ARB.json",sign(arb.signingBody,"rq"));
    assert.throws(() => request(scope,authority,pin),/R4_HANDOFF_ARB_SIGNATURE/);
    save("COMMON-ARB.json",sign(canonical({...JSON.parse(arb.signingBody),subjectSha256:"0".repeat(64)}),"arb"));
    assert.throws(() => request(scope,authority,pin),/R4_HANDOFF_ARB_SCOPE/);
    const signedArb = sign(arb.signingBody,"arb");
    save("COMMON-ARB.json",signedArb);
    const rq = request(scope,authority,pin);
    assert.equal(rq.stage,"REQUEST_RQ");
    assert.equal(JSON.parse(rq.signingBody).arbSha256,digest(signedArb));
    save("COMMON-RQ.json",sign(canonical({...JSON.parse(rq.signingBody),arbSha256:"0".repeat(64)}),"rq"));
    assert.throws(() => request(scope,authority,pin),/R4_COMMON_REVIEW_SCOPE:RQ/);
    save("COMMON-RQ.json",sign(rq.signingBody,"rq"));
    const current = request(scope,authority,pin);
    assert.equal(current.stage,"SIGNED_CURRENT_PREPARED_IN_MEMORY");
    assert.equal(current.summary.filesVerified,17);
    console.log(JSON.stringify({fixtureStage:true,exactRefrozenSubject:true,commonMembers:17,rejectedCases:7,
        currentPreparedInMemory:true,canonicalWritten:false,admissionRequested:false,pixInsightStarted:false}));
} finally {
    for (const leaf of ["COMMON-TRUST.json","COMMON-ARB.json","COMMON-RQ.json"])
        if (fs.existsSync(path.join(authority,leaf))) fs.unlinkSync(path.join(authority,leaf));
    fs.rmdirSync(authority);
}
