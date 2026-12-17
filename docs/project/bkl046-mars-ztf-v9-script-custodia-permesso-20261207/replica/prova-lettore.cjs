"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {bindTerminalReader}=require("./lettore.cjs");
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const ordered=x=>x===null||typeof x!=="object"?x:Array.isArray(x)?x.map(ordered):
    Object.fromEntries(Object.keys(x).sort().map(key=>[key,ordered(x[key])]));
const encode=x=>JSON.stringify(ordered(x));
let body="";
process.stdin.setEncoding("utf8");
process.stdin.on("data",chunk=>body+=chunk);
process.stdin.once("end",()=>{
    const parent=JSON.parse(body), original=JSON.parse(parent.packet);
    const configuration=parent.configuration;
    let live=true;
    const setup=(packet=parent.packet,options={})=>bindTerminalReader(()=>packet,
        {...configuration,packetSha256:hash(packet),assertCurrent:()=>live,...options});
    const read=setup();
    const attestation=read();
    assert.equal(attestation.receiptSha256,hash(original.receipt));
    assert.equal(attestation.receiptReadSha256,hash(original.readback));
    assert.equal(attestation.continuationStartSha256,hash(original.continuation));
    assert.equal(attestation.readbackVerified,true);
    const mutate=(field,key,value)=>{
        const tag=JSON.parse(original[field]);tag[key]=value;
        return encode({...original,[field]:encode(tag)});
    };
    assert.throws(setup(mutate("readback","receiptSha256","0".repeat(64))),/M20_READER_READBACK/);
    assert.throws(setup(mutate("receipt","claimSha256","0".repeat(64))),/M20_READER_RECEIPT/);
    assert.throws(setup(mutate("claim","invocation","foreign")),/M20_READER_CLAIM/);
    assert.throws(setup(mutate("continuation","reservation","foreign")),/M20_READER_CONTINUATION/);
    assert.throws(setup(mutate("receipt","outcome","INCONCLUSIVE_MISSING_DIAGNOSTIC")),/M20_READER_TERMINAL_OUTCOME/);
    assert.throws(setup(encode({...original,pid:original.pid+1})),/M20_READER_ORIGINAL/);
    assert.throws(setup(parent.packet,{packetSha256:"0".repeat(64)}),/M20_READER_PACKET_PIN/);
    assert.throws(setup(encode({...original,signedBindingSha256:"0".repeat(64)})),/M20_READER_SIGNED_PLAN/);
    live=false;
    assert.throws(read,/M20_READER_ADMISSION_LOST/);

    const {openWithTerminalCustody}=require("./ponte.cjs");
    const {bindClaimStore,directoryIdentity}=require("./consumo.cjs");
    const fs=require("node:fs"),path=require("node:path");
    const raw=value=>Buffer.from(encode(value),"ascii");
    const roleKeys=Object.fromEntries(["arb","rq","deployment","operator"].map(role=>[role,crypto.generateKeyPairSync("ed25519")]));
    const pubs=Object.fromEntries(Object.entries(roleKeys).map(([role,keys])=>[role,
        keys.publicKey.export({format:"der",type:"spki"}).toString("base64")]));
    const sign=(value,role)=>raw({body:value,signature:crypto.sign(null,raw(value),roleKeys[role].privateKey).toString("base64")});
    const descriptorFile=fs.readFileSync(path.join(__dirname,"descrittore.json"));
    const descriptor=JSON.parse(descriptorFile);
    const scope=configuration.closeScope;
    const program={
        launcherSha256:hash(fs.readFileSync(path.join(__dirname,"ponte.cjs"))),
        pixInsightSha256:descriptor.pixInsightSha256,r4ManifestSha256:descriptor.r4ManifestSha256,
        descriptorSha256:hash(descriptorFile),slot:descriptor.slot,evidenceSha256:descriptor.evidenceSha256
    };
    assert.equal(scope.descriptorSha256,program.descriptorSha256);
    const {operation,reservation,session}=scope;
    const subjectRaw=raw({schema:"ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1",operation,host:"DSG-SHARED",
        launcherComplete:true,...program});
    const subjectSha256=hash(subjectRaw);
    const review={schema:"ZTF_SCIENCE_REVIEW_V1",operation,decision:"APPROVED",subjectSha256};
    const arbRaw=sign({...review,role:"ARB"},"arb"),rqRaw=sign({...review,role:"RQ",arbSha256:hash(arbRaw)},"rq");
    const trustRaw=raw({schema:"ZTF_SCIENCE_ROLE_TRUST_V1",...pubs});
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
    const entry={action:"START_NATIVE",operation,reservation,session,slot:program.slot,
        bindingSha256:scope.bindingSha256,entrySha256:descriptor.pjsrSha256,startupScriptSha256:configuration.startupScriptSha256};
    const window={...configuration.originalProcess,hwnd:7133,originalHandleVerified:true};
    const close={...scope,action:"CLOSE_NATURAL",terminalSha256:attestation.receiptSha256,frameSha256:hash("synthetic window frame"),
        pid:window.pid,hwnd:window.hwnd,creationFiletime:window.creationFiletime,session:window.session};
    const scratch=fs.mkdtempSync(path.join(__dirname,"fixture-authority-"));
    let count=0,current=parent.packet,permits=0;
    function open(launch=entry){
        const directory=path.join(scratch,String(++count));
        fs.mkdirSync(directory);
        const sessionNonce=crypto.randomBytes(16).toString("hex");
        const enrollmentRaw=sign({schema:"ZTF_SCIENCE_NATIVE_ENROLLMENT_V1",operation,host:"DSG-SHARED",subjectSha256,
            arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),...program,...time,sessionNonce,operatorPublic:pubs.operator},"deployment");
        const ownerRaw=sign({schema:"ZTF_SCIENCE_OPERATOR_GRANT_V1",enrollmentSha256:hash(enrollmentRaw),operation,sessionNonce,
            actions:["ACQUIRE","START_NATIVE","CLOSE_NATURAL","RELEASE"],maxStarts:1,...time},"operator");
        const permit=value=>sign({schema:"ZTF_SCIENCE_ACTION_PERMIT_V1",...value,sessionNonce,operatorGrantSha256:hash(ownerRaw),...time},"operator");
        const bundle=openWithTerminalCustody({trustRaw,trustSha256:hash(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
            readReservation:()=>parent.replicaAdmission,claimStore:bindClaimStore(directory,directoryIdentity(directory)),
            installedDescriptorRaw:descriptorFile,validatedLaunchBindingSha256:scope.bindingSha256,validatedStartupScriptSha256:configuration.startupScriptSha256,readOriginal:()=>window,verifyExit:()=>false,installedEvidenceSha256:program.evidenceSha256,
            installedLauncherSha256:program.launcherSha256,installedPixInsightSha256:program.pixInsightSha256,
            installedR4ManifestSha256:program.r4ManifestSha256},{readCustodied:()=>current,assertCurrent:()=>true});
        bundle.authority.acquire();
        const started=bundle.authority.start(launch,permit(launch));
        assert.equal(bundle.authority.consumeStart(started,launch),true);
        return {bundle,permit};
    }
    function bind(instance){
        assert.equal(instance.bundle.bindTranscript({...configuration,packetSha256:hash(parent.packet)}),true);
        assert.throws(()=>instance.bundle.bindTranscript(configuration),/M20_AUTH_TERMINAL_REBIND/);
    }
    try {
        assert.throws(()=>open({...entry,bindingSha256:"0".repeat(64)}),/MARS_AUTH_START_SCOPE/);
        const foreignPlan=open();
        bind(foreignPlan);
        const changedBinding={...close,bindingSha256:"0".repeat(64)};
        assert.throws(()=>foreignPlan.bundle.authority.close(changedBinding,foreignPlan.permit(changedBinding)),/MARS_AUTH_CLOSE_SCOPE/);
        const candidate=open();
        bind(candidate);
        const previous=open();
        bind(previous);
        const foreign={...close,descriptorSha256:"4cbb288ec7fd82641ba0ddad7d8482d89255f62feff4400ceb112f9b23a4cd71"};
        assert.throws(()=>previous.bundle.authority.close(foreign,previous.permit(foreign)),/MARS_AUTH_CLOSE_SCOPE/);
        const permitted=candidate.bundle.authority.close(close,candidate.permit(close));
        assert.equal(candidate.bundle.authority.consumeClose(permitted,close),true);
        ++permits;
        const proof=Object.fromEntries(["reservation","terminalSha256","frameSha256","pid","creationFiletime"].map(key=>[key,close[key]]));
        assert.throws(()=>candidate.bundle.authority.release({...proof,exitCode:0,windowGone:true,originalHandleVerified:true}),
            /MARS_AUTH_EXIT_UNVERIFIED/);
        const unbound=open();
        assert.throws(()=>unbound.bundle.authority.close(close,unbound.permit(close)),/M20_AUTH_TERMINAL_NOT_BOUND/);
        const changed=open();
        bind(changed);
        const beforeDrift=changed.bundle.authority.close(close,changed.permit(close));
        current=encode({...original,pid:original.pid+1});
        assert.throws(()=>changed.bundle.authority.consumeClose(beforeDrift,close),/M20_READER_PACKET_PIN/);
    } finally {
        for(const entry of fs.readdirSync(scratch)) {
            const directory=path.join(scratch,entry);
            for(const leaf of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,leaf));
            fs.rmdirSync(directory);
        }
        fs.rmdirSync(scratch);
    }

    console.log(JSON.stringify({boundRealTranscript:true,readbackVerified:true,negativeCases:9,signedBindingSha256:attestation.bindingSha256,startupScriptSha256:entry.startupScriptSha256,foreignPlanPermitsRefused:true,
        descriptorSha256:program.descriptorSha256,previousDescriptorCloseRefused:true,signedClosePermitsConsumed:permits,unverifiedExitFenced:true,fixtureWindow:true,
        originalProcessBound:true,outcome:attestation.outcome}));
});
