"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");

const root="C:\\Program Files\\DSG-MARS-v12-Signer";
const expected={
    arb:"3212fdef251de034d9860b016592f876df72d38fb29099b08331cb3978c03120",
    rq:"30b5f63ea0e919c658a12d5c00eb352e975501a0a7fb7d1521c3d2e8d057ec8e",
    deployment:"40e99cae29a0878375a308bfd577836d86b5563890da9e90c1ef1de3ba751820",
    operator:"a58377cd95e0871954de2ffc01aa4a17b9cabc1ed6164598dc5f1d89206c8f09"
};
const commissioning="O:/BKL046-MARS-v13-Commissioning-Operatore-Lab-v6-20261206/commissioning-inattivo-1bf1e7d1514f4d548f55ceba1c24b889.json";
const verifier="O:/BKL046-MARS-v13-Vincolo-Operatore-20261206/verifica-operatore.cjs";
const subject="U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-V9-Soggetto-Canonico-R3-20261208/finali/subject.json";
const subjectPin="fbce844c1f50bee0805ffdd030840171926cdf7187f9b8df0b2cc9564d23059b";
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function spkiPin(encoded){
    const raw=Buffer.from(encoded,"base64");
    const publicKey=crypto.createPublicKey({key:raw,format:"der",type:"spki"});
    assert.equal(publicKey.asymmetricKeyType,"ed25519");
    assert.equal(publicKey.export({format:"der",type:"spki"}).toString("base64"),encoded);
    return sha(raw);
}

function main(output){
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),"DSG-SHARED");
    const subjectRaw=fs.readFileSync(subject);
    assert.equal(sha(subjectRaw),subjectPin);
    const operation=JSON.parse(subjectRaw).operation;
    assert.equal(operation,"BKL046_MARS_ZTF_ORIENTATION_ONLY");
    const records=Object.fromEntries(["arb","rq","issuer"].map(role=>{
        const json=JSON.parse(fs.readFileSync(path.join(root,"public",role,"key.json")));
        assert.equal(json.role,role);
        assert.equal(spkiPin(json.spki),json.spkiSha256);
        return [role,json.spki];
    }));
    const proof=fs.readFileSync(commissioning);
    const source=fs.readFileSync(verifier);
    assert.equal(sha(source),"654a69154aeac4f891789170d4fd7c05dc116ccadf37af3f08f24b6c97c7735e");
    const verifiedModule={exports:{}};
    vm.compileFunction(source.toString("utf8"),["require","module"])(require,verifiedModule);
    const operator=verifiedModule.exports.verifyCommissioning(proof);
    const trust={schema:"ZTF_ORIENTATION_ROLE_TRUST_V1",arb:records.arb,rq:records.rq,
                 deployment:records.issuer,operator};
    const fingerprints=Object.fromEntries(Object.keys(expected).map(role=>[role,spkiPin(trust[role])]));
    assert.deepEqual(fingerprints,expected);
    assert.equal(new Set(Object.values(fingerprints)).size,4);
    const raw=Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(trust).sort(
        ([left],[right])=>left<right?-1:left>right?1:0))));
    fs.mkdirSync(output);
    fs.writeFileSync(path.join(output,"trust.json"),raw,{flag:"wx"});
    const report={operation,subjectSha256:subjectPin,trustSha256:sha(raw),fingerprints,
        sourceAttestationComment:7456650595,operatorCommissioningSha256:sha(proof),
        legacyServicesAttestCommissioningOnly:true,orientationTrustAttested:false,
        signaturesProduced:false,servicesStarted:false,privateKeyRead:false,pixInsightStarted:false};
    fs.writeFileSync(path.join(output,"pin.json"),JSON.stringify(report,null,2)+"\n",{flag:"wx"});
    console.log(JSON.stringify(report));
}

main(process.argv[2]);
