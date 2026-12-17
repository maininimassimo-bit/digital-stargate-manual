"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {canonical}=require("./prepara-ricevute.cjs");

const roles={arb:"Arb",rq:"Rq",deployment:"Dep",operator:"Op"};
const encode=value=>Buffer.from(canonical(value));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const PIN=/^[a-f0-9]{64}$/;

function readPublicEnrollment(root,nonce,role){
    const record=JSON.parse(fs.readFileSync(path.join(root,"out",role,"enrolled.json"),"utf8"));
    const service="DSGZtfR3"+roles[role]+nonce;
    assert(record.schema==="ZTF_ORIENTATION_SCM_FIXTURE_KEY_V1"&&record.role===role&&record.nonce===nonce&&
        record.service===service&&typeof record.blobSha256==="string"&&PIN.test(record.blobSha256),
        "ZTF_FIXTURE_ENROLLMENT_BINDING");
    const key=crypto.createPublicKey({key:Buffer.from(record.spki,"base64"),format:"der",type:"spki"});
    const message=Buffer.from(["ZTF_R3_SCM_FIXTURE",nonce,role,service,record.blobSha256].join("|"));
    assert(key.asymmetricKeyType==="ed25519"&&key.export({format:"der",type:"spki"}).toString("base64")===record.spki&&
        crypto.verify(null,message,key,Buffer.from(record.signature,"base64")),"ZTF_FIXTURE_ENROLLMENT_PROOF");
    return record;
}

function assembleFixture({root,nonce,subjectRaw,now=Date.now()}){
    assert(/^[a-f0-9]{24}$/.test(nonce)&&path.basename(path.resolve(root))===nonce,"ZTF_FIXTURE_ROOT");
    assert.equal(sha(subjectRaw),"fbce844c1f50bee0805ffdd030840171926cdf7187f9b8df0b2cc9564d23059b");
    const subject=JSON.parse(subjectRaw);
    const subjectSha256=sha(subjectRaw);
    const keys=Object.keys(roles);
    const enrollment=Object.fromEntries(keys.map(role=>[role,readPublicEnrollment(root,nonce,role)]));
    assert.equal(new Set(Object.values(enrollment).map(record=>record.spki)).size,4,"ZTF_FIXTURE_KEY_REUSE");
    const trustRaw=encode({schema:"ZTF_ORIENTATION_ROLE_TRUST_V1",
        ...Object.fromEntries(keys.map(role=>[role,enrollment[role].spki]))});
    const trustSha256=sha(trustRaw);
    const body=[
        "ATTESTO LE QUATTRO CHIAVI PUBBLICHE BKL-046 MARS/ZTF R3","host=DSG-SHARED",
        "operation="+subject.operation,"subjectSha256="+subjectSha256,"trustSha256="+trustSha256,
        ...keys.map(role=>role+"SpkiSha256="+sha(Buffer.from(enrollment[role].spki,"base64")))
    ].join("\n");
    // Synthetic GitHub response for the test only. The key store and service names cannot address production.
    const commentId=1;
    const comment={id:commentId,user:{id:304545711,login:"maininimassimo-bit"},author_association:"OWNER",
        issue_url:"https://api.github.com/repos/maininimassimo-bit/digital-stargate-manual/issues/659",body};
    const attestation={commentId,trustSha256,subjectSha256,commentBodySha256:sha(Buffer.from(body))};
    const decisions=Object.fromEntries(["ARB","RQ"].map(role=>[role,encode({
        schema:"ZTF_ORIENTATION_PROTECTED_DECISION_V1",role,decision:"APPROVED",
        subjectSha256,launcherSha256:subject.launcherSha256
    })]));
    const reviewPins=Object.fromEntries(Object.entries(decisions).map(([role,raw])=>[role,sha(raw)]));
    const enrollmentWindow={sessionNonce:crypto.randomBytes(16).toString("hex"),
        notBeforeMs:now-1000,expiresAtMs:now+900000};
    const operatorWindow={notBeforeMs:now-1000,expiresAtMs:now+600000};
    const pins={};
    for(const role of keys){
        const directory=path.join(root,"roles",role);
        const files={
            "policy.json":encode({schema:"ZTF_ORIENTATION_SIGNER_POLICY_V1",role,attestation,reviewPins,
                enrollmentWindow,operatorWindow}),
            "subject.json":subjectRaw,"trust.json":trustRaw,"comment.json":encode(comment),
            "arb-decision.json":decisions.ARB,"rq-decision.json":decisions.RQ
        };
        const descriptor=encode({
            schema:"ZTF_ORIENTATION_WINDOWS_ISSUER_V1",role,commentId,
            outputRoot:path.join(root,"out"),vaultBlob:path.join(root,"custody",role,"fixture.dpapi"),
            vaultBlobSha256:enrollment[role].blobSha256,
            inputSha256:Object.fromEntries(Object.entries(files).map(([name,raw])=>[name,sha(raw)]))
        });
        for(const [name,raw] of Object.entries({...files,"worker.json":descriptor})){
            fs.writeFileSync(path.join(directory,name),raw,{flag:"wx"});
        }
        pins[role]=sha(descriptor);
    }
    return {pins,subjectSha256,trustSha256,nonce,productionAttestation:false};
}

if(require.main===module){
    const [root,nonce,subjectFile]=process.argv.slice(2);
    assert(process.argv.length===5&&path.join("C:/Program Files/DSG-MARS-ZTF-R3-Lab",nonce).toLowerCase()===
        path.resolve(root).toLowerCase(),"ZTF_FIXTURE_CONTROLLER_ROOT");
    console.log(JSON.stringify(assembleFixture({root,nonce,subjectRaw:fs.readFileSync(subjectFile)})));
}

module.exports={assembleFixture};
