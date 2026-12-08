'use strict';
// Definitions only. Reuses the exact existing R6 authentication prefix and
// unchanged shared original-parent adapter. No lease, process, recovery or UI
// action occurs on module load. Production root must supply reviewed real IO
// and a source-bound original-parent start callback after full preflight.
const ROOT='K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
function need(ok,why){if(!ok)throw Error('API_PROBE_COMMON_'+why);}
class OwnedCommonAdmission{
 #originalExitResponse;
 #bindCoordinator;
 constructor(host,operation,bindCoordinator){
  need(typeof bindCoordinator==='function','PINNED_COORDINATOR_REQUIRED');
  this.#bindCoordinator=bindCoordinator;
  need(host&&host.fs&&host.crypto&&host.cp&&typeof host.cp.spawn==='function'&&typeof host.require==='function','ORIGINAL_HOST');
  need(typeof operation==='string'&&/^[a-f0-9]{32}$/.test(operation),'OPERATION');
  this.host=host;this._host=host;this.operation=operation;this._operation=operation;this.actor=process.pid;
  this.startAttempted=false;this.releaseAttempted=false;this.failed=false;this.firstError=null;this.secondaryErrors=[];
  this.guardian=null;this.parent=null;this.reservation=null;this.coordinationRecord=null;this.activeRaw=null;this.releaseRaw=null;
  this.transport=null;this._transport=null;this._releaseReservation=null;this.releaseAuthentication=null;
  this._spawn=host.cp.spawn;this._read=host.fs.readFileSync;this._hash=host.crypto.createHash;this._require=host.require;
 }
 fail(error){if(!this.failed)this.firstError=error;else if(this.firstError!==error && !this.secondaryErrors.includes(error))this.secondaryErrors.push(error);this.failed=true;}
 custody(){
  need(!this.failed&&process.pid===this.actor&&this.host===this._host&&this.operation===this._operation,'ORIGINAL_ACTOR_OR_FAILED');
  need(this.host.cp.spawn===this._spawn&&this.host.fs.readFileSync===this._read&&this.host.crypto.createHash===this._hash&&this.host.require===this._require,'ORIGINAL_IO');
 }
 capture(role,child){
  // Keep the returned object BEFORE property validation or listener setup.
  const record={child,role,nativeWrap:null,streams:null,streamNativeWraps:null,close:null,error:null,closePromise:null};
  if(role==='guardian'){need(this.guardian===null,'GUARDIAN_REPLAY');this.guardian=record;}
  else{need(role==='parent'&&this.parent===null,'PARENT_REPLAY');this.parent=record;}
  try {
   need(child && typeof child.once === 'function', 'ORIGINAL_CHILD');
   let resolveClose;
   record.closePromise = new Promise(resolve => { resolveClose = resolve; });
   child.once('error', error => {
    record.error = record.error || error;
    this.fail(error);
   });
   child.once('close', (code, signal) => {
    record.close = {code, signal};
    resolveClose(record.close);
   });
   if (role === 'guardian') {
    this.guardianReleaseStarted = false;
    const recordExit = (code, signal) => {
     if (!this.guardianReleaseStarted || code !== 0 || signal !== null) {
      this.fail(new Error('UNEXPECTED_GUARDIAN_EXIT'));
     }
    };
    child.once('exit', recordExit);
    child.once('close', recordExit);
   }
   record.pid = child.pid;
   record.nativeWrap = child._handle;
   record.streams = [child.stdin, child.stdout, child.stderr];
   need(Number.isSafeInteger(record.pid) && record.pid > 0 &&
        record.nativeWrap && record.streams.every(Boolean), 'ORIGINAL_CHILD');
   record.streamNativeWraps = record.streams.map(stream => stream._handle);
  } catch (error) {
   record.captureError = error;
   this.fail(error);
   throw error;
  }
  return child;
 }
 original(record,{closed=false}={}){
  need(record&&record.child&&record.child.pid===record.pid&&record.streams.every((s,i)=>s===[record.child.stdin,record.child.stdout,record.child.stderr][i]),'ORIGINAL_CHILD_OR_STREAMS_CHANGED');
  if(closed)need(record.close&&record.close.code===0&&record.close.signal===null&&record.child.exitCode===0&&record.child.signalCode===null,'ORIGINAL_CLEAN_CLOSE_REQUIRED');
  else need(record.close===null&&record.error===null&&record.child._handle===record.nativeWrap,'ORIGINAL_LIVE_NATIVE_WRAP_CHANGED');
 }
 requireLiveGuardian(){
  if (this.failed) throw this.firstError;
  try {
   this.custody();
   this.original(this.guardian);
   need(!this.guardianReleaseStarted && this.guardian.child.exitCode === null &&
        this.guardian.child.signalCode === null, 'LIVE_GUARDIAN_REQUIRED');
  } catch (error) {
   this.fail(error);
   throw error;
  }
 }
 authenticate(){
  this.custody();
  const start=this.#bindCoordinator(this.operation,child=>this.capture('guardian',child));
  need(typeof start==='function','BOUND_COORDINATOR');
  return start;
 }
 async start(identityProtocol,startOriginalParent, onParentCaptured){
   need(identityProtocol==='DSG_PARENT_IDENTITY_FD3_V2','IDENTITY_PROTOCOL_REQUIRED_BEFORE_LEASE');
  try{
   this.custody();need(!this.startAttempted&&typeof startOriginalParent==='function','START_CONSUMED');this.startAttempted=true;
   const startOriginal=this.authenticate();
   this.reservation=await startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',python:PYTHON,milestone:'BKL-051',operation:this.operation,start:()=>{
    this.custody();this.original(this.guardian);const parent = this.capture('parent', startOriginalParent());
    if (onParentCaptured) onParentCaptured(parent);
    return parent;
   }});
   this.custody();this.original(this.guardian);this.original(this.parent);
   need(this.reservation.child===this.parent.child&&typeof this.reservation.release==='function','SAME_ORIGINAL_RESERVATION_PARENT');this._releaseReservation=this.reservation.release;
   this.activeRaw=Buffer.from(this._read.call(this.host.fs,ROOT+'/state/active.json'));const claim=JSON.parse(this.activeRaw);
   need(claim.protocol==='DSG_PI_SERIAL_V1'&&claim.milestone==='BKL-051'&&claim.operation===this.operation&&typeof claim.reservation==='string'&&/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(claim.reservation),'ACTUAL_OWN_ACTIVE_BINDING');
    const transfer=this.reservation.identity.launchCustody;
    need(transfer&&transfer.operation===claim.operation&&transfer.reservation===claim.reservation&&
         transfer.guardian?.[0]===claim.coordinatorPid&&claim.coordinatorPid===this.guardian.pid&&
         transfer.parent?.[0]===this.parent.pid,'OWN_ACTIVE_HANDOFF_CHANGED');
    this.coordinationRecord=claim;return this.reservation;
  }catch(error){this.fail(error);throw error;}
 }
 attachTransport(transport){
  try{
   this.custody();need(this.parent&&this.transport===null&&transport&&transport.child===this.parent.child&&transport.streams.every((s,i)=>s===this.parent.streams[i]),'ORIGINAL_PARENT_TRANSPORT');
   need(typeof transport.originalExitResponse==='function','ORIGINAL_EXIT_READER_REQUIRED');
   this.#originalExitResponse=transport.originalExitResponse;
   this.transport=transport;this._transport=transport;
  }catch(error){this.fail(error);throw error;}
 }
 async release(){
  try{
   this.custody();need(!this.releaseAttempted,'RELEASE_CONSUMED');this.releaseAttempted=true;
   const channel=this.transport;
   need(channel&&channel===this._transport&&channel.child===this.parent.child&&channel.pending===null&&channel.failed===false&&channel.closed&&channel.closed.code===0&&channel.closed.signal===null,'ORIGINAL_COMPLETED_TRANSPORT');
   channel.custody();
   need(channel.originalExitResponse===this.#originalExitResponse,'ORIGINAL_EXIT_READER_CHANGED');
   const finalResponse=this.#originalExitResponse.call(channel);
   need(finalResponse&&finalResponse.protocol==='DSG_CAL_API_PARENT_RESPONSE_V1'&&finalResponse.scope.operationRef===this.operation&&finalResponse.command==='exit'&&finalResponse.parentExit0Eligible===true&&finalResponse.scientificAcceptance===false&&finalResponse.result.state==='COMPLETED_FILES_RELEASED'&&finalResponse.result.normalParentZeroEligible===true,'ORIGINAL_FORMAL_PARENT_COMPLETION');
   this.original(this.parent,{closed:true});this.original(this.guardian);
   need(this.reservation&&this.reservation.child===this.parent.child&&this.reservation.release===this._releaseReservation,'ORIGINAL_RESERVATION');
   // File handles have been released by the original parent. Authenticate the
   // unchanged R6 prefix, exact trust descriptor and all common code again at
   // this boundary. Do not call the returned start function or acquire a lease.
   this.authenticate();this.releaseAuthentication=Object.freeze({coordinatorRevalidated:true});
   this.original(this.parent,{closed:true});this.original(this.guardian);
   const current=Buffer.from(this._read.call(this.host.fs,ROOT+'/state/active.json'));need(current.equals(this.activeRaw),'OWN_ACTIVE_CHANGED');
   this.requireLiveGuardian();this.guardianReleaseStarted=true;
   const proof=finalResponse.result.archiveProof;
   need(proof&&proof.operation===this.operation&&proof.reservation===this.coordinationRecord.reservation,
        'ORIGINAL_ARCHIVE_PROOF_SCOPE');
   const result=await this._releaseReservation.call(this.reservation,proof);need(result&&result.status==='LEASE_RELEASED','NORMAL_RELEASE_UNCONFIRMED');
   const guardClose=await this.guardian.closePromise;need(guardClose.code===0&&guardClose.signal===null,'ORIGINAL_GUARDIAN_CLOSE_UNCONFIRMED');
   this.original(this.parent,{closed:true});this.original(this.guardian,{closed:true});
   const raw=Buffer.from(this._read.call(this.host.fs,ROOT+'/state/'+this.coordinationRecord.reservation+'-released.json')),receipt=JSON.parse(raw);
   need(receipt.reservation===this.coordinationRecord.reservation&&receipt.milestone==='BKL-051'&&receipt.operation===this.operation&&receipt.parentExitCode===0&&JSON.stringify(receipt.archiveProof)===JSON.stringify(proof),'ACTUAL_NORMAL_RELEASE_RECEIPT');
   this.releaseRaw=raw;
   // A valid receipt records the effect even when custody failed before close.
   if(this.failed)throw this.firstError;
   return result;
  }catch(error){this.fail(error);throw this.firstError;}
 }
}
module.exports={OwnedCommonAdmission};
