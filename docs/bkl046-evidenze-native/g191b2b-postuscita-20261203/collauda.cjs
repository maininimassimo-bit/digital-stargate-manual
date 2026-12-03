const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {spawnSync} = require("node:child_process");

const [kit, work, python, numericalReceipt] = process.argv.slice(2);
const {createExitSigner, createReleaseCheck} = require(path.join(kit,"exit_receipt.cjs"));
const sha = data => crypto.createHash("sha256").update(data).digest("hex");
const bytes = value => Buffer.from(JSON.stringify(value));
const fixture = fs.readFileSync(numericalReceipt);
assert.equal(sha(fixture),"a79c653dcfb3e346e71ec80097106cb5e32ad8cde473f472955f0c9b56ab7d42");
const numeric = JSON.parse(fixture).assays[0].result;
const {privateKey, publicKey} = crypto.generateKeyPairSync("ed25519");
const peerPublic = publicKey.export({type:"spki",format:"der"}).toString("base64");
const operation = "BKL046_G191B2B_9661_DSG_SHARED_001";
const processIdentity = {pid:4321,creationFiletime:"134400000010000000",sessionId:1,windowId:"1234"};
const binding = {requestId:"51515151-5151-4151-9151-515151515151",
    reservation:"46464646-4646-4464-9464-464646464646",subjectSha256:"a".repeat(64),
    admissionBindingSha256:"b".repeat(64),inputManifestSha256:numeric.fixtureSha256};
const activeRecord = {protocol:"DSG_PI_SERIAL_V1",milestone:"BKL-046",operation,reservation:binding.reservation};
const active = bytes(activeRecord);
const original = Buffer.from('{"pid":4321,"creationFiletime":134400000010000000}');

function prepare(name) {
    const root=path.join(work,name), source=path.join(root,"products");
    fs.mkdirSync(root); fs.mkdirSync(source); fs.mkdirSync(path.join(source,"numerical"));
    const bound={...binding,pid:processIdentity.pid,creationFiletime:processIdentity.creationFiletime};
    const boundRaw=bytes(bound);
    const report=structuredClone(numeric);
    if (name==="alteredMetric") report.cases[0].longRate+=10;
    const output=bytes(report);
    const seal=bytes({schema:"BKL046_G191B2B_NUMERICAL_SEAL_V1",bindingSha256:sha(boundRaw),
        manifestSha256:sha(output),cases:4});
    fs.writeFileSync(path.join(source,"binding.json"),boundRaw,{flag:"wx"});
    fs.writeFileSync(path.join(source,"numerical-seal.json"),seal,{flag:"wx"});
    fs.writeFileSync(path.join(source,"numerical","uscite.json"),output,{flag:"wx"});
    const zip=path.join(root,"numerical.zip");
    const proc=spawnSync(python,["-I","-S","-B",path.join(kit,"freeze_outputs.py"),source,zip],
        {input:boundRaw,encoding:"utf8",timeout:10000,windowsHide:true});
    assert.equal(proc.status,0,proc.stderr || String(proc.error));
    const archive=fs.readFileSync(zip), receipt=JSON.parse(proc.stdout);
    assert.equal(receipt.archiveSha256,sha(archive));
    const context={...binding,operation,pixInsightSha256:"c".repeat(64),process:processIdentity,
        startedUtc:"2026-12-03T08:00:00Z",activeSha256:sha(active),originalSha256:sha(original),
        inventorySha256:sha(output),storageBindingSha256:sha(boundRaw),sealSha256:sha(seal)};
    return {archive,seal,context};
}

async function exercise(name) {
    const {archive,seal,context}=prepare(name);
    const bound=bytes(context), frame=Buffer.from("Synthetic captured frame");
    const marker=["DSG_BKL046_G191B2B_TERMINAL_V1",binding.requestId,binding.reservation,
        binding.subjectSha256,binding.admissionBindingSha256,context.inventorySha256].join(" ");
    const consoleBytes=Buffer.from(name==="duplicateMarker"?marker+"\n"+marker:marker);
    const observed={...binding,...processIdentity,captureSha256:sha(frame),consoleSha256:sha(consoleBytes)};
    const signer=createExitSigner({context,contextBytes:bound,privateKey,expectedPublic:peerPublic});
    const confirm=()=>signer.confirmTerminal({consoleBytes,frameBytes:frame,sealBytes:seal,observed});
    if (name==="duplicateMarker"){
        assert.throws(confirm,/EXACT_CONSOLE_MARKER/);
        return {name,releases:0,stage:"console-refused"};
    }
    confirm();
    const exit={...binding,...processIdentity,code:0,normalClose:true,sameHandle:true,
        closedUtc:"2026-12-03T08:00:02Z",exitedUtc:"2026-12-03T08:00:03Z",
        captureSha256:sha(frame),sealSha256:sha(seal)};
    if (name==="wrongChild") exit.pid+=1;
    const issue=()=>signer.issue({exit,archive,failurePresent:false,
        sealedUtc:"2026-12-03T08:00:01Z",observedUtc:"2026-12-03T08:00:04Z",
        registry:{originalParentStillOwned:true,reservationStillHeld:true,
            activeSha256:sha(active),originalSha256:sha(original)}});
    if (name==="wrongChild" || name==="alteredMetric"){
        assert.throws(issue,name==="wrongChild"?/OWNED_EXIT/:/G191_EXIT_NUMERIC/);
        return {name,releases:0,stage:"signature-refused"};
    }
    const packet=issue();
    const sentArchive=Buffer.from(archive);
    if (name==="changedArchive") sentArchive[80]^=1;
    if (name==="forgedSignature") packet.signature=Buffer.alloc(64).toString("base64");
    let releases=0;
    const release=createReleaseCheck({contextBytes:bound,peerPublic,
        readHeldRecords:async()=>({active,original:name==="changedOriginal"?Buffer.from("{}"):original,released:null}),
        sendRelease:async request=>{
            ++releases; assert.deepEqual(request,{command:"RELEASE"});
            if(name==="lostAck") throw Error("NO_ACK");
            return {status:"LEASE_RELEASED"};
        },
        readReleasedRecords:async()=>({active:null,original,released:name==="missingReadback"?null:
            bytes({...activeRecord,parentExitCode:0,releasedUTC:"2026-12-03T08:00:05Z"})}),
    });
    const args={packet,archive:sentArchive};
    if(name==="success"){
        const result=await release(args);
        assert.equal(result.status,"LEASE_RELEASED");
        assert.match(result.commonReceiptSha256,/^[a-f0-9]{64}$/);
    } else {
        const errors={changedArchive:/ARCHIVE_MEMBER/,forgedSignature:/SIGNATURE/,changedOriginal:/HELD_BYTES/,
            lostAck:/NO_ACK/,missingReadback:/READBACK_MISSING/};
        await assert.rejects(release(args),errors[name]);
    }
    await assert.rejects(release(args),/RELEASE_ALREADY_ATTEMPTED/);
    assert.equal(releases,["success","lostAck","missingReadback"].includes(name)?1:0);
    return {name,releases,stage:name==="success"?"receipt-verified":"release-check-refused"};
}

(async()=>{
    const cases=[];
    for (const name of ["success","duplicateMarker","wrongChild","alteredMetric","changedArchive",
        "forgedSignature","changedOriginal","lostAck","missingReadback"])
        cases.push(await exercise(name));
    console.log(JSON.stringify({emulatedRegistry:true,nativeAdmission:false,pixInsightStarted:false,cases}));
})().catch(error=>{console.error(error);process.exitCode=1;});
