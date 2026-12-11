'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {createDeployment}=require('./deployment.cjs');
const {launcherHooks}=require('./launcher_hooks.cjs');
const [out,kit,...roots]=process.argv.slice(2);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const map=[
 ['storage_external_process.js',0],['adattatore.js',1],['controllo-bilineare.js',2],
 ['corpo.js',3],['bootstrap.js',4],['native_terminal.js',5],['bootstrap_entry.cjs',4],
 ['ticket.cjs',4],['endpoint.cjs',6],['storage_wire.cjs',0],['lease_channel.cjs',6],['storage.cjs',7]
];
const modules=Object.fromEntries(map.map(([file,i])=>[file,fs.readFileSync(path.join(roots[i],file))]));
const subjectBytes=Buffer.from(JSON.stringify({scope:'BKL046_IGAPS_COMPLETE_VM_LAUNCHER',
 operation:'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001',
 memberSha256:Object.fromEntries(Object.entries(modules).map(([k,v])=>[k,sha(v)]))}));
const source={subjectBytes,subjectSha256:sha(subjectBytes),modules};
const requestId='10000000-1000-4000-9000-000000000001';
const reservation='20000000-2000-4000-9000-000000000001';
const grant={status:'ADMITTED',requestId,reservation,subjectSha256:source.subjectSha256,bindingSha256:'b'.repeat(64)};
const original={pid:3123,creationFiletime:'134400000010000001',sessionId:2,windowId:'0xf210'};
const nodeExecutable=fs.realpathSync.native(process.execPath);
let sequence=0;
const errors={};

function fixture(){
  const home=path.join(out,String(++sequence));
  fs.mkdirSync(home);
  const layout={root:path.join(home,'numerical'),dispatchRoot:path.join(home,'dispatch'),
    moduleDir:path.join(home,'modules'),trustFile:path.join(home,'trust.json'),
    trustSha256:'d'.repeat(64),kit,nodeExecutable,nodeSha256:sha(fs.readFileSync(nodeExecutable))};
  for(const dir of [layout.root,layout.dispatchRoot,layout.moduleDir])fs.mkdirSync(dir);
  const state={lease:true,original:{...original},submitted:0,started:0,finished:0,uncertain:false};
  const owned={child:{exitCode:null}};
  const api={
    async verifyLease() {return state.lease ? {...grant,admissionBindingSha256:grant.bindingSha256} : null;},
    async observeOwnedNative() {return {...state.original};},
    async startCleanOwnedNative() {state.started++;},
    async buildLaunchContext(grant,owned,prepared) {return prepared;},
    async submitOwnedCommand({intentBytes,intentSha256,recheck}){
      const intent=JSON.parse(intentBytes);
      assert.equal(sha(fs.readFileSync(path.join(path.dirname(intent.scriptPath),'dispatch-claim.json'))),intentSha256);
      await recheck();
      state.submitted++;
      return {intentSha256:state.uncertain?'0'.repeat(64):intentSha256,status:'DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL'};
    }
  };
  function stageTicket() {
    const ticketRaw=Buffer.from('fixture ticket handed off by authority');
    const runDir=path.join(layout.dispatchRoot,requestId);
    fs.writeFileSync(path.join(runDir,'ticket.json'),ticketRaw,{flag:'wx'});
    return {requestId,reservation,ticketSha256:sha(ticketRaw)};
  }
  return {layout,state,owned,api,stageTicket};
}

function dispatcher(f) {
  return createDeployment({source,layout:f.layout,verifyLease:f.api.verifyLease,
    observeProcess:f.api.observeOwnedNative,placeDispatch:f.api.submitOwnedCommand});
}

async function check(label,reason,modify,expectedCount=0) {
  const f=fixture(), d=dispatcher(f);
  await d.prepareNative(grant,f.owned);
  const ticket=label==='missingTicket' ? {requestId,reservation,ticketSha256:'0'.repeat(64)} : f.stageTicket();
  modify(f,ticket);
  await assert.rejects(d.dispatch(ticket),new RegExp(reason));
  assert.equal(f.state.submitted,expectedCount);
  await assert.rejects(d.dispatch(ticket),/IGAPS_DEPLOY_DISPATCH_ALREADY_USED/);
  errors[label]=reason;
}

async function main() {
  const f=fixture();
  const wired=launcherHooks({source,layout:f.layout,nativeHost:f.api,
    async verifyNativePostExit({dispatch}) {f.state.finished++;return dispatch.status;}});
  await assert.rejects(wired.observeNative({...grant,status:'DENIED'},f.owned),/IGAPS_HOOK_ORIGINAL_NOT_ADMITTED/);
  assert.equal(f.state.started,0);
  const prepared=await wired.observeNative(grant,f.owned);
  assert(!fs.existsSync(path.join(f.layout.root,requestId)));
  assert.equal(prepared.runDir,path.join(f.layout.dispatchRoot,requestId));
  const ticket=f.stageTicket();
  assert.equal(await wired.verifyPostExit({ticket,grant,owned:f.owned}),'DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL');
  await assert.rejects(wired.verifyPostExit({ticket,grant,owned:f.owned}),/IGAPS_DEPLOY_DISPATCH_ALREADY_USED/);
  assert.equal(f.state.submitted,1);
  assert.equal(f.state.finished,1);
  await check('missingTicket','ENOENT',()=>{});
  await check('otherTicket','IGAPS_DEPLOY_TICKET_SCOPE',(f,t)=>{t.reservation='other';});
  await check('modifiedTicket','IGAPS_DEPLOY_TICKET_PIN',f=>{
    fs.appendFileSync(path.join(f.layout.dispatchRoot,requestId,'ticket.json'),'x');});
  await check('modifiedScript','IGAPS_DEPLOY_GENERATED_BYTES',f=>{
    const name=path.join(f.layout.dispatchRoot,requestId,'native.js');
    const raw=fs.readFileSync(name);raw[0]^=1;fs.writeFileSync(name,raw);});
  await check('lostLease','IGAPS_DEPLOY_LEASE',f=>{f.state.lease=false;});
  await check('foreignIdentity','IGAPS_DEPLOY_PROCESS_CHANGED',f=>{f.state.original.pid++;});
  await check('uncertainDispatch','IGAPS_DEPLOY_DISPATCH_READBACK',f=>{f.state.uncertain=true;},1);
  fs.writeFileSync(path.join(out,'riepilogo.json'),JSON.stringify({
    exactGeneratedBytesReadBack:true,distinctDispatchAndNumericalRoots:true,
    admissionRefusalPreventedStart:true,oneDispatchBeforePostExit:true,
    rejectsOnFailedOrUncertainDispatch:errors,windowsUiActionsSimulated:true,nativeExecution:false
  },null,2)+'\n',{flag:'wx'});
}
main().catch(error=>{console.error(error);process.exitCode=1;});
