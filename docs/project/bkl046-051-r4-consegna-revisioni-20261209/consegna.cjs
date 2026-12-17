"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const {execFileSync} = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const root = path.dirname(__dirname);
const common = path.join(root,"BKL046-051-Common-F06-Custody-Rebind-20261209");
const prepare = path.join(root,"BKL051-F06-PREPARE-Durata-Intera-20261209","prepara-current.cjs");
const baselinePin = "83e9af4fb0dd0ff27ca2a8cfdb0c551fad388df6ee30a7af6cc51c0f509dd489";
const digest = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const isPin = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
const protocol = "DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1";

function canonical(value) {
    if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
    if (value !== null && typeof value === "object")
        return "{" + Object.keys(value).sort().map(key => JSON.stringify(key) + ":" + canonical(value[key])).join(",") + "}";
    return JSON.stringify(value);
}

function bytes(file, pin) {
    const row = fs.lstatSync(file);
    assert(row.isFile() && row.nlink === 1 && row.size > 0 && row.size <= 1048576, "R4_HANDOFF_FILE");
    const raw = fs.readFileSync(file);
    assert(raw.length === row.size && (!pin || digest(raw) === pin), "R4_HANDOFF_FILE_PIN");
    return raw;
}

function readCanonical(raw) {
    const value = JSON.parse(raw);
    assert(Buffer.from(canonical(value)).equals(raw), "R4_HANDOFF_CANONICAL");
    return value;
}

function loadStage(stageDirectory, expected, fixtureOnly = false) {
    const directory = path.resolve(stageDirectory);
    assert(fixtureOnly ? /^C:\\/i.test(directory) :
        path.dirname(directory).toLowerCase() === path.resolve("O:/BKL051-F06-Pacchetti-Candidati").toLowerCase() &&
        /^F06-[a-zA-Z0-9]+$/.test(path.basename(directory)), "R4_HANDOFF_STAGE_SCOPE");
    assert.equal(fs.realpathSync.native(directory).toLowerCase(),directory.toLowerCase(), "R4_HANDOFF_STAGE_ALIAS");
    const stage = JSON.parse(bytes(path.join(directory,"STAGED-FOR-REVIEW.json")));
    const attestation = stage.attestationReceipt;
    assert(stage.protocol === "DSG_BKL051_F06_STAGED_FOR_REVIEW_V1" && stage.fixtureOnly === fixtureOnly &&
        !stage.admissionRequested && !stage.report.productionApproved && stage.node.admitted === false &&
        attestation.status === "VERIFIED_INPUT_FOR_NEW_FREEZE" && attestation.verificationOnly === true &&
        attestation.commentId === expected.commentId && attestation.commit === expected.commit &&
        attestation.attestationSha256 === expected.attestationSha256 && attestation.expiresAtMs > expected.now &&
        [stage.report.f06, stage.report.common, stage.report.trust, expected.attestationSha256].every(isPin) &&
        stage.report.f06 === stage.report.pythonSubject && stage.report.f06 === stage.node.nodeSubject &&
        stage.report.trust === attestation.trustSha256 && stage.report.trust === expected.trustSha256, "R4_HANDOFF_STAGE");
    bytes(path.join(directory,"attestation.json"),expected.attestationSha256);
    const target = path.join(directory,"pacchetto");
    assert.equal(path.resolve(stage.target), target, "R4_HANDOFF_TARGET");
    assert.equal(fs.realpathSync.native(target).toLowerCase(),target.toLowerCase(), "R4_HANDOFF_STAGE_ALIAS");
    bytes(path.join(target,"TRUST.json"),stage.report.trust);
    const f06SubjectFile = path.join(target,"review-subject.json");
    readCanonical(bytes(f06SubjectFile,stage.report.f06));
    const subject = readCanonical(bytes(path.join(target,"COMMON-SUBJECT.review.json"),stage.report.common));
    const baseline = readCanonical(bytes(path.join(common,"COMMON-SUBJECT.proposto.json"),baselinePin));
    assert.deepEqual(subject,{...baseline,f06SubjectSha256:stage.report.f06}, "R4_HANDOFF_SUBJECT_SCOPE");
    assert.notEqual(stage.report.common,baselinePin,"R4_HANDOFF_HISTORIC_SUBJECT");
    for (const [file,pin] of Object.entries(subject.fileSha256))
        bytes(path.join(common,"pacchetto",file),pin);
    bytes(path.join(common,"MANIFEST-R4.proposto.json"),subject.manifestSha256);
    return {f06SubjectFile,f06SubjectSha256:stage.report.f06,subjectSha256:stage.report.common,
        manifestSha256:subject.manifestSha256};
}

function reviewBody(scope, role, signedArb) {
    assert(["ARB","RQ"].includes(role) && [scope.subjectSha256,scope.manifestSha256].every(isPin),
        "R4_HANDOFF_REVIEW_SCOPE");
    const body = {protocol,role,decision:"APPROVED",subjectSha256:scope.subjectSha256,manifestSha256:scope.manifestSha256};
    if (role === "RQ") body.arbSha256 = digest(signedArb);
    return body;
}

function openTrust(file, pin) {
    assert(isPin(pin),"R4_HANDOFF_TRUST_PIN");
    const trust = readCanonical(bytes(file,pin));
    assert.deepEqual(Object.keys(trust).sort(),["arbPublic","protocol","rqPublic"]);
    assert(trust.protocol === "DSG_R4_R11_F06_COMMON_TRUST_V1" && trust.arbPublic !== trust.rqPublic,
        "R4_HANDOFF_TRUST_SCOPE");
    const publicKeys = [trust.arbPublic,trust.rqPublic].map(encoded => {
        const key = crypto.createPublicKey({key:Buffer.from(encoded,"base64"),format:"der",type:"spki"});
        assert(key.asymmetricKeyType === "ed25519" && key.export({format:"der",type:"spki"}).toString("base64") === encoded);
        return key;
    });
    return {arb:publicKeys[0],rq:publicKeys[1]};
}

function request(scope, authorityDirectory, attestedTrustSha256) {
    const trust = openTrust(path.join(authorityDirectory,"COMMON-TRUST.json"),attestedTrustSha256);
    const arbPath = path.join(authorityDirectory,"COMMON-ARB.json");
    if (!fs.existsSync(arbPath))
        return {stage:"REQUEST_ARB", signingBody:canonical(reviewBody(scope,"ARB")), authorizesAction:false};
    const raw = bytes(arbPath);
    const receipt = readCanonical(raw);
    assert.deepEqual(Object.keys(receipt).sort(),["body","signature"],"R4_HANDOFF_ARB_PACKET");
    assert.deepEqual(receipt.body,reviewBody(scope,"ARB"),"R4_HANDOFF_ARB_SCOPE");
    const sig = Buffer.from(receipt.signature,"base64");
    assert(sig.length === 64 && sig.toString("base64") === receipt.signature &&
        crypto.verify(null,Buffer.from(canonical(receipt.body)),trust.arb,sig),"R4_HANDOFF_ARB_SIGNATURE");
    if (!fs.existsSync(path.join(authorityDirectory,"COMMON-RQ.json")))
        return {stage:"REQUEST_RQ", signingBody:canonical(reviewBody(scope,"RQ",raw)),authorizesAction:false};
    bytes(prepare,"0ca7ae3d11cb056a3b49da6346dfe207b657545f4e63c5d8c9f6c3a03c19dca1");
    const verified = require(prepare).assemble({candidate:common, authorityDirectory,attestedTrustSha256,
        f06SubjectFile:scope.f06SubjectFile,attestedF06SubjectSha256:scope.f06SubjectSha256,
        attestedCommonSubjectSha256:scope.subjectSha256});
    return {stage:"SIGNED_CURRENT_PREPARED_IN_MEMORY", summary:verified.summary,authorizesAction:false};
}

module.exports={loadStage,request};
if (require.main === module) {
    const [stageDirectory, commentId, commit, attestationSha256, authority, trustPin] = process.argv.slice(2);
    assert.equal(process.argv.length,8,"R4_HANDOFF_ARGS");
    assert.equal(require("node:os").hostname().toUpperCase(),"DSG-SHARED","R4_HANDOFF_HOST");
    assert(/^\d+$/.test(commentId) && /^[a-f0-9]{40}$/.test(commit) && isPin(attestationSha256),"R4_HANDOFF_ATTESTATION");
    const discovery = path.join(root,"BKL051-F06-Scoperta-Attestazione-20261209","individua.cjs");
    const acquisition = path.join(root,"BKL051-F06-Consegna-Fiducia-20261209","acquisisci.cjs");
    bytes(discovery,"7fd355f1098c21249c6da5e81cc2d28465c7414e81c3e7e2677a0811fcc4b02b");
    bytes(acquisition,"7b1ab40001ed9585c4bc0d35b2ad7029751865a69dd6c9ebb34fb560b509b5a8");
    const call = (file,args,timeout) => JSON.parse(execFileSync(process.execPath,[file,...args],{encoding:"utf8",timeout}));
    const found = call(discovery,[],70000);
    const expected = {commentId:Number(commentId),commit,attestationSha256};
    assert.equal(found.status,"CANDIDATE_TO_VERIFY","R4_HANDOFF_OWNER_ATTESTATION");
    for (const [key,value] of Object.entries(expected)) assert.equal(found.candidate[key],value,"R4_HANDOFF_OWNER_ATTESTATION");
    const verified = call(acquisition,[commentId,"O:/BKL051-M51-F06-candidata-revisione-20261204",
        "O:/BKL051-M51-F06-materiale-20261204/material.json","O:/BKL051-M51-F06-attestazione-trust-20261204/verifica.cjs"],130000);
    assert.equal(verified.protocol,"DSG_BKL051_F06_FREEZE_INPUT_V1");
    assert.equal(verified.receipt.status,"VERIFIED_INPUT_FOR_NEW_FREEZE");
    for (const [key,value] of Object.entries(expected)) assert.equal(verified.receipt[key],value,"R4_HANDOFF_ACQUISITION");
    const now = Date.now();
    assert(verified.receipt.expiresAtMs > now && isPin(verified.receipt.trustSha256),"R4_HANDOFF_ACQUISITION");
    const stage = loadStage(stageDirectory,{...expected,trustSha256:verified.receipt.trustSha256,now});
    console.log(JSON.stringify(request(stage,path.resolve(authority),trustPin)));
}
