'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {expectedComment}=require('./emettitore.cjs');
const {sha}=require('./richieste.cjs');
const {readOwnerAttestation,readPublicComment,verifyRecord,verifySame}=require('./leggi-attestazione.cjs');

const repo='maininimassimo-bit/digital-stargate-manual';
const api='https://api.github.com/repos/'+repo;
const html='https://github.com/'+repo+'/pull/659#issuecomment-';
const policy=fs.readFileSync(path.join('O:/BKL046-R18-R2-Candidata-Policy-Pubblica-20261208','policy-candidata.json'));
const pin=sha(policy);
assert.equal(pin,'48284a147009439698d1d2c06cb0c9cf004be1a8f938df4475f6fc2d92da1f92');
const id=100;
const test={id,url:api+'/issues/comments/'+id,issue_url:api+'/issues/659',
    html_url:html+id,user:{id:304545711,login:'maininimassimo-bit',type:'User'},author_association:'OWNER',
    body:expectedComment(policy),created_at:'2026-12-08T02:45:00Z',updated_at:'2026-12-08T02:45:00Z'};

async function main(){
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    const before=verifyRecord(id,test,policy,pin);
    const after=verifyRecord(id,{...test,body:test.body.replace(/\n/g,'\r\n')},policy,pin);
    assert.deepEqual(verifySame(before,after),after);
    const denied={};
    const reject=(label,action,reason)=>{
        assert.throws(action,error=>error.message===reason);
        denied[label]=reason;
    };
    reject('differentPr',()=>verifyRecord(id,{...test,issue_url:api+'/issues/586'},policy,pin),'R18_GITHUB_OWNER_SOURCE');
    reject('differentRepository',()=>verifyRecord(id,{...test,url:test.url.replace(repo,'other/repo')},policy,pin),
           'R18_GITHUB_OWNER_SOURCE');
    reject('sameLoginDifferentId',()=>verifyRecord(id,{...test,user:{...test.user,id:42}},policy,pin),
           'R18_GITHUB_OWNER_SOURCE');
    reject('untrustedRole',()=>verifyRecord(id,{...test,author_association:'MEMBER'},policy,pin),
           'R18_GITHUB_OWNER_SOURCE');
    reject('invalidTimestamp',()=>verifyRecord(id,{...test,updated_at:'invalid'},policy,pin),'R18_GITHUB_COMMENT_TIME');
    reject('editedDuringTransaction',()=>verifySame(before,verifyRecord(id,{...test,updated_at:'2026-12-08T02:45:01Z'},policy,pin)),
           'R18_GITHUB_ATTESTATION_CHANGED');
    reject('changedPolicyHash',()=>verifyRecord(id,{...test,body:test.body.replace(pin,'0'.repeat(64))},policy,pin),
           'R18_GITHUB_OWNER_SCOPE');
    reject('missingIndependentPin',()=>verifyRecord(id,test,policy,null),'R18_ATTESTED_POLICY_REQUIRED');
    reject('nonNumericId',()=>verifyRecord('100',test,policy,pin),'R18_GITHUB_COMMENT_ID');

    const historical=7456650595;
    const remote=await readPublicComment(historical);
    assert.equal(remote.author_association,'OWNER');
    assert.equal(remote.user.id,304545711);
    assert.equal(remote.issue_url,api+'/issues/659');
    reject('historicMarsScope',()=>verifyRecord(historical,remote,policy,pin),'R18_GITHUB_OWNER_SCOPE');
    await assert.rejects(readOwnerAttestation(historical,policy,pin),{message:'R18_GITHUB_OWNER_SCOPE'});
    console.log(JSON.stringify({schema:'BKL046_R18_R2_GITHUB_OWNER_READBACK_V1',candidatePolicySha256:pin,
        actualPublicGitHubRead:true,authorizationHeaderSent:false,historicalId:historical,
        historicalOwnerVerified:true,historicalScopeRejected:true,positiveFixtureVerified:true,
        rejected:denied,policyAttested:false,productionReceiptsIssued:false,servicesStarted:false,
        canonicalRegistryAccessed:false,nativeAdmissionRequested:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});