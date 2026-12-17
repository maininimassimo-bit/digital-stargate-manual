"use strict";
const fs=require("node:fs"), path=require("node:path"), c=require("node:crypto");
const assert=require("node:assert/strict");
const {spawnSync}=require("node:child_process");
const {packageSubject}=require("./operatore.cjs");
const out=process.argv[2];
const hash=raw=>c.createHash("sha256").update(raw).digest("hex");
fs.mkdirSync(out);
function demo(name){
    const folder=path.join(out,name);
    fs.mkdirSync(path.join(folder,"runtime"),{recursive:true});
    const subject={schema:"BKL046_DRIZZLE_DEPLOYABLE_SUBJECT_V1",operation:"BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001",
        r4ManifestSha256:"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
        providerSha256:"b".repeat(64),memberSha256:{}};
    for(const leaf of ["ingresso.cjs","padre.py","autorita.cjs"]){
        const name="runtime/"+leaf;
        fs.writeFileSync(path.join(folder,name),"fixture:"+leaf);
        subject.memberSha256[name]=hash("fixture:"+leaf);
    }
    if(name==="missing-member") delete subject.memberSha256["runtime/padre.py"];
    if(name==="invalid-member") subject.memberSha256["runtime/../fixture.cjs"]="0".repeat(64);
    if(name==="technical-subject") subject.schema="BKL046_DRIZZLE_TECHNICAL_REVIEW_SUBJECT_V1";
    const raw=JSON.stringify(subject);
    fs.writeFileSync(path.join(folder,"subject.json"),raw);
    if(name==="changed-member")fs.appendFileSync(path.join(folder,"runtime/padre.py"),"x");
    const run=()=>packageSubject(folder,{subjectSha256:name==="wrong-subject-pin"?"0".repeat(64):hash(raw),
                                      providerSha256:subject.providerSha256});
    if(name==="success"){assert.deepEqual(run(),subject);return "accepted in structural fixture";}
    assert.throws(run,{"changed-member":/pinned bytes differ/,"wrong-subject-pin":/pinned bytes differ/,
        "technical-subject":/outside the reviewed deployable/,"missing-member":/required operator package member/,
        "invalid-member":/invalid operator package member/}[name]);
    return "refused";
}
const names=["success","changed-member","wrong-subject-pin","technical-subject","missing-member","invalid-member"];
const scenarios=Object.fromEntries(names.map(name=>[name,demo(name)]));
const local=spawnSync(process.execPath,[path.join(__dirname,"operatore.cjs"),"--preflight",path.join(out,"success")],
    {encoding:"utf8"});
assert(local.status===3 && /Protected operator policy missing/.test(local.stderr),local.stderr);
const report={schema:"BKL046_DRIZZLE_OPERATOR_PREFLIGHT_TEST_V1",scenarios,protectedPolicyPresent:false,
    verifiedNativeProvider:false,admissionRequested:false,nativeExecutions:0,scientificClosures:0};
fs.writeFileSync(path.join(out,"riepilogo.json"),JSON.stringify(report),{flag:"wx"});
console.log(JSON.stringify(report));
