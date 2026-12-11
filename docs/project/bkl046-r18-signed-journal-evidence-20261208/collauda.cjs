"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {spawnSync} = require("node:child_process");
const api = require("./autorita.cjs");

const runtime = "C:/Program Files/DSG-MARS-v12-Signer/python/python.exe";
const codec = "O:/BKL046-API-probe-R4-Launcher-Persistente-R18-20261208/review_authority.cjs";
const reader = "O:/BKL046-API-probe-R4-Custodia-Journal-R18-20261208/recupera.py";
const c = api.primitives(codec);
const raw = value => Buffer.from(c.canonical(value), "utf8");
const mk = () => crypto.generateKeyPairSync("ed25519");
const publicKey = pair => pair.publicKey.export({format: "der", type: "spki"}).toString("base64");
const sign = (body, pair) => raw({body, signature: crypto.sign(null, raw(body), pair.privateKey).toString("base64")});

function setup(directory) {
    const prepared = spawnSync(runtime, ["-I", "-S", "-B", path.join(__dirname, "prepara.py"), reader, directory],
        {encoding: "utf8", windowsHide: true, timeout: 10000});
    assert.equal(prepared.status, 0, prepared.stderr || String(prepared.error));
    return JSON.parse(prepared.stdout);
}

function snapshot(root) {
    const paths = ["journal/consumed.json", "journal/resume-returned.json", "authority/staged.json"];
    return paths.map(leaf => api.sha(fs.readFileSync(path.join(root, leaf))));
}

function run(directory) {
    const prepared = setup(directory);
    const journal = path.join(directory, "journal");
    const authority = path.join(directory, "authority");
    const stageSigner = mk();
    const returnSigner = mk();
    const foreign = mk();
    const policy = {protocol:api.POLICY, scope:api.SCOPE,
                    stagePublic:publicKey(stageSigner), returnPublic:publicKey(returnSigner)};
    const anchor = raw(policy);
    const anchorPin = api.sha(anchor);
    const context = {bootId:"173", nonce:"1".repeat(32), operation:"BKL046_API_PROBE",
                     planSha256:"2".repeat(64), reservation:prepared.reservation};
    const stage = {protocol:api.STAGE, role:"STAGE_AUTHORITY", scope:api.SCOPE, context, ...prepared.stage};
    const stageBytes = sign(stage, stageSigner);
    const receipt = {protocol:api.RETURN, role:"RETURN_AUTHORITY", scope:api.SCOPE, context,
                     stageSha256:api.sha(stageBytes), seal:prepared.seal};
    const receiptBytes = sign(receipt, returnSigner);
    const verify = api.createVerifier(codec, anchor, anchorPin, context);
    const cases = [];
    let classifierStarts = 0;
    const call = (first, last) => api.recover(verify, first, last, runtime, reader, journal, authority,
        () => {classifierStarts += 1;});
    const held = state => ({holdReservation:true, releaseAllowed:false, resumeAllowed:false, state});
    const check = (name, f, expected, reads) => {
        const start = classifierStarts;
        let result;
        if (expected instanceof RegExp) {
            assert.throws(f, expected);
            result = "REJECTED_BEFORE_CLASSIFIER";
        } else {
            const actual = f();
            assert.deepEqual(actual, held(expected));
            result = actual.state;
        }
        assert.equal(classifierStarts-start, reads, name);
        cases.push({name, result, classifierStarts:reads});
    };
    const locked = snapshot(directory);
    check("valid_two_signatures", () => call(stageBytes, receiptBytes), "RETURN_RECORDED", 1);
    check("missing_return_attestation", () => call(stageBytes, null), "OUTCOME_UNKNOWN_RETURN_UNATTESTED", 1);
    check("different_policy_same_external_pin", () => api.createVerifier(codec,
        raw({...policy,returnPublic:publicKey(foreign)}), anchorPin, context), /POLICY_PIN/, 0);
    const duplicatePolicy = raw({...policy, returnPublic:policy.stagePublic});
    check("same_key_for_both_roles", () => api.createVerifier(codec, duplicatePolicy,
        api.sha(duplicatePolicy), context), /POLICY_SCOPE/, 0);
    check("stage_by_foreign_key", () => call(sign(stage, foreign), receiptBytes), /SIGNATURE/, 0);
    check("return_by_stage_key", () => call(stageBytes, sign(receipt, stageSigner)), /SIGNATURE/, 0);
    check("wrong_role_with_valid_signature", () => call(sign({...stage,role:"RETURN_AUTHORITY"},stageSigner),
        receiptBytes), /ATTESTATION_SCOPE/, 0);
    check("wrong_reservation_signed", () => call(sign({...stage,context:{...context,
        reservation:"ef9fa6fb-76b0-4dd2-b0ec-c4ecba750a4a"}},stageSigner), receiptBytes), /ATTESTATION_SCOPE/, 0);
    check("old_boot_return_signed", () => call(stageBytes, sign({...receipt,context:{...context,bootId:"172"}},
        returnSigner)), /ATTESTATION_SCOPE/, 0);
    check("old_nonce_stage_signed", () => call(sign({...stage,context:{...context,nonce:"3".repeat(32)}},
        stageSigner), receiptBytes), /ATTESTATION_SCOPE/, 0);
    check("wrong_plan_return_signed", () => call(stageBytes, sign({...receipt,context:{...context,
        planSha256:"3".repeat(64)}},returnSigner)), /ATTESTATION_SCOPE/, 0);
    check("receipt_wrong_stage_digest", () => call(stageBytes, sign({...receipt,stageSha256:"3".repeat(64)},
        returnSigner)), /STAGE_LINK/, 0);
    const duplicateField = Buffer.from('{"body":null,' + stageBytes.toString("utf8").slice(1));
    check("duplicate_stage_field", () => call(duplicateField, receiptBytes), /CANONICAL/, 0);
    const wrongFilePin = sign({...receipt, seal:{...receipt.seal,sha256:"f".repeat(64)}}, returnSigner);
    check("signed_receipt_does_not_match_disk", () => call(stageBytes,wrongFilePin),
        "OUTCOME_UNKNOWN_RECEIPT_UNTRUSTED", 1);
    assert.deepEqual(snapshot(directory),locked,"Recovery rewrote NTFS evidence");
    return {schema:"BKL046_R18_SIGNED_RECOVERY_REPLICA_V1", cases, classifierStarts, filesUnchanged:true,
            ephemeralFixtureKeys:true, operationalTrustAttested:false, productionAclQualified:false,
            canonicalRegistryAccesses:0, nativeAdmissionRequested:false, pixInsightStarted:false};
}

assert.equal(process.env.COMPUTERNAME.toUpperCase(), "DSG-SHARED");
const base = fs.realpathSync(__dirname);
const directory = fs.realpathSync(fs.mkdtempSync(path.join(base, "replica-")));
assert.equal(path.dirname(directory), base);
try {

    console.log(JSON.stringify(run(directory), null, 2));
} finally {
    assert.equal(fs.realpathSync(directory), directory);
    assert.equal(path.dirname(directory), base);
    fs.rmSync(directory, {recursive:true, force:true});
}
