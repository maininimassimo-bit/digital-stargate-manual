/* Candidate stage ordering. The caller supplies qualified R4 custody and native callbacks. */
"use strict";

const MARS_SUBJECT = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994";
const MARS_ATLAS = "ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19";
const MARS_FILTER = "BKL046 ZTF r SVO Relative v1";
const MARS_QE = "Ideal QE curve";

function need(value, code) {
    if (!value) throw new Error(code);
}

function isPin(pin) {
    return pin && typeof pin.objectId === "string" && pin.objectId.length > 0 &&
        /^[a-f0-9]{64}$/.test(pin.sha256) && Number.isSafeInteger(pin.byteLength) && pin.byteLength > 0;
}

function identical(a, b) {
    return isPin(a) && isPin(b) && a.byteLength === b.byteLength && a.sha256 === b.sha256;
}

function sameReceipt(receipt, scope) {
    return receipt && receipt.request === scope.request && receipt.reservation === scope.reservation &&
        receipt.subjectSha256 === scope.subjectSha256;
}

function buildMarsZtfStages(scope, ops) {
    need(scope.subjectSha256 === MARS_SUBJECT && typeof scope.request === "string" && scope.request &&
        typeof scope.reservation === "string" && scope.reservation, "MARS_SUBJECT_DIFFERS");
    const binding = Object.freeze({subjectSha256: scope.subjectSha256,
        request: scope.request, reservation: scope.reservation});
    let started = false;
    const artifactRoles = new Map();

    function claimArtifact(role, pin) {
        need(isPin(pin), "MARS_ARTIFACT_PIN:" + role);
        const previous = artifactRoles.get(pin.objectId);
        need(previous === undefined, "MARS_ARTIFACT_ALIAS:" + role + ":" + previous);
        artifactRoles.set(pin.objectId, role);
    }

    function admitted() {
        need(ops.assertCurrentAdmission(binding) === true, "MARS_ADMISSION_LOST");
    }

    function step(name, arg) {
        admitted();
        const result = ops[name](binding, arg);
        admitted();
        need(sameReceipt(result, binding), "MARS_RECEIPT_SCOPE_DIFFERS:" + name);
        return result;
    }

    function baseline(field) {
        const spfc = step("runSpfc", {field, filter: MARS_FILTER, qe: MARS_QE});
        need(spfc.field === field && spfc.stage === "POST_SPFC_BEFORE_MGC" &&
            spfc.activeFilter === MARS_FILTER && spfc.activeQe === MARS_QE &&
            spfc.verifiedDnMapping === true && spfc.effectiveResponseVerified === true &&
            isPin(spfc.baseline), "MARS_POST_SPFC_BASELINE_UNVERIFIED");
        claimArtifact(field + ":baseline", spfc.baseline);
        const identity = step("verifyIdentity", {field, pin: spfc.baseline});
        need(identity.field === field && identity.stage === spfc.stage &&
            identical(identity.source, spfc.baseline) && identity.source.objectId === spfc.baseline.objectId &&
            isPin(identity.artifact) && identity.artifact.objectId !== spfc.baseline.objectId &&
            identity.matchesEncoding === true, "MARS_IDENTITY_EXPORT_UNVERIFIED");
        claimArtifact(field + ":identity", identity.artifact);
        return spfc.baseline;
    }

    function tryMgc(field, pin) {
        const result = step("tryMgc", {field, baseline: pin, atlasSha256: MARS_ATLAS, channel: "R"});
        need(result.field === field && result.atlasSha256 === MARS_ATLAS && result.channel === "R" &&
            identical(result.source, pin) && result.source.objectId === pin.objectId && result.attempted === true,
            "MARS_MODEL_ATTEMPT_UNVERIFIED");
        return result;
    }

    return function run() {
        need(!started, "MARS_STAGE_REPLAY");
        started = true;
        const gaia = step("captureGaia", undefined);
        need(gaia.catalogProfileVerified === true && gaia.queryCones === 17 && isPin(gaia.capture),
            "MARS_GAIA_CAPTURE_UNVERIFIED");
        claimArtifact("Gaia:capture", gaia.capture);
        const orion = baseline("Orion");
        const model = tryMgc("Orion", orion);
        need(model.validModel === true && isPin(model.model) && model.model.objectId !== orion.objectId,
            "MARS_ORION_MODEL_UNVERIFIED");
        claimArtifact("Orion:model", model.model);
        const treatment = step("applyModelToCopy", {field: "Orion", baseline: orion, model: model.model});
        need(treatment.field === "Orion" && identical(treatment.source, orion) &&
            treatment.source.objectId === orion.objectId && isPin(treatment.artifact) &&
            treatment.artifact.objectId !== orion.objectId && treatment.artifact.objectId !== model.model.objectId,
            "MARS_ORION_TREATMENT_UNVERIFIED");
        claimArtifact("Orion:treatment", treatment.artifact);
        const hold = step("verifyOrionCustody", {baseline: orion, model: model.model, treatment: treatment.artifact});
        need(hold.field === "Orion" && hold.sameOriginalCustody === true,
            "MARS_ORION_CUSTODY_REQUIRED");
        const m20 = baseline("M20");
        const attempt = tryMgc("M20", m20);
        if (attempt.validModel === true || attempt.model !== undefined && attempt.model !== null)
            claimArtifact("M20:model", attempt.model);
        const diagnostic = step("verifyM20Diagnostic", {baseline: m20, attempt});
        need(diagnostic.field === "M20" && isPin(diagnostic.console) && isPin(diagnostic.after) &&
            diagnostic.after.objectId !== m20.objectId, "MARS_M20_DIAGNOSTIC_UNVERIFIED");
        claimArtifact("M20:console", diagnostic.console);
        claimArtifact("M20:after", diagnostic.after);
        const expected = attempt.validModel === false && attempt.model == null && attempt.treatmentPublished === false &&
            diagnostic.nativeReason === "NO_ATLAS_COVERAGE" && diagnostic.reasonIndependentlyVerified === true &&
            identical(diagnostic.after, m20);
        return {subjectSha256: binding.subjectSha256, orion: "EVIDENCE_COLLECTED_REVIEW_PENDING",
            m20: expected ? "NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING" :
                "INCONCLUSIVE_OR_UNEXPECTED_RETAIN_EVIDENCE", scientificClosures: 0};
    };
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {buildMarsZtfStages};