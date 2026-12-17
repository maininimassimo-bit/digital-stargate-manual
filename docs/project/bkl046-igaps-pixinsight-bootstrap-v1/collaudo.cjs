'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const {consume,verify}=require('./ticket.cjs');
const root=path.resolve(process.argv[2]);
const workspace=path.join(root,'custody'), kit=path.join(root,'kit'), claim=path.join(root,'claim');
for (const folder of [workspace,kit,claim]) fs.mkdirSync(folder);
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const sign=(body,key)=>({body,signature:crypto.sign(null,Buffer.from(JSON.stringify(body)),key).toString('base64')});
const owner=crypto.generateKeyPairSync('ed25519');
const other=crypto.generateKeyPairSync('ed25519');
const expected={requestId:'10000000-1000-4000-9000-000000000001',
 reservation:'20000000-2000-4000-9000-000000000001', subjectSha256:'a'.repeat(64),
 admissionBindingSha256:'b'.repeat(64),root:workspace,kit};
const trust={schema:'BKL046_IGAPS_BOOTSTRAP_ROLE_TRUST_V1',subjectSha256:expected.subjectSha256,
 supervisorPublic:owner.publicKey.export({format:'der',type:'spki'}).toString('base64')};
const trustFile=path.join(root,'trust.json'),ticketFile=path.join(root,'ticket.json');
const trustRaw=Buffer.from(JSON.stringify(trust));
fs.writeFileSync(trustFile,trustRaw,{flag:'wx'});
const opts={trustFile,trustSha256:sha(trustRaw),ticketFile,expected,claimDirectory:claim};
const now=Date.now(), parentPid=process.ppid;
const operation='BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const launchContext={root:workspace,kit,config:{binding:{
 requestId:expected.requestId,reservation:expected.reservation,subjectSha256:expected.subjectSha256,
 admissionBindingSha256:expected.admissionBindingSha256,operation,
 nativePeer:{pid:parentPid,creationFiletime:'134400000010000001'}
}}};
const body={schema:'BKL046_IGAPS_BOOTSTRAP_TICKET_V1',ticketId:'30000000-3000-4000-9000-000000000003',
 operation,issuedMs:now-500,expiresMs:now+30000,launchContext};
function packet(parts,key=owner.privateKey) {fs.writeFileSync(ticketFile,JSON.stringify(sign(parts,key)));}
packet(body);
const result=verify({...opts,now,parentPid});
assert.deepEqual(result.context,launchContext);
assert.deepEqual(consume(opts),launchContext);
assert.equal(fs.readdirSync(claim).length,1);
assert.throws(()=>consume(opts),{code:'EEXIST'});
const controls={replay:'EEXIST'};
function check(label,reason,fn) {
  assert.throws(fn,new RegExp(reason));
  controls[label]=reason;
}
check('wrongTrust','IGAPS_BOOTSTRAP_TRUST_PIN',()=>verify({...opts,trustSha256:'9'.repeat(64),now,parentPid}));
packet(body,other.privateKey);
check('foreignSigner','IGAPS_BOOTSTRAP_SIGNATURE',()=>verify({...opts,now,parentPid}));
packet({...body,expiresMs:now});
check('expired','IGAPS_BOOTSTRAP_EXPIRED_OR_FUTURE',()=>verify({...opts,now,parentPid}));
packet({...body,issuedMs:now+500});
check('future','IGAPS_BOOTSTRAP_EXPIRED_OR_FUTURE',()=>verify({...opts,now,parentPid}));
packet(body);
check('foreignParent','IGAPS_BOOTSTRAP_PROCESS_BINDING',()=>verify({...opts,now,parentPid:parentPid+1}));
check('foreignReservation','IGAPS_BOOTSTRAP_BINDING',()=>verify({...opts,now,parentPid,
 expected:{...expected,reservation:'20000000-2000-4000-9000-000000000002'}}));
check('foreignStorage','IGAPS_BOOTSTRAP_STORAGE_BINDING',()=>verify({...opts,now,parentPid,
 expected:{...expected,root:kit}}));
const packetRaw=JSON.parse(fs.readFileSync(ticketFile));
packetRaw.body.launchContext.kit=workspace;
fs.writeFileSync(ticketFile,JSON.stringify(packetRaw));
check('postSignatureEdit','IGAPS_BOOTSTRAP_SIGNATURE',()=>verify({...opts,now,parentPid}));

const script=fs.readFileSync(path.join(__dirname,'bootstrap.js'),'utf8');
function rehearsal(fault='') {
  const retained={processes:[],resources:[],failures:[]};
  class ExternalProcess {
    start(exe,args) {
      assert.deepEqual(JSON.parse(JSON.stringify(args)),['bridge.cjs','descriptor.json']);
      this.isRunning=fault!=='start';
    }
    waitForStarted() {return this.isRunning;}
    closeStandardInput() {this.isRunning=fault==='close';this.exitCode=0;this.exitStatus=fault==="crash" ? 1 : 0;}
    waitForFinished() {return !this.isRunning;}
  }
  const vmContext=vm.createContext({ExternalProcess,ProcessExitStatus:{Normal:0}});
  vm.runInContext(script,vmContext);
  const target=vmContext.runIgapsOwnedBootstrap;
  const ctx={used:false,nodeExecutable:'node.exe',bootstrapEntry:'bridge.cjs',
    generatedDescriptor:'descriptor.json',binding:expected};
  const m={openStorage(){return {};},createAdapter(){return {};},sample(){},
    runNumericalBody(){if(fault==='primary') throw Error('SIMULATED_NUMERIC_ERROR');return 2660;}};
  return {run:()=>target(ctx,retained,m),retained};
}
const passed=rehearsal();
assert.equal(passed.run(),2660);
assert.equal(passed.retained.processes.length,0);
check('bootstrapReuse','IGAPS_PJSR_BOOTSTRAP_CONTEXT',passed.run);
const primary=rehearsal('primary');
check('primaryFailure','SIMULATED_NUMERIC_ERROR',primary.run);
assert.equal(primary.retained.processes.length,0);
const close=rehearsal('close');
check('uncertainBridgeExit','IGAPS_PJSR_BRIDGE_RETAINED',close.run);
assert.equal(close.retained.processes.length,1);
const noStart=rehearsal('start');
check('startFailed','IGAPS_PJSR_BRIDGE_NOT_STARTED',noStart.run);
assert.equal(noStart.retained.processes.length,0);
const crash=rehearsal('crash');
check('abnormalBridgeExit','IGAPS_PJSR_BRIDGE_RETAINED',crash.run);
assert.equal(crash.retained.processes.length,1);
async function gate() {
  const {enter}=require('./bootstrap_entry.cjs');
  const next={...body,ticketId:'40000000-4000-4000-9000-000000000004'};
  packet(next);
  let dispatch=0;
  const endpoint={serve(options) {
    assert.deepEqual(options.launchContext,launchContext);
    dispatch++;
    return 'SIMULATED_ENDPOINT';
  }};
  assert.equal(await enter({policy:opts,endpoint,input:{},output:{}}),'SIMULATED_ENDPOINT');
  await assert.rejects(enter({policy:opts,endpoint,input:{},output:{}}),{code:'EEXIST'});
  assert.equal(dispatch,1);
  controls.dispatchReplay='EEXIST';
  const findings={positive:true,negativeControls:controls,dispatchedExactlyOnce:true,
    cryptographicSignaturesActual:true,actualNativeExecution:false,externalProcessSimulated:true};
  fs.writeFileSync(path.join(root,'riepilogo.json'),JSON.stringify(findings,null,2)+'\n',{flag:'wx'});
}
gate().catch(error=>{console.error(error);process.exitCode=1;});
