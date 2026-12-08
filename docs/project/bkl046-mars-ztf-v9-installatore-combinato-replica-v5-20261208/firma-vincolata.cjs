"use strict";

const crypto=require("node:crypto");
const {canonical,issuePlan}=require("./prepara-ricevute.cjs");
const encode=value=>Buffer.from(canonical(value));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const PIN=/^[a-f0-9]{64}$/;
const ROLES=["arb","rq","deployment","operator"];

function need(condition, reason){
    if (!condition) throw Error(reason);
}

function canonicalObject(raw){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536,"ZTF_SIGN_INPUT");
    const value=JSON.parse(raw.toString("utf8"));
    need(value&&typeof value==="object"&&!Array.isArray(value)&&encode(value).equals(raw),"ZTF_SIGN_CANONICAL");
    return value;
}

function readPolicy(raw,pin,role){
    need(typeof pin==="string"&&PIN.test(pin)&&Buffer.isBuffer(raw)&&sha(raw)===pin,"ZTF_SIGN_POLICY_PIN");
    const policy=canonicalObject(raw);
    const names=["schema","role","attestation","reviewPins","enrollmentWindow","operatorWindow"];
    need(Object.keys(policy).length===names.length&&names.every(name=>Object.hasOwn(policy,name))&&
        policy.schema==="ZTF_ORIENTATION_SIGNER_POLICY_V1"&&ROLES.includes(role)&&policy.role===role,
        "ZTF_SIGN_POLICY_ROLE");
    need(policy.reviewPins&&Object.keys(policy.reviewPins).length===2&&
        ["ARB","RQ"].every(label=>typeof policy.reviewPins[label]==="string"&&PIN.test(policy.reviewPins[label])),
        "ZTF_SIGN_POLICY_REVIEWS");
    return policy;
}

function signBoundReceipt({role,policyRaw,installedPolicySha256,trustRaw,subjectRaw,attestation,
    reviewDecisionRaw,arbRaw,rqRaw,enrollmentRaw,now=Date.now(),openRoleKey}){
    const policy=readPolicy(policyRaw,installedPolicySha256,role);
    const plan=issuePlan({
        trustRaw,subjectRaw,attestation,expectedAttestation:policy.attestation,
        approvedDecisionSha256:policy.reviewPins,reviewDecisionRaw
    });
    let body;
    switch(role){
        case "arb": body=plan.arb(); break;
        case "rq": body=plan.rq(arbRaw); break;
        case "deployment": body=plan.enrollment(arbRaw,rqRaw,policy.enrollmentWindow,now); break;
        case "operator": {
            const expected=plan.enrollment(arbRaw,rqRaw,policy.enrollmentWindow,now);
            const envelope=canonicalObject(enrollmentRaw);
            need(encode(envelope.body).equals(expected),"ZTF_SIGN_ENROLLMENT_WINDOW");
            body=plan.operator(arbRaw,rqRaw,enrollmentRaw,policy.operatorWindow,now);
            break;
        }
    }
    const key=openRoleKey();
    need(key instanceof crypto.KeyObject&&key.type==="private"&&key.asymmetricKeyType==="ed25519",
        "ZTF_SIGN_KEY_TYPE");
    const trust=canonicalObject(trustRaw);
    const publicKey=crypto.createPublicKey(key);
    need(publicKey.export({format:"der",type:"spki"}).toString("base64")===trust[role],"ZTF_SIGN_KEY_MISMATCH");
    return encode({body:JSON.parse(body),signature:crypto.sign(null,body,key).toString("base64")});
}

module.exports={signBoundReceipt};
