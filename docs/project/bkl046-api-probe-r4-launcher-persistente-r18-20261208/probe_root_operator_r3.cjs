'use strict';
// Definitions only. The original persistent root supplies source-bound preflight
// and actual CUA evidence outside this module. No automatic entry or recovery.
const {OwnedCommonAdmission}=require('./probe_common_owner_r3.cjs');
const {OriginalParentChannel}=require('./probe_parent_channel_r2.cjs');
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const WORK='O:/dsg-shared-runtime-v3';
const ENTRY_SHA='5d30354c42a29d9bbfe693cbf01085086bf46403cf4763c5419caae19bf7f358';
const BOOTSTRAP_SHA='bc36d62f89e8e51be9714d881321c40680fc8de69fa4c4035e728ba21a7a24cf';
const COMMANDS=new Set(['status','prepare','start','observe','ui-context','supply-terminal','read','retain','ui-review','finalize','release','exit']);
function need(ok,why){if(!ok)throw Error('API_PROBE_ROOT_'+why);}
class OriginalProbeRoot{
 #bindCoordinator;#commit;#confirmed;#reviewPending;#reviewReady;#readyWaitClaimed=false;#selectionSent=false;#key;#storage;#acquireStorage;#admissionInFlight=false;#publication=null;#terminalObserved=false;#exitDispatched=false;
 constructor(host,scope,invocation,{parse,verifyPackage,acquireStorage,bindCoordinator}){
  this.#acquireStorage=acquireStorage;
  need(typeof bindCoordinator==='function','PINNED_COORDINATOR_REQUIRED');
  this.#bindCoordinator=bindCoordinator;
  need(host&&host.fs&&host.cp&&host.crypto&&typeof host.cp.spawn==='function'&&typeof parse==='function'&&typeof verifyPackage==='function','ORIGINAL_HOST_AND_PREFLIGHT');
  need(scope&&Object.keys(scope).sort().join(',')==='implementationSha256,operationRef,planSha256,sessionNonce','EXACT_SCOPE');
  for(const [key,value] of Object.entries(scope))need(typeof value==='string'&&new RegExp('^[a-f0-9]{'+(['operationRef','sessionNonce'].includes(key)?32:64)+'}$').test(value),'SCOPE_VALUE');
  need(invocation&&Object.keys(invocation).sort().join(',')==='argv,executable'&&invocation.executable===PYTHON&&Array.isArray(invocation.argv)&&invocation.argv.length===9&&invocation.argv.slice(0,4).join('|')==='-I|-S|-B|-c','FIXED_VERIFIED_R6_INVOCATION');
  need(typeof invocation.argv[4]==='string'&&invocation.argv[4].length>100&&invocation.argv[4].length<=65536&&invocation.argv.every(x=>typeof x==='string'),'PINNED_ENTRY_LITERAL');
  need(host.crypto.createHash('sha256').update(invocation.argv[4],'ascii').digest('hex')===ENTRY_SHA&&invocation.argv[6]===BOOTSTRAP_SHA,'EXACT_UNCHANGED_R6_ENTRY_AND_BOOTSTRAP_PIN');
  for(const index of [5,7])need(invocation.argv[index].startsWith(WORK+'/')&&!invocation.argv[index].includes('..'),'PINNED_K_BOOTSTRAP_AND_MANIFEST');
  for(const index of [6,8])need(/^[a-f0-9]{64}$/.test(invocation.argv[index]),'BOOTSTRAP_AND_MANIFEST_HASH');
  this.host=host;this.scope=JSON.parse(JSON.stringify(scope));this.invocation=JSON.parse(JSON.stringify(invocation));this.parse=parse;this.verifyPackage=verifyPackage;
  this._host=host;this._scope=JSON.stringify(this.scope);this._invocation=JSON.stringify(this.invocation);this._parse=parse;this._verify=verifyPackage;this._spawn=host.cp.spawn;this.actor=process.pid;
  this.admission=null;this.parent=null;this.channel=null;this.failed=false;this.firstError=null;this.secondaryErrors=[];this.admitAttempted=false;this.releaseAttempted=false;this.history=[];this.lastResponse=null;
 }
 fail(error){if(!this.failed)this.firstError=error;else if(error!==this.firstError)this.secondaryErrors.push(error);this.failed=true;}
 check(){
  need(!this.failed&&process.pid===this.actor&&this.host===this._host&&JSON.stringify(this.scope)===this._scope&&JSON.stringify(this.invocation)===this._invocation&&this.parse===this._parse&&this.verifyPackage===this._verify&&this.host.cp.spawn===this._spawn,'ORIGINAL_ROOT_CONTEXT');
  need(this._verify()===undefined,'COMPLETE_REVIEWED_PACKAGE_VERIFY_OR_THROW');
  if(this.#publication!==null)this.#assertPublicationPhase();
  if(this.#storage!==undefined)this.#storage.assertLive();
 }
 #assertPublicationPhase(){
  const channel=this.channel;
  need(this.admission&&channel&&!this.#exitDispatched&&!this.#terminalObserved
   &&!this.releaseAttempted&&!channel.exit&&!channel.closed&&channel.pending?.command!=='exit',
   'PUBLICATION_AFTER_TERMINAL_OR_RELEASE');
  need(this.#reviewPending&&channel.pending===this.#reviewPending&&channel.lastPending===this.#reviewPending
   &&channel.pending.command==='ui-review'&&channel.pending.state==='AWAITING_SAME_ORIGINAL_RESPONSE',
   'PENDING_ORIGINAL_UI_SELECTION_REQUIRED');
 }
 confirmReadback(sequence,digest){
  this.check();
  const c=this.#commit;
  need(!this.#selectionSent&&c&&this.#publication!==null&&c.publication===this.#publication&&
    c.sequence===sequence&&c.digestHex===digest,'ORIGINAL_CONFIRMED_COMMIT');
  // Independently re-read the exact named receipt before retaining a confirmation.
  const fs=this.host.fs, ordinal=String(sequence).padStart(4,'0');
  const path=WORK+'/native-api-probe-operations/'+this.scope.operationRef+'/ui-review-ready-'+ordinal+'.json';
  const fd=fs.openSync(path,'r');
  try{
   const before=fs.fstatSync(fd,{bigint:true});
   need(before.isFile()&&before.nlink===1n&&before.size>0n&&before.size<=4096n,'CONFIRM_READ_BOUND');
   const bytes=Buffer.alloc(Number(before.size)+1),count=fs.readSync(fd,bytes,0,bytes.length,0);
   const after=fs.fstatSync(fd,{bigint:true}),named=fs.lstatSync(path,{bigint:true});
   need(!named.isSymbolicLink()&&['dev','ino','size','mode','nlink','mtimeNs','ctimeNs','birthtimeNs'].every(
     k=>before[k]===after[k]&&after[k]===named[k]),'CONFIRM_FILE_CHANGED');
   need(count===Number(before.size)&&this.host.crypto.createHash('sha256').update(bytes.subarray(0,count)).digest('hex')===digest,'CONFIRM_READ_DIGEST');
  }finally{fs.closeSync(fd);}
  this.#commit=undefined;
  this.#confirmed=Object.freeze({sequence,digest,pending:this.#reviewPending});
 }
 beginPublication(){
  this.check();need(!this.#selectionSent&&this.#publication===null,'PUBLICATION_PENDING');
  this.#assertPublicationPhase();
  let settle;
  const current=new Promise(resolve=>{settle=resolve;});
  this.#publication=current;
  return ()=>{
   need(this.#publication===current,'PUBLICATION_OWNERSHIP');
   this.#commit=undefined;this.#publication=null;settle();
  };
 }
 async publishReady(phase,sequence,digestHex,observedMs){
  try{
   this.check();need(this.#storage!==undefined,'STORAGE_IDENTITY_NOT_QUALIFIED');
   need(this.#publication!==null,'PUBLICATION_SCOPE_REQUIRED');
   await this.#storage.publishReady(phase,this.scope.operationRef,sequence,digestHex,observedMs);
   if(phase==='COMMIT_READY')this.#commit={publication:this.#publication,sequence,digestHex};
   this.check();
  }catch(error){this.fail(error);throw this.firstError;}
 }
 async checkStorage(){
  try{
   this.check();need(this.#storage!==undefined,'STORAGE_IDENTITY_NOT_QUALIFIED');
   await this.#storage.check();
   this.check();
  }catch(error){this.fail(error);throw this.firstError;}
 }
 async admitOnce(){
  need(!this.#admissionInFlight,'ADMISSION_IN_FLIGHT');
  this.#admissionInFlight=true;
  try{
   this.check();need(!this.admitAttempted,'ADMISSION_CONSUMED');
   need(typeof this.#acquireStorage==='function','STORAGE_IDENTITY_NOT_QUALIFIED');
   this.#storage=await this.#acquireStorage();
   this.check();this.#storage.assertLive();this.admitAttempted=true;
   this.admission=new OwnedCommonAdmission(this.host,this.scope.operationRef,this.#bindCoordinator);
   await this.admission.start('DSG_PARENT_IDENTITY_FD3_V2',()=>{
    this.check();this.#storage.assertLive();this.#key=this.host.crypto.randomBytes(32);this.parent=this._spawn.call(this.host.cp,this.invocation.executable,this.invocation.argv,{env:{...process.env,DSG_BKL051_UI_CONFIRM:this.#key.toString('hex')},cwd:WORK,windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']});
    return this.parent;
   }, parent => {
    this.channel=new OriginalParentChannel(parent,this.scope,this.parse);
   });
   await this.#storage.check();this.check();this.admission.attachTransport(this.channel);
   return await this.send('status');
  }catch(error){
   this.fail(error);
   // Once a coordinator child, parent or reservation is captured, preserve custody for reconciliation.
   const noCoordinatorEffects=this.admission===null||(
    this.admission.guardian===null&&this.admission.parent===null&&
    this.admission.reservation===null&&this.parent===null);
   if(this.#storage!==undefined&&noCoordinatorEffects){
    try{await this.#storage.close();}catch(cleanup){this.fail(cleanup);}
   }
   throw error;
  }finally{this.#admissionInFlight=false;}
 }
 accepted(value){
  if(value&&value.status==='WAIT_SAME_ORIGINAL_RESPONSE'){
   need(value.newActionAllowed===false&&this.channel.lastPending&&this.channel.lastPending.sequence===value.sequence&&this.channel.lastPending.command===value.command,'EXACT_NONTERMINAL_WAIT');
   this.history.push({kind:'WAIT_SAME_ORIGINAL',sequence:value.sequence,command:value.command});return value;
  }
  need(value&&value.protocol==='DSG_CAL_API_PARENT_RESPONSE_V1'&&value.scientificAcceptance===false&&JSON.stringify(value.scope)===JSON.stringify(Object.fromEntries(Object.entries(this.scope).sort())),'EXACT_ORIGINAL_RESPONSE');
  if(value.command==='exit')this.#terminalObserved=true;
  this.lastResponse=value;this.history.push({kind:'RESPONSE',sequence:value.sequence,command:value.command});return value;
 }
 verifyResponseContext(channel){
  this.check();
  need(this.admission&&channel&&this.channel===channel&&this.admission.parent&&
       this.admission.parent.child===this.parent&&channel.child===this.parent,'ORIGINAL_BOUND_PARENT_REQUIRED');
  this.admission.requireLiveGuardian();
  this.#storage.assertLive();
 }
 async #observeResponse(operation){
  try{
   const channel=this.channel;
   this.verifyResponseContext(channel);
   const response=await this.#storage.protect(()=>operation(channel));
   while(this.#publication!==null)await this.#publication;
   this.verifyResponseContext(channel);
   return this.accepted(response);
  }catch(error){this.fail(error);throw this.firstError;}
 }
 async send(command,payload=null,options={}){
  need(this.#publication===null,'PUBLICATION_PENDING');
  return this.#observeResponse(channel=>{
   need(this.#publication===null,'PUBLICATION_PENDING');
   need(COMMANDS.has(command),'CLOSED_COMMAND_SET');
   if(command==='exit')this.#exitDispatched=true;
   if(command==='ui-review'){
    need(payload==='LATEST_IMMUTABLE_UI_REVIEW_V1'&&!this.#reviewPending,'EXACT_SINGLE_UI_SELECTOR');
    const observed=channel.request(command,payload,options);
    this.#reviewPending=channel.pending;
    need(this.#reviewPending&&this.#reviewPending.command===command,'ORIGINAL_UI_REQUEST_NOT_PENDING');
    return observed;
   }
   return channel.request(command,payload,options);
  });
 }
 #assertReviewStderr(channel){
  const stream=channel.child.stderr;
  need(stream&&stream===channel.streams[2]&&stream.readable===true&&!stream.readableEnded&&!stream.destroyed,
    'ORIGINAL_READY_STREAM_CLOSED');
 }
 assertUiSelectionReady(){
  const channel=this.channel;
  this.verifyResponseContext(channel);
  channel.custody();
  this.#assertReviewStderr(channel);
  need(this.#reviewReady?.pending===channel.lastPending&&channel.lastPending===this.#reviewPending&&
    channel.stderr.equals(this.#reviewReady.bytes),'AUTHENTICATED_ORIGINAL_READY_REQUIRED');
 }
 async awaitUiSelectionReady(deadline){
  try{
   const channel=this.channel,pending=this.#reviewPending;
   this.verifyResponseContext(channel);
   this.#assertPublicationPhase();
   need(!this.#readyWaitClaimed&&this.#key&&!this.#selectionSent,'EXACT_ONE_READY_WAIT');
   need(Number.isSafeInteger(deadline)&&Date.now()<deadline,'READY_DEADLINE');
   this.#readyWaitClaimed=true;
   const domain='DSG_BKL051_UI_REVIEW_READY_V1';
   const ordinal=String(pending.sequence).padStart(6,'0');
   const context=[domain,this.scope.operationRef,this.scope.sessionNonce,this.scope.planSha256,
     this.scope.implementationSha256,ordinal].join('|');
   const tag=this.host.crypto.createHmac('sha256',this.#key).update(context,'ascii').digest('hex');
   const expected=Buffer.from(domain+':'+ordinal+':'+tag+'\n','ascii');
   while(Date.now()<deadline){
    channel.custody();
    this.#assertReviewStderr(channel);
    need(this.channel===channel&&this.#reviewPending===pending,'READY_OWNER_CHANGED');
    this.#assertPublicationPhase();
    const received=channel.stderr;
    need(Buffer.isBuffer(received)&&received.length<=expected.length&&
      this.host.crypto.timingSafeEqual(received,expected.subarray(0,received.length)),
      'UNAUTHENTICATED_OR_EXTRA_READY_BYTES');
    if(received.length===expected.length){
     this.verifyResponseContext(channel);
     this.#assertPublicationPhase();
     this.#assertReviewStderr(channel);
     need(Date.now()<deadline&&channel.stderr.equals(expected),'READY_CHANGED_OR_EXPIRED');
     this.#reviewReady={pending,bytes:expected};
     return;
    }
    await new Promise(resolve=>setTimeout(resolve,100));
   }
   throw Error('API_PROBE_ROOT_READY_TIMEOUT');
  }catch(error){this.fail(error);throw this.firstError;}
 }
 async confirmPendingSelection(){
  try{
   const channel=this.channel;
   this.verifyResponseContext(channel);
   need(this.#publication===null&&!this.#selectionSent,'PUBLICATION_OR_SELECTION_IN_FLIGHT');
   this.#assertPublicationPhase();
   const p=this.#reviewPending,c=this.#confirmed;
   this.assertUiSelectionReady();
   need(c&&c.pending===p&&Number.isSafeInteger(p.sequence)&&p.sequence>=1&&p.sequence<=999999,
        'READBACK_FOR_ORIGINAL_PENDING_REQUEST_REQUIRED');
   this.#selectionSent=true;
   this.#confirmed=undefined;
   const payload='LATEST_IMMUTABLE_UI_REVIEW_V1:'+String(p.sequence).padStart(6,'0')+':'
     +String(c.sequence).padStart(4,'0')+':'+c.digest;
   const context=[this.scope.operationRef,this.scope.sessionNonce,this.scope.planSha256,
                  this.scope.implementationSha256,payload].join('|');
   const tag=this.host.crypto.createHmac('sha256',this.#key).update(context,'ascii').digest('hex');
   await this.#storage.protect(()=>{
    this.verifyResponseContext(channel);
    this.#assertPublicationPhase();
    return channel.confirmPendingData(p,payload+':'+tag);
   });
   this.verifyResponseContext(channel);
  }catch(error){this.fail(error);throw this.firstError;}
 }
 async observeSameResponse(options={}){
  need(this.#publication===null,'PUBLICATION_PENDING');
  return this.#observeResponse(channel=>channel.waitResponse(options));
 }
 async releaseCommonOnce(){
  need(this.#publication===null,'PUBLICATION_PENDING');
  try{
   this.check();need(!this.releaseAttempted&&this.admission&&this.channel&&this.lastResponse&&this.lastResponse.command==='exit'&&this.lastResponse.parentExit0Eligible===true,'ORIGINAL_EXIT_RESPONSE_REQUIRED');this.releaseAttempted=true;
   need(this.channel.pending===null&&this.channel.failed===false&&this.channel.closed&&this.channel.closed.code===0&&this.channel.closed.signal===null,'ORIGINAL_PARENT_CLOSE_REQUIRED');
   // The common owner reauthenticates sources and exact active bytes again,
   // then performs only its captured original reservation.release callback.
   await this.#storage.check();
   this.check();need(this.#publication===null,'PUBLICATION_PENDING');
   const result=await this.#storage.protect(()=>{
    this.check();need(this.#publication===null,'PUBLICATION_PENDING');
    return this.admission.release();
   });
   if(this.admission.failed)throw this.admission.firstError;
   await this.#storage.close();
   return result;
  }catch(error){this.fail(error);throw error;}
 }
}
module.exports={OriginalProbeRoot};
