"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), path=require("node:path");
const {createHash}=require("node:crypto");
const {createServices}=require("./servizi.cjs");
const sha=raw=>createHash("sha256").update(raw).digest("hex");
const [python,out]=process.argv.slice(2);
const here=__dirname;
const spec=JSON.parse(fs.readFileSync(path.join(here,"protocollo.json")));
async function main(){
    fs.mkdirSync(out);fs.mkdirSync(path.join(out,"runtime"));
    const subject={schema:"BKL046_DRIZZLE_DEPLOYABLE_SUBJECT_V1",operation:"BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001",memberSha256:{}};
    for(const [leaf,item] of Object.entries(spec.core)){
        const raw=fs.readFileSync(path.resolve(here,item.path));
        assert.equal(sha(raw),item.sha256);
        fs.writeFileSync(path.join(out,leaf),raw,{flag:"wx"});
        subject.memberSha256[leaf]=item.sha256;
    }
    const raw=JSON.stringify(subject);
    fs.writeFileSync(path.join(out,"subject.json"),raw,{flag:"wx"});
    const policy={python,pythonSha256:spec.pythonSha256,subjectSha256:sha(raw)};
    const services=current=>createServices(out,current,subject,{directory:"O:/BKL046-Drizzle-pipe-smoke-test"});
    const result=await services(policy).inspect();
    assert(result.canonicalDescriptorVerified&&result.components===5&&!result.canonicalRegistryOpened);
    assert.equal(result.subjectSha256,policy.subjectSha256);
    await assert.rejects(services({...policy,pythonSha256:"e".repeat(64)}).inspect(),/Python changed/);
    await assert.rejects(services({...policy,subjectSha256:"e".repeat(64)}).inspect(),/bootstrap byte pin differs: subject/);
    fs.appendFileSync(path.join(out,"runtime","servizi.py"),"\n# changed\n");
    await assert.rejects(services(policy).inspect(),/bootstrap byte pin differs: servizi/);
    const report={schema:"BKL046_DRIZZLE_OPERATOR_BOOTSTRAP_TEST_V1",installedR4Read:true,inspectedComponents:5,
        scenarios:["exact-read-only-inspect","foreign-python","foreign-subject","modified-module"],canonicalRegistryOpened:false,
        admissionRequested:false,nativeExecutions:0,scientificClosures:0};
    fs.writeFileSync(path.join(out,"riepilogo.json"),JSON.stringify(report),{flag:"wx"});
    console.log(JSON.stringify(report));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
