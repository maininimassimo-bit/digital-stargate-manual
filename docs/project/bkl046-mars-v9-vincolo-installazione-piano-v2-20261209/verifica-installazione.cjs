"use strict";

const crypto = require("node:crypto");
const OPERATION = "BKL046_MARS_ZTF_ORIENTATION_ONLY";
const SERVICE = "DSGMarsV13Operator";
const ROOT = "C:\\Program Files\\DSG-MARS-v13-OperatorSigner\\orientation";
const PYTHON = "C:\\Program Files\\DSG-MARS-v12-Signer\\python\\python.exe";
const ROLE_NAMES = ["arb", "rq", "deployment", "operator"];
const PIN = /^[a-f0-9]{64}$/;
const DAY_MS = 86400000;

const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");

function need(condition, reason) {
    if (!condition) throw Error(reason);
}

function canonical(value) {
    if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
    if (value !== null && typeof value === "object") {
        return "{" + Object.keys(value).sort().map(key => JSON.stringify(key) + ":" + canonical(value[key])).join(",") + "}";
    }
    return JSON.stringify(value);
}

function parse(bytes) {
    need(Buffer.isBuffer(bytes) && bytes.length > 0 && bytes.length <= 65536, "SCM_INSTALL_BYTES");
    const value = JSON.parse(bytes.toString("utf8"));
    need(Buffer.from(canonical(value)).equals(bytes), "SCM_INSTALL_CANONICAL");
    return value;
}

function fields(body, keys) {
    need(body && typeof body === "object" && !Array.isArray(body) &&
         Object.keys(body).length === keys.length && keys.every(key => Object.hasOwn(body, key)), "SCM_INSTALL_FIELDS");
}

function same(body, expected, reason) {
    need(Object.entries(expected).every(([key, value]) => body[key] === value), reason);
}

function decode(encoded) {
    need(typeof encoded === "string" && encoded.length <= 87384, "SCM_INSTALL_ENCODING");
    const raw = Buffer.from(encoded, "base64");
    need(raw.toString("base64") === encoded, "SCM_INSTALL_ENCODING");
    return raw;
}

function key(encoded) {
    const publicKey = crypto.createPublicKey({key: decode(encoded), type: "spki", format: "der"});
    need(publicKey.asymmetricKeyType === "ed25519" &&
         publicKey.export({type: "spki", format: "der"}).toString("base64") === encoded, "SCM_INSTALL_KEY");
    return publicKey;
}

function signed(raw, publicKey) {
    const envelope = parse(raw);
    fields(envelope, ["body", "signature"]);
    const signature = decode(envelope.signature);
    need(signature.length === 64 && crypto.verify(null, Buffer.from(canonical(envelope.body)),
         publicKey, signature), "SCM_INSTALL_SIGNATURE");
    return envelope.body;
}

function imagePath(binding) {
    const pins = ["bootstrapSha256", "loaderSha256", "manifestSha256", "planSha256", "trustSha256"]
        .map(name => binding[name]);
    need(pins.every(value => typeof value === "string" && PIN.test(value)), "SCM_INSTALL_PIN");
    const command = "import hashlib,sys;from pathlib import Path;p=Path(sys.argv.pop(1));s=p.read_bytes();assert hashlib.sha256(s).hexdigest()==sys.argv.pop(1);exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})";
    return '"' + PYTHON + '" -I -S -B -c "' + command + '" "' + ROOT + '\\avvio-protetto.py" ' + pins.join(" ");
}

function verify({bootstrapRaw, loaderRaw, manifestRaw, planRaw, trustRaw, interactiveRaw,
                 interactivePlanRaw, expectedTrustSha256,
                 expectedSubjectSha256, reviewArb, reviewRq, deployment, configuredImagePath}, now = Date.now()) {
    need(typeof expectedTrustSha256 === "string" && PIN.test(expectedTrustSha256) &&
         typeof expectedSubjectSha256 === "string" && PIN.test(expectedSubjectSha256) &&
         sha(trustRaw) === expectedTrustSha256, "SCM_INSTALL_EXTERNAL_TRUST");
    const trust = parse(trustRaw);
    fields(trust, ["schema", ...ROLE_NAMES]);
    need(trust.schema === "ZTF_ORIENTATION_ROLE_TRUST_V1" &&
         new Set(ROLE_NAMES.map(role => trust[role])).size === ROLE_NAMES.length, "SCM_INSTALL_TRUST");
    const keys = Object.fromEntries(ROLE_NAMES.map(role => [role, key(trust[role])]));
    const plan = parse(planRaw);
    need(plan.schema === "ZTF_ORIENTATION_SCM_PLAN_V1" && plan.configuration, "SCM_INSTALL_PLAN");
    const interactivePlan = parse(interactivePlanRaw);
    need(sha(interactiveRaw)===plan.interactiveLauncherSha256 &&
         sha(interactivePlanRaw)===plan.interactivePlanSha256 &&
         interactivePlan.schema==="ZTF_ORIENTATION_INTERACTIVE_PLAN_V2", "SCM_INSTALL_INTERACTIVE_BIND");
    const config = plan.configuration;
    const subjectRaw = decode(config.subjectRaw);
    const subject = parse(subjectRaw);
    fields(subject, ["schema", "operation", "host", "qualification", "launcherSha256", "pixInsightSha256",
        "r4ManifestSha256", "frozenInputsSha256"]);
    same(subject, {schema:"ZTF_ORIENTATION_SUBJECT_V1", operation:OPERATION, host:"DSG-SHARED",
         qualification:"READ_ONLY_ORIENTATION"}, "SCM_INSTALL_SUBJECT");
    need([subject.launcherSha256, subject.pixInsightSha256, subject.r4ManifestSha256,
          subject.frozenInputsSha256].every(value => typeof value === "string" && PIN.test(value)) &&
         subject.launcherSha256 === sha(manifestRaw) && sha(subjectRaw) === expectedSubjectSha256 && config.subjectSha256 === expectedSubjectSha256 &&
         config.trustSha256 === expectedTrustSha256 && decode(config.trustRaw).equals(trustRaw), "SCM_INSTALL_PLAN_BIND");
    const proposalRaw=decode(interactivePlan.r4Proposal);
    need(proposalRaw.length<=16384 && PIN.test(interactivePlan.r4ProposalSha256) &&
         sha(proposalRaw)===interactivePlan.r4ProposalSha256,"SCM_INSTALL_R4_PROPOSAL_PIN");
    const proposal=parse(proposalRaw);
    same(proposal,{schema:"BKL046_MARS_ZTF_R4_REBIND_REVIEW_PROPOSAL_V1",host:subject.host,
        operation:subject.operation,qualification:subject.qualification,
        frozenInputsSha256:subject.frozenInputsSha256,pixInsightSha256:subject.pixInsightSha256,
        manifestSha256:subject.r4ManifestSha256,requiresScientificLauncherFreeze:true,
        authorizesAdmission:false},"SCM_INSTALL_R4_PROPOSAL_SCOPE");
    need([proposal.currentSha256,proposal.commonSubjectSha256,proposal.coordinatorSha256,
          proposal.machinePolicySha256,proposal.argvSha256].every(value=>typeof value==="string"&&PIN.test(value)),
         "SCM_INSTALL_R4_PROPOSAL_SCOPE");
    const manifest = parse(manifestRaw);
    need(manifest.schema === "ZTF_ORIENTATION_SCM_PACKAGE_V1" &&
         Array.isArray(manifest.files) && manifest.files.length > 0, "SCM_INSTALL_MANIFEST");

    const scope = {
        operation: OPERATION, host: "DSG-SHARED", service: SERVICE, subjectSha256: expectedSubjectSha256,
        trustSha256: expectedTrustSha256, bootstrapSha256: sha(bootstrapRaw), loaderSha256: sha(loaderRaw),
        manifestSha256: sha(manifestRaw), planSha256: sha(planRaw),
        interactiveLauncherSha256:sha(interactiveRaw), interactivePlanSha256:sha(interactivePlanRaw)
    };
    const exactImagePath = imagePath(scope);
    need(exactImagePath === configuredImagePath, "SCM_INSTALL_IMAGE_PATH");
    const binding = {...scope, imagePathSha256: sha(Buffer.from(exactImagePath, "utf8"))};
    const arb = signed(reviewArb, keys.arb);
    const rq = signed(reviewRq, keys.rq);
    const review = {...binding, schema:"ZTF_ORIENTATION_SCM_INSTALL_REVIEW_V1", decision:"APPROVED"};
    fields(arb, [...Object.keys(review), "role"]);
    fields(rq, [...Object.keys(review), "role", "arbSha256"]);
    same(arb, {...review, role:"ARB"}, "SCM_INSTALL_ARB");
    same(rq, {...review, role:"RQ", arbSha256:sha(reviewArb)}, "SCM_INSTALL_RQ");

    const mandate = signed(deployment, keys.deployment);
    const grant = {...binding, schema:"ZTF_ORIENTATION_SCM_INSTALL_MANDATE_V1",
        action:"CONFIGURE_ORIENTATION_SERVICE", arbSha256:sha(reviewArb), rqSha256:sha(reviewRq)};
    fields(mandate, [...Object.keys(grant), "notBeforeMs", "expiresAtMs"]);
    same(mandate, grant, "SCM_INSTALL_MANDATE");
    need([now, mandate.notBeforeMs, mandate.expiresAtMs].every(Number.isSafeInteger) &&
         mandate.notBeforeMs > 0 && mandate.notBeforeMs <= now && now < mandate.expiresAtMs &&
         mandate.expiresAtMs - mandate.notBeforeMs <= DAY_MS, "SCM_INSTALL_MANDATE_TIME");
    return Object.freeze(binding);
}

module.exports = {canonical, imagePath, verify};

