
const encode=x=>Buffer.from(JSON.stringify(x));
const key=()=>crypto.generateKeyPairSync('ed25519');
const [arb,rq,supervisor]=[key(),key(),key()];
const pub=k=>k.publicKey.export({format:'der',type:'spki'}).toString('base64');
const actual={host:'DSG-SHARED',session:2,bootId:24,
  ...Object.fromEntries(runtimePins.map((x,i)=>[x,String(i+1).repeat(64)]))};
const trust={schema:'BKL046_CAL9560_DEPLOYMENT_TRUST_V1',operation,subjectSha256:actual.subjectSha256,
  arbPublic:pub(arb),rqPublic:pub(rq),supervisorPublic:pub(supervisor)};
const now=Date.now();
function setup({modifyTrust=t=>t,modifyRQ=b=>b,rqKey=rq}={}){
  const trustBytes=encode(modifyTrust({...trust}));
  const descriptor={schema:'BKL046_CAL9560_DEPLOYMENT_V1',operation,...actual,
    startsMs:now-10000,expiresMs:now+10000,trustSha256:sha(trustBytes)};
  const common={schema:'BKL046_CAL9560_REVIEW_V1',operation,decision:'APPROVED',
    subjectSha256:descriptor.subjectSha256,launcherSha256:descriptor.launcherSha256,trustSha256:descriptor.trustSha256};
  const receipt=(body,issuer)=>encode({body,signature:crypto.sign(null,encode(body),issuer.privateKey).toString('base64')});
  const arbBytes=receipt({...common,role:'ARB',arbSha256:null},arb);
  descriptor.arbSha256=sha(arbBytes);
  const rqBytes=receipt(modifyRQ({...common,role:'RQ',arbSha256:descriptor.arbSha256}),rqKey);
  descriptor.rqSha256=sha(rqBytes);
  const descriptorBytes=encode(descriptor);
  return {descriptorBytes,anchor:sha(descriptorBytes),trustBytes,arbBytes,rqBytes,actual,now};
}
const good=setup();
assert.equal(verifyDeployment(good).supervisorPublic,pub(supervisor));
assert.throws(()=>verifyDeployment({...good,anchor:'0'.repeat(64)}),/DEPLOY_ANCHOR/);
assert.throws(()=>verifyDeployment({...good,actual:{...actual,bootId:25}}),/DEPLOY_RUNTIME/);
assert.throws(()=>verifyDeployment({...good,actual:{...actual,launcherSha256:'0'.repeat(64)}}),/DEPLOY_RUNTIME/);
assert.throws(()=>verifyDeployment({...good,now:now+12000}),/DEPLOY_TIME/);
assert.throws(()=>verifyDeployment(setup({modifyTrust:t=>({...t,supervisorPublic:t.arbPublic})})),/ROLE_SEPARATION/);
assert.throws(()=>verifyDeployment(setup({rqKey:arb})),/REVIEW_SIGNATURE/);
assert.throws(()=>verifyDeployment(setup({modifyRQ:b=>({...b,arbSha256:'0'.repeat(64)})})),/REVIEW_SCOPE/);
assert.throws(()=>verifyDeployment(setup({modifyRQ:b=>({...b,operation:'OTHER'})})),/REVIEW_SCOPE/);
console.log(JSON.stringify({deploymentVerified:true,negativeCases:8,ephemeralReviewsAndSigner:true,
  productionAnchorInstalled:false,productionReviewPassed:false,pixInsightStarted:false}));

