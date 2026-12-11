"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const [candidate, subjectFile, mode] = process.argv.slice(2);
const exportsUnderTest = require(path.resolve(candidate));
const build = exportsUnderTest.buildMarsZtfStages || exportsUnderTest.buildStages;
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const scope = {subjectSha256: sha(fs.readFileSync(subjectFile)), request: "request-lab", reservation: "reservation-lab"};
assert.equal(scope.subjectSha256, "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994");

const roles = ["Gaia:capture", "Orion:baseline", "Orion:identity", "Orion:model", "Orion:treatment",
    "M20:baseline", "M20:identity", "M20:console", "M20:after"];
const sequence = ["gaia", "spfc:Orion", "identity:Orion", "mgc:Orion", "treatment", "custody",
    "spfc:M20", "identity:M20", "mgc:M20", "diagnostic:M20"];
const complete = "NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING";
const inconclusive = "INCONCLUSIVE_OR_UNEXPECTED_RETAIN_EVIDENCE";

function run(replaced, origin, {validM20 = false, reportModel = validM20, lost = false} = {}) {
    const calls = [];
    function pin(role, raw = role) {
        return {objectId: role === replaced ? origin : role, sha256: sha(raw), byteLength: Buffer.byteLength(raw)};
    }
    function receipt(name, data) {
        calls.push(name);
        return {...scope, ...data};
    }
    const ops = {
        assertCurrentAdmission(envelope) {
            assert.deepEqual(envelope, scope);
            return !lost || calls.length < 1;
        },
        captureGaia() {
            return receipt("gaia", {catalogProfileVerified: true, queryCones: 17, capture: pin("Gaia:capture")});
        },
        runSpfc(_, {field, filter, qe}) {
            return receipt("spfc:" + field, {field, stage: "POST_SPFC_BEFORE_MGC", activeFilter: filter, activeQe: qe,
                verifiedDnMapping: true, effectiveResponseVerified: true, baseline: pin(field + ":baseline")});
        },
        verifyIdentity(_, {field, pin: source}) {
            return receipt("identity:" + field, {field, stage: "POST_SPFC_BEFORE_MGC", source,
                artifact: pin(field + ":identity"), matchesEncoding: true});
        },
        tryMgc(_, input) {
            const {field, baseline: source, atlasSha256, channel} = input;
            return receipt("mgc:" + field, {field, source, atlasSha256, channel, attempted: true,
                validModel: field === "Orion" || validM20, treatmentPublished: false,
                model: field === "Orion" || reportModel ? pin(field + ":model") : null});
        },
        applyModelToCopy(_, {field, baseline: source}) {
            return receipt("treatment", {field, source, artifact: pin("Orion:treatment")});
        },
        verifyOrionCustody() {
            return receipt("custody", {field: "Orion", sameOriginalCustody: true});
        },
        verifyM20Diagnostic() {
            return receipt("diagnostic:M20", {field: "M20", console: pin("M20:console"),
                after: pin("M20:after", "M20:baseline"), nativeReason: "NO_ATLAS_COVERAGE",
                reasonIndependentlyVerified: true});
        },
    };
    return {calls, execute: build(scope, ops)};
}

const matrix = [
    ["Orion:baseline", "Gaia:capture", 2],
    ["Orion:identity", "Gaia:capture", 3],
    ["Orion:model", "Orion:identity", 4],
    ["Orion:treatment", "Orion:identity", 5],
    ["M20:baseline", "Orion:baseline", 7],
    ["M20:identity", "Orion:treatment", 8],
    ["M20:console", "M20:baseline", 10],
    ["M20:after", "Orion:baseline", 10],
    ["M20:after", "M20:console", 10],
];
const baseline = run();
assert.equal(baseline.execute().m20, complete);
assert.deepEqual(baseline.calls, sequence);
assert.throws(baseline.execute, /MARS_STAGE_REPLAY/);
assert.throws(run(undefined, undefined, {lost: true}).execute, /MARS_ADMISSION_LOST/);
for (const [aliased, original, stop] of matrix) {
    assert.ok(roles.includes(aliased) && roles.includes(original));
    const fixture = run(aliased, original);
    if (mode === "historical") {
        assert.equal(fixture.execute().m20, complete);
        assert.deepEqual(fixture.calls, sequence);
    } else {
        const error = "MARS_ARTIFACT_ALIAS:" + aliased + ":" + original;
        assert.throws(fixture.execute, {message: error});
        assert.deepEqual(fixture.calls, sequence.slice(0, stop));
        assert.throws(fixture.execute, /MARS_STAGE_REPLAY/);
    }
}
const valid = run(undefined, undefined, {validM20: true});
assert.equal(valid.execute().m20, inconclusive);
assert.deepEqual(valid.calls, sequence);
if (mode !== "historical") {
    const aliasedModel = run("M20:model", "Orion:model", {validM20: true});
    assert.throws(aliasedModel.execute, {message: "MARS_ARTIFACT_ALIAS:M20:model:Orion:model"});
    assert.deepEqual(aliasedModel.calls, sequence.slice(0, 9));
    const disputed = run(undefined, undefined, {reportModel: true});
    assert.equal(disputed.execute().m20, inconclusive);
}
process.stdout.write(JSON.stringify({
    mode, candidateSha256: sha(fs.readFileSync(candidate)), subjectSha256: scope.subjectSha256,
    compatibleNoCoverage: true, unexpectedValidModelRemainsInconclusive: true,
    aliasCases: matrix.map(([aliased, original, stop]) => ({aliased, original, stoppedAt: mode === "historical" ? null : stop})),
    unexpectedModelAliasRejected: mode !== "historical", scientificClosures: 0,
    realR4Calls: 0, realPixInsightCalls: 0
}, null, 2) + "\n");
