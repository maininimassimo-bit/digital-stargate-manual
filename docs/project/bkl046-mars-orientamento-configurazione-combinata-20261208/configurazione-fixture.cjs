"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {openProbeAuthority}=require("./autorita-sonda.cjs");
const {directoryIdentity}=require("./consumo-sonda.cjs");
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const PIN=/^[a-f0-9]{64}$/;
const SUBJECT="fbce844c1f50bee0805ffdd030840171926cdf7187f9b8df0b2cc9564d23059b";
const LAB_NAME=/^[a-f0-9]{24}$/;
const CLAIM_NAME=/^BKL046-R3-QtClaim-[a-f0-9]{24}$/;
const ROLES={arb:"arbRaw",rq:"rqRaw",deployment:"enrollmentRaw",operator:"ownerRaw"};
const FIELDS=["launcherSha256","pixInsightSha256","r4ManifestSha256","frozenInputsSha256"];

function plainFile(file){
    const first=fs.lstatSync(file,{bigint:true});
    assert(first.isFile()&&first.nlink===1n&&first.size>0n&&first.size<=16384n&&
        fs.realpathSync.native(file).toLowerCase()===file.toLowerCase(),"ZTF_QT_FIXTURE_FILE");
    const id=stat=>[stat.dev,stat.ino,stat.birthtimeNs,stat.mtimeNs,stat.size].map(String).join(":");
    const handle=fs.openSync(file,"r");
    try {
        assert.equal(id(fs.fstatSync(handle,{bigint:true})),id(first),"ZTF_QT_FIXTURE_DRIFT");
        const raw=fs.readFileSync(handle);
        assert.equal(id(fs.fstatSync(handle,{bigint:true})),id(first),"ZTF_QT_FIXTURE_DRIFT");
        assert.equal(id(fs.lstatSync(file,{bigint:true})),id(first),"ZTF_QT_FIXTURE_DRIFT");
        return raw;
    }finally{fs.closeSync(handle);}
}

function stableDirectory(directory){
    assert(fs.realpathSync.native(directory).toLowerCase()===directory.toLowerCase(),"ZTF_QT_FIXTURE_DIRECTORY");
    return directoryIdentity(directory);
}

function fixtureConfiguration({labRoot,claimDirectory,batch,trustSha256,receiptHashes}){
    assert(typeof batch==="string"&&PIN.test(batch)&&typeof trustSha256==="string"&&PIN.test(trustSha256),
        "ZTF_QT_FIXTURE_PINS");
    assert(receiptHashes&&Object.keys(receiptHashes).length===4&&
        Object.keys(ROLES).every(role=>typeof receiptHashes[role]==="string"&&PIN.test(receiptHashes[role])),
        "ZTF_QT_FIXTURE_RECEIPT_PINS");
    assert(path.normalize(labRoot)===labRoot&&path.isAbsolute(labRoot)&&LAB_NAME.test(path.basename(labRoot)),
        "ZTF_QT_FIXTURE_ROOT");
    assert(path.normalize(claimDirectory)===claimDirectory&&/^O:\\/i.test(claimDirectory)&&
        CLAIM_NAME.test(path.basename(claimDirectory))&&
        path.basename(claimDirectory)==="BKL046-R3-QtClaim-"+path.basename(labRoot),
        "ZTF_QT_FIXTURE_CLAIM");
    const rootId=stableDirectory(labRoot);
    const claimIdentity=stableDirectory(claimDirectory);
    assert.deepEqual(fs.readdirSync(claimDirectory),[],"ZTF_QT_FIXTURE_CLAIM_NOT_NEW");

    const subjectRaw=plainFile(path.join(labRoot,"subject.json"));
    const trustRaw=plainFile(path.join(labRoot,"roles","arb","trust.json"));
    assert(sha(subjectRaw)===SUBJECT&&sha(trustRaw)===trustSha256,"ZTF_QT_FIXTURE_SUBJECT_TRUST");
    const subject=JSON.parse(subjectRaw);
    const installed=Object.fromEntries(FIELDS.map(name=>[name,subject[name]]));
    const receipts=Object.fromEntries(Object.entries(ROLES).map(([role,field])=>{
        const raw=plainFile(path.join(labRoot,"out",role,batch+".json"));
        assert.equal(sha(raw),receiptHashes[role],"ZTF_QT_FIXTURE_RECEIPT_DRIFT");
        return [field,raw];
    }));

    const untouched=()=>assert.fail("ZTF_QT_FIXTURE_STATE_CALLBACK");
    assert.ok(openProbeAuthority({
        trustRaw,subjectRaw,trustSha256,subjectSha256:SUBJECT,installed,...receipts,
        claimStore:{claim:untouched,bind:untouched,join:untouched},readLive:untouched,
        readPrepared:untouched,readCloseEvidence:untouched,readExitEvidence:untouched,signInsideVault:untouched
    }));
    assert.equal(stableDirectory(labRoot),rootId,"ZTF_QT_FIXTURE_ROOT_DRIFT");
    assert.equal(stableDirectory(claimDirectory),claimIdentity,"ZTF_QT_FIXTURE_CLAIM_DRIFT");
    const artifacts={trustRaw,subjectRaw,...receipts};
    const config=Object.fromEntries(Object.entries(artifacts).map(([field,data])=>[field,data.toString("base64")]));
    return {config:{...config,trustSha256,subjectSha256:SUBJECT,installed,claimDirectory,claimIdentity},
        ownerSha256:sha(receipts.ownerRaw),batch};
}

module.exports={fixtureConfiguration};
