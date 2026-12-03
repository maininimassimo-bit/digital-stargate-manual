"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const {buildMarsZtfStages} = require("./stadi.js");

const subjectRaw = fs.readFileSync(process.argv[2]);
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const scope = {subjectSha256: sha(subjectRaw), request: "synthetic-request", reservation: "synthetic-reservation"};
const subject = JSON.parse(subjectRaw);
assert.equal(subject.nativeLaunchAuthority, false);

function simulate(kind) {
    let calls = [];
    function pin(objectId, raw = objectId) {
        return {objectId, sha256: sha(raw), byteLength: raw.length};
    }
    function receipt(name, result) {
        calls.push(name);
        return {...scope, ...result};
    }
    const ops = {
        assertCurrentAdmission(envelope) {
            assert.deepEqual(envelope, scope);
            return kind !== "noAdmission" && !(kind === "lostAfterGaia" && calls.length === 1);
        },
        captureGaia() {
            return receipt("Gaia", {catalogProfileVerified: kind !== "gaiaRejected", queryCones: 17,
                capture: pin("catalog")});
        },
        runSpfc(binding, input) {
            return receipt("SPFC:" + input.field, {field: input.field, stage: "POST_SPFC_BEFORE_MGC",
                activeFilter: kind === "wrongCurve" ? "default" : input.filter, activeQe: input.qe,
                verifiedDnMapping: true, effectiveResponseVerified: true, baseline: pin(input.field + "base")});
        },
        verifyIdentity(binding, input) {
            return receipt("identity:" + input.field, {field: input.field, stage: "POST_SPFC_BEFORE_MGC",
                source: input.pin, artifact: kind === "identityAlias" ? input.pin : pin(input.field + "identity"),
                matchesEncoding: true});
        },
        tryMgc(binding, input) {
            return receipt("MGC:" + input.field, {field: input.field, source: input.baseline, attempted: true,
                atlasSha256: input.atlasSha256, channel: input.channel, validModel: input.field === "Orion",
                model: pin("model"), treatmentPublished: false});
        },
        applyModelToCopy(binding, input) {
            return receipt("apply:" + input.field, {field: input.field, source: input.baseline,
                artifact: kind === "orionAlias" ? input.baseline : pin("orion-treatment"),
                reservation: kind === "foreignReservation" ? "other" : scope.reservation});
        },
        verifyOrionCustody() {
            return receipt("custody:Orion", {field: "Orion", sameOriginalCustody: kind !== "custodyLost"});
        },
        verifyM20Diagnostic(binding, input) {
            return receipt("diagnostic:M20", {field: "M20", console: pin("console"),
                after: pin("m20-after", kind === "m20Changed" ? "changed" : input.baseline.objectId),
                nativeReason: kind === "m20Generic" ? "ERROR" : "NO_ATLAS_COVERAGE",
                reasonIndependentlyVerified: true});
        },
    };
    return {calls, run: buildMarsZtfStages(scope, ops)};
}

const complete = ["Gaia", "SPFC:Orion", "identity:Orion", "MGC:Orion", "apply:Orion", "custody:Orion",
    "SPFC:M20", "identity:M20", "MGC:M20", "diagnostic:M20"];
const pass = simulate("ok");
assert.equal(pass.run().m20, "NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING");
assert.deepEqual(pass.calls, complete);
assert.throws(pass.run, /MARS_STAGE_REPLAY/);
assert.deepEqual(pass.calls, complete);
const fail = [
    ["noAdmission", /ADMISSION_LOST/, 0], ["lostAfterGaia", /ADMISSION_LOST/, 1],
    ["gaiaRejected", /GAIA_CAPTURE_UNVERIFIED/, 1], ["wrongCurve", /POST_SPFC_BASELINE_UNVERIFIED/, 2],
    ["identityAlias", /IDENTITY_EXPORT_UNVERIFIED/, 3], ["orionAlias", /ORION_TREATMENT_UNVERIFIED/, 5],
    ["foreignReservation", /RECEIPT_SCOPE_DIFFERS/, 5], ["custodyLost", /ORION_CUSTODY_REQUIRED/, 6],
];
for (const [kind, error, stages] of fail) {
    const test = simulate(kind);
    assert.throws(test.run, error);
    assert.deepEqual(test.calls, complete.slice(0, stages));
    assert.throws(test.run, /MARS_STAGE_REPLAY/);
}
for (const kind of ["m20Generic", "m20Changed"]) {
    const test = simulate(kind);
    assert.equal(test.run().m20, "INCONCLUSIVE_OR_UNEXPECTED_RETAIN_EVIDENCE");
    assert.deepEqual(test.calls, complete);
}
process.stdout.write(JSON.stringify({
    schema: "BKL046_MARS_ZTF_SCIENCE_STAGE_FIXTURE_V1", subjectSha256: scope.subjectSha256,
    candidateSha256: sha(fs.readFileSync(require.resolve("./stadi.js"))), sequence: complete,
    rejected: fail.map(entry => entry[0]), inconclusive: ["m20Generic", "m20Changed"], replayRejected: true,
    realR4Calls: 0, realPixInsightCalls: 0, scientificClosures: 0
}, null, 2) + "\n");