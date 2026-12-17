"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {compileFunction}=require("node:vm");
const {createHash,createPrivateKey}=require("node:crypto");
const OPERATION="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001";
const POLICY="C:/ProgramData/DigitalStarGate/BKL046-Drizzle/operator-policy.json";
const ROOT="K:/DigitalStarGate/pixinsight-coordination-20261114-r1";
const R4_PIN="61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150";
const hash=raw=>createHash("sha256").update(raw).digest("hex");

function stable(file,limit=65536) {
    const before=fs.lstatSync(file,{bigint:true});
    const same=stat=>["dev","ino","size","nlink","ctimeNs","mtimeNs"].every(k=>stat[k]===before[k]);
    assert(before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&before.size>0n&&before.size<=BigInt(limit),
        "operator input not a bounded ordinary file");
    const fd=fs.openSync(file,"r");
    try {
        assert(same(fs.fstatSync(fd,{bigint:true})),"operator input changed at open");
        const raw=fs.readFileSync(fd);
        assert(BigInt(raw.length)===before.size&&same(fs.fstatSync(fd,{bigint:true}))&&same(fs.lstatSync(file,{bigint:true})),
            "operator input changed");
        return raw;
    } finally {fs.closeSync(fd);}
}

function checked(file,pin,limit) {
    assert(/^[a-f0-9]{64}$/.test(pin),"operator pin format");
    const result=stable(file,limit);
    assert.equal(hash(result),pin,"operator pinned bytes differ: "+path.basename(file));
    return result;
}

function packageSubject(directory,policy) {
    assert(path.isAbsolute(directory)&&fs.realpathSync.native(directory)===path.normalize(directory),"operator package root");
    const raw=checked(path.join(directory,"subject.json"),policy.subjectSha256);
    const subject=JSON.parse(raw);
    assert(subject.schema==="BKL046_DRIZZLE_DEPLOYABLE_SUBJECT_V1"&&subject.operation===OPERATION&&
        subject.r4ManifestSha256===R4_PIN&&subject.providerSha256===policy.providerSha256,
        "subject is outside the reviewed deployable layout scope");
    const descriptorPin=subject.memberSha256["authority/layout-descriptor.json"];
    assert(/^[a-f0-9]{64}$/.test(descriptorPin)&&policy.descriptorSha256===descriptorPin,
        "operator descriptor pin differs from subject");
    for(const [name,pin] of Object.entries(subject.memberSha256)) {
        assert(/^(runtime|pjsr|authority)\/[a-zA-Z0-9_.-]+$/.test(name)&&
            ![".",".."].includes(path.basename(name)),"invalid operator package member");
        const file=path.join(directory,name);
        assert.equal(fs.realpathSync.native(file),path.normalize(file),"operator package member redirected");
        checked(file,pin);
    }
    for(const name of ["runtime/ingresso.cjs","runtime/padre.py","runtime/autorita.cjs"])
        assert(Object.hasOwn(subject.memberSha256,name),"required operator package member missing");
    return subject;
}

function installed() {
    checked(path.join(ROOT,"CURRENT.json"),"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd");
    checked(path.join(ROOT,"MANIFEST-R4.json"),R4_PIN);
    checked(path.join(ROOT,"coordinator.py"),"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335");
}

function loadCjs(directory,subject,leaf) {
    const filename=path.join(directory,leaf);
    const raw=checked(filename,subject.memberSha256[leaf]);
    const module={exports:{}};
    compileFunction(raw.toString("utf8"),["module","require"],{filename})(module,require);
    return module.exports;
}

function protectedPolicy() {
    assert.equal(process.env.COMPUTERNAME?.toUpperCase(),"DSG-SHARED","operator host differs");
    assert.equal(fs.realpathSync.native(POLICY),path.normalize(POLICY),"operator policy moved");
    const policy=JSON.parse(stable(POLICY));
    assert(policy.schema==="BKL046_DRIZZLE_OPERATOR_POLICY_V1"&&policy.operation===OPERATION&&
        policy.r4ManifestSha256===R4_PIN,"operator policy outside reviewed scope");
    return policy;
}

function verifyRuntime(policy,subject,actualNode=process.execPath) {
    assert(path.isAbsolute(policy.python)&&path.isAbsolute(policy.node)&&path.isAbsolute(subject.node),
        "operator runtime paths must be absolute");
    assert.equal(path.normalize(policy.python),path.normalize(subject.python),"operator Python differs from subject");
    assert.equal(path.normalize(policy.node),path.normalize(subject.node),"operator Node differs from subject");
    assert.equal(path.normalize(actualNode),path.normalize(subject.node),"running Node differs from subject");
    assert.equal(policy.pythonSha256,subject.runtimePins[subject.python],"operator Python pin differs from subject");
    assert.equal(policy.nodeSha256,subject.runtimePins[subject.node],"operator Node pin differs from subject");
    for(const file of [subject.python,subject.node]) {
        assert.equal(fs.realpathSync.native(file),path.normalize(file),"operator runtime path redirected");
        checked(file,subject.runtimePins[file],128*1024*1024);
    }
    assert.equal(subject.memberSha256["runtime/peer.cjs"],policy.providerSha256,"interactive provider member pin differs");
}

function verifySubjectAndAuthority(directory) {
    const policy=protectedPolicy();
    const subject=packageSubject(directory,policy);
    verifyRuntime(policy,subject);
    installed();
    const verify=loadCjs(directory,subject,"runtime/autorita.cjs").verifyAuthority;
    const approved=verify(policy.reviewDirectory,policy);
    const readiness=loadCjs(directory,subject,"runtime/readiness_wire.cjs");
    const enrollment=readiness.fromProtectedPolicy(policy,approved,stable);
    return {policy,subject,approved,readiness,enrollment};
}

async function runApproved(directory) {
    const {policy,subject,approved,readiness,enrollment}=verifySubjectAndAuthority(directory);
    const runDirectory=enrollment.runDirectory;
    function requireNewRun(){
        const volume=path.parse(runDirectory).root.replaceAll("/","\\");
        assert.equal(fs.realpathSync.native(volume),volume,"run volume redirected");
        assert.throws(()=>fs.lstatSync(runDirectory),{code:"ENOENT"},"signed run directory already exists");
    }
    requireNewRun();
    const owner=createPrivateKey(stable(policy.console.ownerPrivateFile));
    assert.equal(await readiness.checkReady(enrollment,owner),true,"enrolled interactive provider insufficient");
    requireNewRun();
    const {enter}=loadCjs(directory,subject,"runtime/ingresso.cjs");
    const {createServices}=loadCjs(directory,subject,"runtime/servizi.cjs");
    const services=createServices(directory,policy,subject,{directory:runDirectory});
    return enter({python:policy.python,checkAuthority:async()=>{
        const current=verifySubjectAndAuthority(directory);
        assert.deepEqual(current.approved,approved,"operator authorization changed");
        assert.deepEqual(current.policy,policy,"operator policy changed during reservation");
        return current.approved;
    },startParent:()=>services.startParent(policy,subject),
        collectBinding:services.collectBinding,checkExitEvidence:services.checkExitEvidence,
    checkReleaseEvidence:services.checkReleaseEvidence});
}

if(require.main===module) {
    try {
        assert(process.argv.length===4&&["--preflight","--launch"].includes(process.argv[2]),"operator command expected");
        if(process.argv[2]==="--launch"){
            runApproved(process.argv[3]).then(value=>process.stdout.write(JSON.stringify(value)+"\n"),error=>{
                process.stderr.write(String(error.message)+"\n");process.exitCode=3;
            });
        }else {
        const {approved}=verifySubjectAndAuthority(process.argv[3]);
        process.stdout.write(JSON.stringify({approved,admissionRequested:false})+"\n");
        }
    } catch(error) {
        process.stderr.write(error.code==="ENOENT" && path.normalize(error.path||"")===path.normalize(POLICY)
            ? "Protected operator policy missing\n" : String(error.message)+"\n");
        process.exitCode=3;
    }
}
module.exports={packageSubject,verifyRuntime,runApproved};
