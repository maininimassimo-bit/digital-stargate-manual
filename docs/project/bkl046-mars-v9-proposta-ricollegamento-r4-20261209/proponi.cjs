'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const sha = value => crypto.createHash('sha256').update(value).digest('hex');
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const previousPin = 'fbce844c1f50bee0805ffdd030840171926cdf7187f9b8df0b2cc9564d23059b';
const composerPin = 'e0165231fbb21ce5ab002841a5ca9ae202d4b62de4e8cd00008aec3228a72599';
const operation = 'BKL046_MARS_ZTF_ORIENTATION_ONLY';
const root = String.raw`K:\DigitalStarGate\pixinsight-coordination-20261114-r1`;
const previousManifest = '61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150';

function need(condition, reason) {
    if (!condition) throw Error('MARS_REBIND_'+reason);
}

function encode(value) {
    if (Array.isArray(value)) return '['+value.map(encode).join(',')+']';
    if (value !== null && typeof value === 'object') return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+encode(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function loadComposer(file) {
    const bytes=fs.readFileSync(file);
    need(sha(bytes)===composerPin,'COMPOSER_PIN');
    const module={exports:{}};
    const run=require('node:vm').compileFunction(bytes.toString('utf8'),['require','module'],
        {filename:path.resolve(file)});
    run(id=>{
        need(['node:crypto','node:fs','node:path','node:vm'].includes(id),'COMPOSER_IMPORT');
        return require(id);
    },module);
    return module.exports.assemble;
}

function propose({composerFile,subjectFile,runtime,f06Binding}) {
    const oldRaw=fs.readFileSync(subjectFile);
    need(sha(oldRaw)===previousPin,'PREVIOUS_SUBJECT_PIN');
    const old=JSON.parse(oldRaw);
    need(old.host==='DSG-SHARED'&&old.operation===operation&&old.qualification==='READ_ONLY_ORIENTATION'&&
        old.r4ManifestSha256===previousManifest,'PREVIOUS_SCOPE');
    need(typeof runtime?.path==='string'&&path.win32.isAbsolute(runtime.path)&&digest(runtime.sha256),'RUNTIME');
    const runtimeInfo=fs.lstatSync(runtime.path);
    need(runtimeInfo.isFile()&&runtimeInfo.size>0&&runtimeInfo.size<=4*1024*1024&&
        sha(fs.readFileSync(runtime.path))===runtime.sha256,'RUNTIME_PIN');
    const compose=loadComposer(composerFile);
    const {current,summary}=compose(f06Binding);
    const configuration=JSON.parse(current);
    need(configuration.root===root&&configuration.participants.includes('BKL-046')&&
        configuration.manifestSha256!==previousManifest&&sha(current)===summary.currentSha256,'CURRENT_SCOPE');
    const argv=[runtime.path,'-I','-S','-B', root+'\\coordinator.py','--milestone','BKL-046',
        '--operation',operation,'--guardian','--identity-v2','--registry-current-sha256',summary.currentSha256];
    const result={schema:'BKL046_MARS_ZTF_R4_REBIND_REVIEW_PROPOSAL_V1',
        host:old.host,operation:old.operation,qualification:old.qualification,
        priorSubjectSha256:previousPin,frozenInputsSha256:old.frozenInputsSha256,pixInsightSha256:old.pixInsightSha256,
        priorLauncherSha256:old.launcherSha256,runtime,commonSubjectSha256:summary.commonSubjectSha256,
        f06SubjectSha256:summary.f06SubjectSha256,currentSha256:summary.currentSha256,
        coordinatorSha256:configuration.reviewedGuardianSha256,manifestSha256:configuration.manifestSha256,
        machinePolicySha256:summary.registryIdentitySha256,argvSha256:sha(encode(argv)),
        requiresScientificLauncherFreeze:true,authorizesAdmission:false};
    const proposal=Buffer.from(encode(result));
    return {proposal,summary:{reviewProposalSha256:sha(proposal),...result},argv};
}
module.exports={propose};


