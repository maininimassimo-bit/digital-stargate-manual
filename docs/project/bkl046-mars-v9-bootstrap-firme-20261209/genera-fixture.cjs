"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const [manifestPin, directory, scenario] = process.argv.slice(2);
assert(["valid", "expired"].includes(scenario));
assert.equal(path.normalize(directory), directory);
assert.match(directory, /^O:\\/i);
const row = fs.lstatSync(directory,{bigint:true});
const claimIdentity = [row.dev,row.ino,row.birthtimeNs].map(String).join(":");
function canonical(value) {
    if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
    if (value !== null && typeof value === "object")
        return "{" + Object.keys(value).sort().map(key => JSON.stringify(key) + ":" + canonical(value[key])).join(",") + "}";
    return JSON.stringify(value);
}
const encode = value => Buffer.from(canonical(value));
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const roles = ["arb","rq","deployment","operator"];
const keys = Object.fromEntries(roles.map(role => [role,crypto.generateKeyPairSync("ed25519")]));
const pubs = Object.fromEntries(roles.map(role => [role,
    keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64")]));
const sign = (body,role) => encode({body,
    signature:crypto.sign(null,encode(body),keys[role].privateKey).toString("base64")});
const trustRaw = encode({schema:"ZTF_ORIENTATION_ROLE_TRUST_V1",...pubs});
const operation = "BKL046_MARS_ZTF_ORIENTATION_ONLY";
const installed = {launcherSha256:manifestPin, pixInsightSha256:"0".repeat(64),
    r4ManifestSha256:"1".repeat(64), frozenInputsSha256:"2".repeat(64)};
const subjectRaw = encode({schema:"ZTF_ORIENTATION_SUBJECT_V1",operation,host:"DSG-SHARED",
    qualification:"READ_ONLY_ORIENTATION",...installed});
const subjectSha256 = sha(subjectRaw);
const approval = {schema:"ZTF_ORIENTATION_REVIEW_V1",operation,subjectSha256,decision:"APPROVED"};
const arbRaw = sign({...approval,role:"ARB"},"arb");
const rqRaw = sign({...approval,role:"RQ",arbSha256:sha(arbRaw)},"rq");
const now = Date.now();
const times = {notBeforeMs:now-60000,expiresAtMs:scenario==="expired"?now-10000:now+60000};
const sessionNonce = "4".repeat(32);
const enrollmentRaw = sign({schema:"ZTF_ORIENTATION_ENROLLMENT_V1",operation,sessionNonce,subjectSha256,
    arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),operatorPublic:pubs.operator,...times},"deployment");
const ownerRaw = sign({schema:"ZTF_ORIENTATION_OPERATOR_GRANT_V1",operation,sessionNonce,enrollmentSha256:sha(enrollmentRaw),
    maxStarts:1,actions:["ACQUIRE","START_ORIENTATION_PROBE","CLOSE_ORIENTATION_PROBE","RELEASE_ORIENTATION_PROBE"],...times},"operator");
const packets = {trustRaw,subjectRaw,arbRaw,rqRaw,enrollmentRaw,ownerRaw};
const config = Object.fromEntries(Object.entries(packets).map(([name,value]) => [name,value.toString("base64")]));
console.log(JSON.stringify({...config,trustSha256:sha(trustRaw),subjectSha256,installed,claimDirectory:directory,claimIdentity}));
