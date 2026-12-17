'use strict';
const vm=require('node:vm');
const {verify}=require('./binding-comune.cjs');
const ROOT='K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const ENTRY=ROOT+'/coordinator.py';
const OVERLAY=ROOT+'/f06-release-v1';
const GUARDED_ENTRY=OVERLAY+'/guarded-entry.py';
const BOOTSTRAP="import sys,pathlib,hashlib,os,stat\np=pathlib.Path(sys.argv[1])\nfor a in [p,*p.parents]:\n s=a.lstat()\n if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&0x400:raise RuntimeError('COORDINATOR_ALIAS')\nwith p.open('rb') as f:\n s=os.fstat(f.fileno());raw=f.read(1048577)\nif not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or len(raw)!=s.st_size or len(raw)>1048576 or hashlib.sha256(raw).hexdigest()!=sys.argv[2]:raise RuntimeError('COORDINATOR_SOURCE_CHANGED')\nsys.argv=[str(p),*sys.argv[3:]]\nexec(compile(raw,str(p),'exec',dont_inherit=True),{'__name__':'__main__','__file__':str(p)})\n";
const IDENTITY='DSG_PARENT_IDENTITY_FD3_V2';
const MILESTONE='BKL-051';
const sha=(o,raw)=>o.crypto.createHash('sha256').update(raw).digest('hex');
function verifyInstalled(o) {
 const authority=o.commonAuthority;
 if(!authority||!Buffer.isBuffer(authority.trustRaw))
  throw Error('COORDINATION_COMMON_AUTHORITY_REQUIRED');
 return verify({
  read:leaf=>Buffer.from(o.fs.readFileSync(ROOT+'/'+leaf)),
  trustRaw:authority.trustRaw,
  trustedTrustSha256:authority.trustedTrustSha256,
  trustedSubjectSha256:authority.trustedSubjectSha256,
  trustedCurrentSha256:authority.trustedCurrentSha256,
  expectedF06SubjectSha256:o.subjectSha256,
  expectedRoot:ROOT.replaceAll('/',String.fromCharCode(92)),
 });
}
function authenticate(o){
 const verified=verifyInstalled(o);
 const registryCurrentSha256=verified.currentSha256;
 const guardedPin=sha(o,verified.readVerifiedFile('f06-release-v1/guarded-entry.py'));
 const proxy={spawn(executable,args,options){
  const wanted=['-I','-S','-B',ENTRY,'--milestone',MILESTONE,'--operation',o.draft.operationRef,'--guardian','--identity-v2','--registry-current-sha256',registryCurrentSha256,'--release-with-custody'];
  if(executable!==o.invocation.argv[0]||!Array.isArray(args)||JSON.stringify(args)!==JSON.stringify(wanted))
   throw Error('COORDINATION_GUARD_INVOCATION');
  const child=o.cp.spawn(executable,['-I','-S','-B','-c',BOOTSTRAP,GUARDED_ENTRY,guardedPin,...args.slice(4)],options);
  if(!child||!Number.isSafeInteger(child.pid)||child.pid<=0)throw Error('COORDINATION_CUSTODIAN_PID');
  o.coordinationGuardian=child;
  return child;
 }};
 const module={exports:{}};
 const scopedRequire=id=>id==='node:child_process'?proxy:id==='node:path'?o.require(id):(()=>{throw Error('COORDINATION_IMPORT_DENIED');})();
 vm.runInThisContext('(function(module,exports,require){'+verified.readVerifiedFile('f06-release-v1/original-parent-adapter.cjs').toString('utf8')+'\n})',
   {filename:OVERLAY+'/original-parent-adapter.cjs'})(module,module.exports,scopedRequire);
 return parameters=>module.exports.startOriginal({...parameters,registryCurrentSha256});
}
function readRecord(o,name){
 const raw=Buffer.from(o.fs.readFileSync(ROOT+'/state-v2/'+name));
 if(raw.length===0||raw.length>8192)throw Error('COORDINATION_STATE_SIZE');
 return {raw,value:JSON.parse(raw.toString('utf8'))};
}
function live(o) {
 if(!o.reservation||!o.coordinationGuardian||o.coordinationGuardian.exitCode!==null||
    o.coordinationGuardian.signalCode!==null) throw Error('COORDINATION_CUSTODIAN_GONE');
 const state=readRecord(o,'active.json'),c=state.value;
 if(c.protocol!=='DSG_PI_SERIAL_V1'||c.milestone!==MILESTONE||c.operation!==o.draft.operationRef||
    c.coordinatorPid!==o.coordinationGuardian.pid||typeof c.reservation!=='string'||
    !/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(c.reservation))
  throw Error('COORDINATION_LIVE_OWNER');
 const acquire=readRecord(o,c.reservation+'-acquired.json');
 if(!state.raw.equals(acquire.raw)||(o.coordinationRecord&&c.reservation!==o.coordinationRecord.reservation))
  throw Error('COORDINATION_RESERVATION_CHANGED');
 // Windows FILETIME is wider than a JavaScript safe integer. Compare exact decimal bytes.
 const record=readRecord(o,c.reservation+'-original.json');
 const creationFiletime=[...record.raw.toString('utf8').matchAll(/"creationFiletime"\s*:\s*([0-9]+)\s*[,}]/g)];
 const id=o.reservation.identity;
 if(creationFiletime.length!==1||creationFiletime[0][1]!==id.creationFiletime||
    record.value.pid!==o.reservation.child.pid||record.value.pid!==id.pid||
    record.value.callerPid!==process.pid||record.value.callerPid!==id.callerPid)
  throw Error('COORDINATION_ORIGINAL_IDENTITY_CHANGED');
 const fingerprint=o.coordinationFingerprint;
 if(fingerprint&&(fingerprint.activeSha256!==sha(o,state.raw)||
    fingerprint.originalSha256!==sha(o,record.raw)))
  throw Error('COORDINATION_BOUND_RECORD_CHANGED');
 return {...state,originalRaw:record.raw};
}
async function start(o,spawnOriginal){
 if(o.reservation||o.coordinationFingerprint)throw Error('COORDINATION_ALREADY_BOUND');
 const startOriginal=authenticate(o);
 const reservation=await startOriginal({identityProtocol:IDENTITY,python:o.invocation.argv[0],
   milestone:MILESTONE,operation:o.draft.operationRef,start:spawnOriginal});
 o.reservation=reservation;
 const state=live(o);
 const confirmed=live(o);
 if(!state.raw.equals(confirmed.raw)||!state.originalRaw.equals(confirmed.originalRaw))
  throw Error('COORDINATION_BIND_RECORD_DRIFT');
 Object.defineProperty(o,'coordinationFingerprint',{value:Object.freeze({
   activeSha256:sha(o,state.raw),originalSha256:sha(o,state.originalRaw)})});
 o.coordinationRecord=Object.freeze(state.value);
 o.writeNew(o.execution+'/coordination-reservation.json',state.raw);
 return reservation;
}
async function finish(o,result,{makeCustodyManifest,approve}){
 if(typeof makeCustodyManifest!=='function'||typeof approve!=='function')
  throw Error('COORDINATION_RELEASE_CUSTODY');
 const child=o.child,status=result?.status,sup=status?.supervisor,session=o.session?.status();
 if(result?.state!=='PROTOCOL_COMPLETED_VERIFY_ARTIFACTS'||status!==o.transport.last?.status||status.failed!==false||status.filesReleased!==true||status.driverExitCommitted!==true||sup?.state!=='CLOSED_RETAINED_FILES_RELEASED'||sup.evidenceCopiesVerified!==true||sup.historyAuditRecorded!==true||session?.phase!=='COMPLETED'||session.originalReferencesIntact!==true||child!==o.transport.child||child!==o.reservation.child||o.transport.pending!==null||o.transport.transportError!==null)throw Error('COORDINATION_FORMAL_COMPLETION_REQUIRED');
 let timer;
 try{
  const confirmed=o.parentClose.then(async exit=>{
   if(typeof o.transport.exitJournal?.then!=='function')throw Error('COORDINATION_EXIT_JOURNAL_MISSING');
   await o.transport.exitJournal;
   if(o.transport.transportError)throw Error('COORDINATION_EXIT_JOURNAL_FAILED');
   return exit;
  });
  const exit=await Promise.race([confirmed,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('ORIGINAL_PARENT_EXIT_NOT_OBSERVED')),30000);})]);
  if(exit.code!==0||exit.signal!==null||child.exitCode!==0||child.signalCode!==null||o.transport.exit?.code!==0||o.transport.exit?.signal!==null)throw Error('COORDINATION_ORIGINAL_EXIT_REQUIRED');
 }finally{clearTimeout(timer);}
 if(typeof o.transport.handoffJournal!=='function')throw Error('COORDINATION_FINAL_JOURNAL_CUSTODY');
 const journal=await o.transport.handoffJournal();
 const custody=makeCustodyManifest(journal);
 if(!custody||custody.execution!==o.execution||custody.journal!==journal||
    !/^[a-f0-9]{64}$/.test(o.releaseGrantSha256))
  throw Error('COORDINATION_RELEASE_CUSTODY');
 const reservation=o.coordinationRecord.reservation;
 const confirmation={originalParentPid:child.pid,originalParentOsIdentity:o.reservation.identity,reservation,formalCompletion:true,filesReleased:true,driverExitCommitted:true,originalParentExit:0,scientificAcceptance:false};
 o.writeNew(o.execution+'/coordination-release-prerequisites.json',JSON.stringify(confirmation,null,2));
 const permit=await approve();
 live(o);
 if(permit?.action!=='RELEASE'||permit.reservation!==reservation||
    !Number.isSafeInteger(permit.expiresAtMs)||permit.expiresAtMs<=Date.now())
  throw Error('COORDINATION_RELEASE_AUTHORITY');
 if(o.transport.transportError)throw Error('COORDINATION_EXIT_JOURNAL_FAILED');
 const released=await o.reservation.release({custody,reservation,authority:o.releaseGrantSha256});
 if(released?.status!=='LEASE_RELEASED'||released.releaseProtocol!=='BKL051_RELEASE_WITH_CUSTODY_V1'||
    released.reservation!==reservation)throw Error('COORDINATION_RELEASE_UNCONFIRMED');
 const raw=Buffer.from(o.fs.readFileSync(ROOT+'/state-v2/'+reservation+'-released.json'));
 const receipt=JSON.parse(raw.toString('utf8'));
 const {parentExitCode,releasedUTC,...record}=receipt;
 const original=o.coordinationRecord;
 if(Object.keys(record).length!==Object.keys(original).length||
    !Object.keys(original).every(key=>record[key]===original[key])||
    parentExitCode!==0||typeof releasedUTC!=='string'||!Number.isFinite(Date.parse(releasedUTC))||
    Date.parse(releasedUTC)<Date.parse(original.startedUTC)) throw Error('COORDINATION_RELEASE_RECEIPT');
 o.writeNew(o.execution+'/coordination-host-release-receipt.json',raw);
 o.writeNew(o.execution+'/coordination-released.json',JSON.stringify({...confirmation,status:released.status},null,2));
 return released;
}
function authorityGrant(o,lease){
 if(!o.coordinationFingerprint || !lease || o.reservation!==lease || o.child!==lease.child)throw Error('COORDINATION_HANDOFF_ORIGINAL');
 const state=live(o), next=live(o);
 if(!next.raw.equals(state.raw)||!next.originalRaw.equals(state.originalRaw))
  throw Error('COORDINATION_HANDOFF_RECORD_DRIFT');
 return Object.freeze({operation:state.value.operation,reservation:state.value.reservation,
    guardianPid:state.value.coordinatorPid,...o.coordinationFingerprint});
}
module.exports={start,finish,assertLive:live,verifyInstalled,authorityGrant};
