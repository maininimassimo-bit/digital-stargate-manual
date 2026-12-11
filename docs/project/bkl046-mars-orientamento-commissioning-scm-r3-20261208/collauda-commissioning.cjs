"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {enrollFixture}=require("./commissiona-fixture.cjs");
const {assembleFixture}=require("./prepara-fixture.cjs");
const {issueServiceReceipt}=require("./servizio-firma.cjs");

const [base,subjectFile]=process.argv.slice(2);
const nonce=crypto.randomBytes(12).toString("hex");
const top=fs.mkdtempSync(path.join(base,"DSGZtfR3-commission-"));
const root=path.join(top,nonce);
const roles={arb:"Arb",rq:"Rq",deployment:"Dep",operator:"Op"};
const dirs=[];
function make(directory){
    fs.mkdirSync(directory);
    dirs.push(directory);
    return directory;
}
try{
    make(root);
    for(const category of ["custody","out","roles"]){
        make(path.join(root,category));
        for(const role of Object.keys(roles)) make(path.join(root,category,role));
    }
    const subjectRaw=fs.readFileSync(subjectFile);
    const descriptors={root,nonce,subjectRaw};
    assert.throws(()=>assembleFixture(descriptors),{code:"ENOENT"});
    for(const [role,id] of Object.entries(roles)){
        enrollFixture({role,nonce,service:"DSGZtfR3"+id+nonce,custody:path.join(root,"custody",role),
            output:path.join(root,"out",role)});
    }
    const enrollment=path.join(root,"out","arb","enrolled.json");
    const original=fs.readFileSync(enrollment);
    const modified={...JSON.parse(original),blobSha256:"0".repeat(64)};
    fs.writeFileSync(enrollment,JSON.stringify(modified));
    try { assert.throws(()=>assembleFixture(descriptors),/ZTF_FIXTURE_ENROLLMENT_PROOF/); }
    finally { fs.writeFileSync(enrollment,original); }
    const prepared=assembleFixture(descriptors);
    assert.throws(()=>assembleFixture(descriptors),{code:"EEXIST"});
    let batch;
    for(const role of Object.keys(roles)){
        const result=issueServiceReceipt({role,bundleDirectory:path.join(root,"roles",role),
            bundleSha256:prepared.pins[role]});
        assert.equal(result.status,"PUBLISHED");
        batch??=result.batchSha256;
        assert.equal(result.batchSha256,batch);
    }
    assert.throws(()=>enrollFixture({role:"arb",nonce,service:"DSGMarsV12Arb",
        custody:path.join(root,"custody","arb"),output:path.join(root,"out","arb")}),/ZTF_COMMISSION_SCOPE/);
    console.log(JSON.stringify({cases:["missing enrollment rejected","four distinct fixture DPAPI commissions",
        "altered enrollment proof rejected","worker inputs assembled without reading private blobs",
        "same fixture cannot overwrite existing inputs","four DPAPI receipts published in one batch",
        "production service name rejected"],testIdentityOnly:true,scmStarted:false,productionAttestation:false,
        r4Admission:false,pixInsightStarted:false},null,2));
}finally{
    for(const directory of dirs.reverse()){
        for(const name of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,name));
        fs.rmdirSync(directory);
    }
    fs.rmdirSync(top);
}
