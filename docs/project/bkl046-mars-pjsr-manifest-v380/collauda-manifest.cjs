'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {deploymentManifest,inspectCanonical,runCanonical}=require('./operatore.cjs');
const {canonical}=require('../BKL046-MARS-PJSR-autorita-terminale-v378/autorita.cjs');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const bytes=value=>Buffer.from(canonical(value));
const raw=fs.readFileSync(path.join(__dirname,'launcher-manifest.json'));
const pin=hash(raw);
const manifest=JSON.parse(raw);
const root=path.dirname(__dirname);
const tmp=fs.mkdtempSync(path.join(__dirname,'manifest-fixture-'));
const tests=[];
function test(name,fn){fn();tests.push(name);}
function updated(fields){const fresh=bytes({...manifest,...fields});return [fresh,hash(fresh)];}

async function main(){
    try {
        test('exactManifest',()=>assert.equal(deploymentManifest(raw,pin),true));
        test('wrongHash',()=>assert.throws(()=>deploymentManifest(raw,'0'.repeat(64)),/MANIFEST_PIN/));
        test('omission',()=>assert.throws(()=>deploymentManifest(...updated({files:manifest.files.slice(1)})),/MANIFEST_SCOPE/));
        const first=manifest.files[0],last=manifest.files.at(-1),rest=manifest.files.slice(1,-1);
        test('duplicate',()=>assert.throws(()=>deploymentManifest(...updated({files:[first,...rest,first]})),/MANIFEST_ENTRY/));
        test('reorder',()=>assert.throws(()=>deploymentManifest(...updated({files:[last,...rest,first]})),/MANIFEST_ENTRY/));
        test('substitution',()=>assert.throws(()=>deploymentManifest(...updated({files:[{...first,path:'BKL046-Test/alien.py'},...rest,last]})),/MANIFEST_ENTRY/));
        test('historic',()=>assert.throws(()=>deploymentManifest(...updated({schema:'BKL046_MARS_PJSR_LAUNCHER_MANIFEST_V1'})),/MANIFEST_SCOPE/));
        for(const row of manifest.files){
            const destination=path.join(tmp,row.path);
            fs.mkdirSync(path.dirname(destination),{recursive:true});
            fs.copyFileSync(path.join(root,row.path),destination,fs.constants.COPYFILE_EXCL);
        }
        const entry=manifest.files.find(row=>row.path==='BKL046-MARS-PJSR-manifest-v380/operatore.cjs');
        const replica=require(path.join(tmp,entry.path)).deploymentManifest;
        test('replicaExact',()=>assert.equal(replica(raw,pin),true));
        const leaf=path.join(tmp,last.path);
        const leafRaw=fs.readFileSync(leaf);
        fs.unlinkSync(leaf);
        test('missingRuntimeFile',()=>assert.throws(()=>replica(raw,pin),{code:'ENOENT'}));
        fs.writeFileSync(leaf,Buffer.concat([leafRaw,Buffer.from(' ')]),{flag:'wx'});
        test('alteredRuntimeBytes',()=>assert.throws(()=>replica(raw,pin),/PJSR_OPERATOR_DEPENDENCY/));
    } finally {fs.rmSync(tmp,{force:true,recursive:true});}
    const preflight=inspectCanonical();
    let signerCalls=0;
    await assert.rejects(runCanonical(()=>{signerCalls++;}),/PJSR_OPERATOR_PREFLIGHT_BLOCKED/);
    assert.equal(signerCalls,0);
    assert.equal(preflight.pixInsightCount,0);
    const evidence={tests,launcherManifestSha256:pin,files:manifest.files.length,
        preflightBlockers:preflight.preflightBlockers,signerCalls,pixInsightCount:preflight.pixInsightCount,
        admissionRequested:false};
    fs.writeFileSync(process.argv[2],JSON.stringify(evidence,null,2)+'\n',{flag:'wx',flush:true});
    console.log(JSON.stringify(evidence));
}
main().catch(err=>{console.error(err);process.exitCode=1;});