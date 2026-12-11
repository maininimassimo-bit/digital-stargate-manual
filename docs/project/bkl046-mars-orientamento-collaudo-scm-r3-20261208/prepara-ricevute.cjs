"use strict";

const crypto=require("node:crypto");
const OP="BKL046_MARS_ZTF_ORIENTATION_ONLY";
const HOST="DSG-SHARED";
const PIN=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const DAY=86400000;
const ROLES=["arb","rq","deployment","operator"];
const ACTIONS=["ACQUIRE","START_ORIENTATION_PROBE","CLOSE_ORIENTATION_PROBE","RELEASE_ORIENTATION_PROBE"];
const TITLE="ATTESTO LE QUATTRO CHIAVI PUBBLICHE BKL-046 MARS/ZTF R3";
const ISSUE="https://api.github.com/repos/maininimassimo-bit/digital-stargate-manual/issues/659";
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function need(condition, reason){
    if (!condition) throw Error(reason);
}

function canonical(value){
    if (Array.isArray(value)) return "["+value.map(canonical).join(",")+"]";
    if (value!==null&&typeof value==="object")
        return "{"+Object.keys(value).sort().map(key=>JSON.stringify(key)+":"+canonical(value[key])).join(",")+"}";
    return JSON.stringify(value);
}

const encode=value=>Buffer.from(canonical(value));

function parse(raw){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536,"ZTF_EMIT_RAW");
    const body=JSON.parse(raw.toString("utf8"));
    need(encode(body).equals(raw),"ZTF_EMIT_CANONICAL");
    return body;
}

function fields(body, keys, reason){
    need(body&&typeof body==="object"&&!Array.isArray(body)&&Object.keys(body).length===keys.length&&
         keys.every(key=>Object.hasOwn(body,key)),reason);
}

function verifyBody(body, expected, reason){
    need(encode(body).equals(encode(expected)),reason);
}

function key(spki){
    const raw=Buffer.from(spki,"base64");
    const publicKey=crypto.createPublicKey({key:raw,format:"der",type:"spki"});
    need(publicKey.asymmetricKeyType==="ed25519"&&publicKey.export({format:"der",type:"spki"}).toString("base64")===spki,
         "ZTF_EMIT_KEY");
    return {publicKey,fingerprint:sha(raw)};
}

function validateInputs(trustRaw, subjectRaw){
    const trust=parse(trustRaw), subject=parse(subjectRaw);
    fields(trust,["schema",...ROLES],"ZTF_EMIT_TRUST");
    need(trust.schema==="ZTF_ORIENTATION_ROLE_TRUST_V1"&&new Set(ROLES.map(role=>trust[role])).size===4,
         "ZTF_EMIT_TRUST");
    fields(subject,["schema","host","operation","qualification","launcherSha256","pixInsightSha256",
        "r4ManifestSha256","frozenInputsSha256"],"ZTF_EMIT_SUBJECT");
    need(subject.schema==="ZTF_ORIENTATION_SUBJECT_V1"&&subject.host===HOST&&subject.operation===OP&&
         subject.qualification==="READ_ONLY_ORIENTATION"&&
         Object.entries(subject).every(([name,value])=>!name.endsWith("Sha256")||(typeof value==="string"&&PIN.test(value))),
         "ZTF_EMIT_SUBJECT");
    const keys=Object.fromEntries(ROLES.map(role=>[role,key(trust[role])]));
    return {trust,subject,keys};
}

function verifyAttestation({comment, commentId, trustRaw, subjectRaw}){
    const inputs=validateInputs(trustRaw,subjectRaw);
    need(Number.isSafeInteger(commentId)&&commentId>0&&comment.id===commentId&&comment.issue_url===ISSUE&&
         comment.user?.id===304545711&&comment.user.login==="maininimassimo-bit"&&
         comment.author_association==="OWNER"&&typeof comment.body==="string","ZTF_EMIT_ATTESTER");
    const body=comment.body.trim().split(/\r?\n/);
    const expected=[TITLE,"host="+HOST,"operation="+OP,"subjectSha256="+sha(subjectRaw),
        "trustSha256="+sha(trustRaw),...ROLES.map(role=>role+"SpkiSha256="+inputs.keys[role].fingerprint)];
    need(body.length===expected.length&&expected.every((line,i)=>line===body[i]),"ZTF_EMIT_ATTESTATION");
    return Object.freeze({commentId,trustSha256:sha(trustRaw),subjectSha256:sha(subjectRaw),
        commentBodySha256:sha(Buffer.from(comment.body,"utf8"))});
}

function verifySignature(raw, publicKey, expected){
    const envelope=parse(raw);
    fields(envelope,["body","signature"],"ZTF_EMIT_RECEIPT_FIELDS");
    const signature=Buffer.from(envelope.signature,"base64");
    need(signature.length===64&&signature.toString("base64")===envelope.signature&&
         crypto.verify(null,encode(envelope.body),publicKey,signature),"ZTF_EMIT_RECEIPT_SIGNATURE");
    verifyBody(envelope.body,expected,"ZTF_EMIT_RECEIPT_SCOPE");
    return envelope.body;
}

function issuePlan({trustRaw,subjectRaw,attestation,expectedAttestation,approvedDecisionSha256,reviewDecisionRaw}){
    const inputs=validateInputs(trustRaw,subjectRaw);
    need(expectedAttestation&&attestation&&Number.isSafeInteger(expectedAttestation.commentId)&&
         expectedAttestation.commentId>0&&PIN.test(expectedAttestation.commentBodySha256)&&
         expectedAttestation.trustSha256===sha(trustRaw)&&expectedAttestation.subjectSha256===sha(subjectRaw),
         "ZTF_EMIT_ATTESTATION_PIN");
    verifyBody(attestation,expectedAttestation,"ZTF_EMIT_ATTESTATION_PIN");
    const common={schema:"ZTF_ORIENTATION_REVIEW_V1",operation:OP,subjectSha256:sha(subjectRaw),decision:"APPROVED"};
    const arb={...common,role:"ARB"};
    const rq=arbRaw=>({...common,role:"RQ",arbSha256:sha(arbRaw)});
    function decision(role){
        const raw=reviewDecisionRaw[role];
        need(PIN.test(approvedDecisionSha256[role])&&Buffer.isBuffer(raw)&&
             sha(raw)===approvedDecisionSha256[role],"ZTF_EMIT_DECISION_PIN");
        const body=parse(raw);
        verifyBody(body,{schema:"ZTF_ORIENTATION_PROTECTED_DECISION_V1",role,decision:"APPROVED",
            subjectSha256:common.subjectSha256,launcherSha256:inputs.subject.launcherSha256},
            "ZTF_EMIT_DECISION_SCOPE");
    }
    function checkReviews(arbRaw,rqRaw){
        verifySignature(arbRaw,inputs.keys.arb.publicKey,arb);
        verifySignature(rqRaw,inputs.keys.rq.publicKey,rq(arbRaw));
    }
    function time(notBeforeMs,expiresAtMs,now){
        need([notBeforeMs,expiresAtMs,now].every(Number.isSafeInteger)&&notBeforeMs>0&&
             notBeforeMs<=now&&now<expiresAtMs&&expiresAtMs-notBeforeMs<=DAY,"ZTF_EMIT_TIME");
    }
    function enrollment(arbRaw,rqRaw,window,now){
        checkReviews(arbRaw,rqRaw);
        fields(window,["sessionNonce","notBeforeMs","expiresAtMs"],"ZTF_EMIT_WINDOW");
        need(typeof window.sessionNonce==="string"&&NONCE.test(window.sessionNonce),"ZTF_EMIT_NONCE");
        time(window.notBeforeMs,window.expiresAtMs,now);
        return {schema:"ZTF_ORIENTATION_ENROLLMENT_V1",operation:OP,subjectSha256:common.subjectSha256,
            arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),operatorPublic:inputs.trust.operator,...window};
    }
    return Object.freeze({
        arb(){decision("ARB");return encode(arb);},
        rq(arbRaw){
            decision("RQ");
            verifySignature(arbRaw,inputs.keys.arb.publicKey,arb);
            return encode(rq(arbRaw));
        },
        enrollment(arbRaw,rqRaw,window,now=Date.now()){
            return encode(enrollment(arbRaw,rqRaw,window,now));
        },
        operator(arbRaw,rqRaw,enrollmentRaw,window,now=Date.now()){
            const issued=parse(enrollmentRaw).body;
            const expected=enrollment(arbRaw,rqRaw,
                {sessionNonce:issued.sessionNonce,notBeforeMs:issued.notBeforeMs,expiresAtMs:issued.expiresAtMs},now);
            verifySignature(enrollmentRaw,inputs.keys.deployment.publicKey,expected);
            fields(window,["notBeforeMs","expiresAtMs"],"ZTF_EMIT_WINDOW");
            time(window.notBeforeMs,window.expiresAtMs,now);
            need(window.notBeforeMs>=issued.notBeforeMs&&window.expiresAtMs<=issued.expiresAtMs,"ZTF_EMIT_GRANT_WINDOW");
            return encode({schema:"ZTF_ORIENTATION_OPERATOR_GRANT_V1",operation:OP,
                sessionNonce:issued.sessionNonce,enrollmentSha256:sha(enrollmentRaw),maxStarts:1,actions:ACTIONS,...window});
        }
    });
}

module.exports={verifyAttestation,issuePlan,canonical};
