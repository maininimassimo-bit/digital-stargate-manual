'use strict';

const crypto=require('node:crypto'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const isSha=value=>typeof value==='string'&&/^[a-f0-9]{64}$/.test(value);
const baselineCommon='83e9af4fb0dd0ff27ca2a8cfdb0c551fad388df6ee30a7af6cc51c0f509dd489';
const draftPin='f9a0228051bd527dd70aba0fd18e7d82cf124a2f7667b159f0bad3ca5663c445';
const verifierPin='c0090931595a1ab639587b36dc03ceC9d0accdc980cefa5bf774bbf94c250a38'.toLowerCase();
const baselineF06='8d61bcbae62d282d629440fa15996552f1a1968e7718a9a1e9b302d72572fe53';
const durationDelta={
    'operator-sequence.cjs':'684e78a9dfacd0ff3b760df100bf04b90e7d379749f4d62f2488701bcccc1e46',
    'run-entry.cjs':'3097d6901a20e482d4a0867bf1c485f89bd66570735f53e6c01c77def0c0351d',
};
const expectedRoot=String.raw`K:\DigitalStarGate\pixinsight-coordination-20261114-r1`;
const receiptNames=['COMMON-ARB.json','COMMON-RQ.json'];

function need(ok,reason){if(!ok)throw Error('R4_PREPARE_'+reason);}
function encode(value) {
    if(Array.isArray(value))return '['+value.map(encode).join(',')+']';
    if(value!==null&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+encode(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function bounded(file,pin){
    const attrs=fs.lstatSync(file);
    need(attrs.isFile()&&attrs.nlink===1&&attrs.size>0&&attrs.size<=1048576,'ORDINARY_FILE');
    const raw=fs.readFileSync(file);
    need(raw.length===attrs.size&&(!pin||sha(raw)===pin),'FILE_PIN');
    return raw;
}

function assemble({candidate, authorityDirectory, attestedTrustSha256, f06SubjectFile,
                   attestedF06SubjectSha256, attestedCommonSubjectSha256}) {
    need([candidate,authorityDirectory,f06SubjectFile].every(value=>typeof value==='string'&&path.isAbsolute(value))
        &&[attestedTrustSha256,attestedF06SubjectSha256,attestedCommonSubjectSha256].every(isSha),'EXTERNAL_PINS');
    need(attestedF06SubjectSha256!==baselineF06&&attestedCommonSubjectSha256!==baselineCommon,'STALE_BASELINE');
    const trust=bounded(path.join(authorityDirectory,'COMMON-TRUST.json'),attestedTrustSha256);
    const oldSubject=JSON.parse(bounded(path.join(candidate,'COMMON-SUBJECT.proposto.json'),baselineCommon));
    const historicalF06=JSON.parse(bounded(path.join(candidate,'f06-review-subject.json'),baselineF06));
    const freshRaw=bounded(f06SubjectFile,attestedF06SubjectSha256);
    const freshF06=JSON.parse(freshRaw);
    need(encode(freshF06)===freshRaw.toString('utf8'),'F06_SUBJECT_CANONICAL');
    const rollbackFields={...freshF06.bootstrapBinding,
        sourcesManifestSha256:historicalF06.bootstrapBinding.sourcesManifestSha256,
        bootstrapManifestSha256:historicalF06.bootstrapBinding.bootstrapManifestSha256};
    need(oldSubject.f06SubjectSha256===baselineF06&&
        freshF06.bootstrapBinding.sourcesManifestSha256!==rollbackFields.sourcesManifestSha256&&
        freshF06.bootstrapBinding.bootstrapManifestSha256!==rollbackFields.bootstrapManifestSha256&&
        encode({...freshF06,bootstrapBinding:rollbackFields})===encode({...historicalF06,
            launcherMembersSha256:{...historicalF06.launcherMembersSha256,...durationDelta}}),'F06_REFREEZE_SCOPE');
    const subject=Buffer.from(encode({...oldSubject,f06SubjectSha256:attestedF06SubjectSha256}));
    need(sha(subject)===attestedCommonSubjectSha256,'COMMON_SUBJECT_PIN');
    const draft=JSON.parse(bounded(path.join(candidate,'CURRENT.proposto.json'),draftPin));
    need(draft.state==='DRAFT_UNATTESTED_COMMON_COORDINATION'&&Object.keys(draft.reviews).length===0,'DRAFT_SCOPE');
    const receipts=new Map(receiptNames.map(name=>[name,bounded(path.join(authorityDirectory,name))]));
    const final=Buffer.from(encode({...draft,state:'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS',
        reviews:Object.fromEntries([...receipts].map(([name,raw])=>[name,
            {path:expectedRoot+'\\'+name,result:'APPROVED',sha256:sha(raw)}]))}));
    const files=new Map([...receipts,['CURRENT.json',final],['COMMON-SUBJECT.json',subject],
        ['MANIFEST-R4.json',bounded(path.join(candidate,'MANIFEST-R4.proposto.json'))]]);
    const packagePath=path.join(candidate,'pacchetto');
    const verifier=bounded(path.join(packagePath,'binding-comune.cjs'),verifierPin);
    const module={exports:{}};
    vm.compileFunction(verifier.toString('utf8'),['require','module'],{filename:'verified-common-binding.cjs'})(id=>{
        need(id==='node:crypto','VERIFIER_IMPORT');
        return crypto;
    },module);
    const {verify}=module.exports;
    const verified=verify({
        read:leaf=>files.get(leaf)??bounded(path.join(packagePath,leaf)),
        trustRaw:trust,trustedTrustSha256:attestedTrustSha256,trustedSubjectSha256:attestedCommonSubjectSha256,
        trustedCurrentSha256:sha(final),expectedF06SubjectSha256:attestedF06SubjectSha256,expectedRoot,
    });
    const observer=draft.archiveObserver;
    const machinePolicy=Buffer.from(encode({protocol:'DSG_R4_REGISTRY_IDENTITY_V1',
        statePath:draft.sharedState,stateChain:observer.stateIds,lock:observer.lockId,currentSha256:verified.currentSha256}));
    return {current:final,machinePolicy,summary:{currentSha256:verified.currentSha256,commonSubjectSha256:attestedCommonSubjectSha256,
        f06SubjectSha256:attestedF06SubjectSha256,trustSha256:attestedTrustSha256,filesVerified:verified.fileCount,
        registryIdentitySha256:sha(machinePolicy),authorizesDeployment:false,admissionRequested:false}};
}

module.exports={assemble};

