'use strict';
// One original child, one outstanding command, bounded byte frames. No spawn,
// PID lookup, close, signal, coordinator or automatic retry. The original root
// must retain this owner, all streams and every failed pending operation.
function need(ok,why){if(!ok)throw Error('API_PROBE_CHANNEL_'+why);}
function scopeSignature(scope){
 need(scope&&typeof scope==='object'&&!Array.isArray(scope)&&Object.keys(scope).sort().join(',')==='implementationSha256,operationRef,planSha256,sessionNonce','EXACT_SCOPE');
 for(const key of Object.keys(scope))need(typeof scope[key]==='string'&&new RegExp('^[a-f0-9]{'+(['operationRef','sessionNonce'].includes(key)?32:64)+'}$').test(scope[key]),'SCOPE_VALUE');
 return JSON.stringify(Object.keys(scope).sort().map(k=>[k,scope[k]]));
}
function freezeWire(value){
 if(value!==null&&typeof value==='object'){
  for(const entry of Object.values(value))freezeWire(entry);
  Object.freeze(value);
 }
 return value;
}
class OriginalParentChannel{
 #confirmationClaimed=false;#input;#inputHandle;#inputWrite;
 #wireExit=null;#wireClose=null;#rejectConfirmation=null;
 constructor(child,scope,parse){
  need(child&&child._handle&&Number.isSafeInteger(child.pid)&&child.pid>0&&child.stdin&&child.stdout&&child.stderr&&typeof parse==='function','ORIGINAL_CHILD_AND_PARSER');
  this.child=child;this._child=child;this.pid=child.pid;this.nativeWrap=child._handle;this.streams=[child.stdin,child.stdout,child.stderr];this.streamNativeWraps=this.streams.map(s=>s._handle);
  this.#input=child.stdin;this.#inputHandle=child.stdin._handle;this.#inputWrite=child.stdin.write;
  this.scope=JSON.parse(JSON.stringify(scope));this._scope=scopeSignature(this.scope);this.parse=parse;this._parse=parse;
  this.pending=null;this.lastPending=null;this.observationWaits=[];this.lastResponse=null;this.buffer=Buffer.alloc(0);this.stderr=Buffer.alloc(0);this.frames=[];this.commands=[];this.sequence=0;this.failed=false;this.firstError=null;this.secondaryErrors=[];this.exit=null;this.closed=null;this.bytesRetained=0;
  this.closePromise=new Promise(resolve=>child.once('close',(code,signal)=>{this.#wireClose=Object.freeze({code,signal});this.closed=this.#wireClose;if(this.pending||this.buffer.length||this.#rejectConfirmation)this.fail(Error('ORIGINAL_CLOSE_WITH_PENDING_OR_PARTIAL_RESPONSE'));resolve(this.closed);}));
  const onError=error=>this.fail(error);
  child.once('error',onError);
  for(const stream of this.streams)stream.on('error',onError);
  child.once('exit',(code,signal)=>{this.exit={code,signal};});
  child.stdout.on('data',data=>this.#receive(data));
  child.stderr.on('data',data=>{
   try{need(Buffer.isBuffer(data),'STDERR_BYTES');need(this.stderr.length+data.length<=65536,'STDERR_BOUND');this.stderr=Buffer.concat([this.stderr,data]);}
   catch(error){this.fail(error);}
  });
 }
 fail(error){
  if(!this.failed)this.firstError=error;
  else if(error!==this.firstError&&!this.secondaryErrors.includes(error))this.secondaryErrors.push(error);
  this.failed=true;
  if(this.pending){const p=this.pending;this.pending=null;p.state='FAILED';p.reject(this.firstError);}
  if(this.#rejectConfirmation){
   const reject=this.#rejectConfirmation;this.#rejectConfirmation=null;reject(this.firstError);
  }
 }
 custody(){
  need(!this.failed&&this.child===this._child&&this.child.pid===this.pid&&scopeSignature(this.scope)===this._scope&&this.parse===this._parse,'ORIGINAL_CONTEXT_OR_FAILED');
  need(this.streams.every((s,i)=>s===[this.child.stdin,this.child.stdout,this.child.stderr][i]),'ORIGINAL_STREAMS_CHANGED');
  if(!this.closed)need(this.child._handle===this.nativeWrap||this.exit!==null,'ORIGINAL_NATIVE_WRAP_CHANGED');
 }
 async confirmPendingData(p,line){
  try{
   this.custody();
   need(!this.#confirmationClaimed&&p===this.pending&&p===this.lastPending&&p?.command==='ui-review'
        &&p.state==='AWAITING_SAME_ORIGINAL_RESPONSE'&&!this.exit&&!this.closed,
        'ORIGINAL_SINGLE_PENDING_CONFIRMATION');
   const match=typeof line==='string'&&/^LATEST_IMMUTABLE_UI_REVIEW_V1:([0-9]{6}):(?:000[1-9]|00[1-5][0-9]|006[0-4]):[0-9a-f]{64}:[0-9a-f]{64}$/.exec(line);
   need(match&&match[0]===line&&Number(match[1])===p.sequence,'CONFIRMATION_DATA_FOR_ORIGINAL_SEQUENCE');
   this.#confirmationClaimed=true;
   const stream=this.#input;
   await new Promise((resolve,reject)=>{
    this.custody();
    need(this.child.stdin===stream&&this.#inputHandle&&stream._handle===this.#inputHandle
         &&stream.write===this.#inputWrite&&stream.writable===true&&!stream.destroyed
         &&!stream.writableEnded&&!stream.writableFinished,'ORIGINAL_WRITABLE_CONFIRMATION_PIPE');
    this.#rejectConfirmation=reject;
    this.#inputWrite.call(stream,line+'\n','ascii',err=>{
     if(err){this.fail(err);return;}
     if(this.#rejectConfirmation===reject){this.#rejectConfirmation=null;resolve();}
    });
   });
   this.custody();
  }catch(error){this.fail(error);throw this.firstError;}
 }
 originalExitResponse(){
  this.custody();
  need(this.#wireExit!==null&&this.#wireClose?.code===0&&this.#wireClose.signal===null&&
       !this.pending&&this.lastResponse===this.#wireExit,'ORIGINAL_EXIT_RECEIPT_REQUIRED');
  return this.#wireExit;
 }
 #receive(data){
  try{
   this.custody();need(Buffer.isBuffer(data),'STDOUT_BYTES');this.bytesRetained+=data.length;need(this.bytesRetained<=134217728,'TOTAL_RESPONSE_BOUND');
   this.buffer=Buffer.concat([this.buffer,data]);need(this.buffer.length<=131072,'FRAME_BOUND');
   let newline,settled=null;
   while((newline=this.buffer.indexOf(10))!==-1){
    const raw=Buffer.from(this.buffer.subarray(0,newline+1));this.buffer=Buffer.from(this.buffer.subarray(newline+1));
    need(this.pending!==null&&settled===null,'UNSOLICITED_RESPONSE');const value=freezeWire(this.parse(Uint8Array.from(raw)));
    need(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).sort().join(',')==='command,parentExit0Eligible,protocol,result,scientificAcceptance,scope,sequence','RESPONSE_FIELDS');
    const p=this.pending;
    need(value.protocol==='DSG_CAL_API_PARENT_RESPONSE_V1'&&value.sequence===p.sequence&&Number.isSafeInteger(value.sequence)&&value.command===p.command&&scopeSignature(value.scope)===this._scope&&typeof value.parentExit0Eligible==='boolean'&&value.scientificAcceptance===false,'EXACT_ORIGINAL_RESPONSE');
    need(value.parentExit0Eligible===false||p.command==='exit','UNEXPECTED_EXIT_ELIGIBILITY');
    settled={p,value,raw};
   }
   if(settled){
    need(this.buffer.length===0,'UNSOLICITED_PARTIAL_RESPONSE');const {p,value,raw}=settled;
    if(value.command==='exit'&&value.parentExit0Eligible===true){
     need(this.#wireExit===null,'ORIGINAL_EXIT_REPLAY');
     this.#wireExit=value;
    }
    this.frames.push(raw);this.lastResponse=value;this.pending=null;p.state='RESPONDED';p.response=value;p.raw=raw;p.resolve(value);
   }
  }catch(error){this.fail(error);}
 }
 request(command,payload=null,{timeoutMilliseconds=30000}={}){
  try{
   this.custody();need(!this.pending&&!this.exit&&!this.closed&&!this.child.stdin.destroyed,'ORIGINAL_CHANNEL_NOT_ACTIONABLE');
   need(Number.isSafeInteger(timeoutMilliseconds)&&timeoutMilliseconds>=1&&timeoutMilliseconds<=30000,'BOUNDED_RESPONSE_WAIT');
   const sequence=++this.sequence;need(sequence<=999999,'SEQUENCE_BOUND');
   const value={protocol:'DSG_CAL_API_PARENT_COMMAND_V1',scope:this.scope,sequence,command,payload};const raw=Buffer.from(JSON.stringify(value)+'\n');need(raw.length<=131072,'COMMAND_BOUND');this.commands.push(raw);
   const p={sequence,command,state:'AWAITING_SAME_ORIGINAL_RESPONSE',response:null,raw:null,promise:null,resolve:null,reject:null};
   p.promise=new Promise((resolve,reject)=>{p.resolve=resolve;p.reject=reject;});
   this.pending=p;this.lastPending=p;
   // Observe the original promise BEFORE sending bytes, including synchronous
   // write failures. An expired observation never cancels or resends this work.
   const observed=this.waitResponse({timeoutMilliseconds});
   try{this.child.stdin.write(raw,error=>{if(error)this.fail(error);});}catch(error){this.fail(error);}
   return observed;
  }catch(error){this.fail(error);throw error;}
 }

 waitResponse({timeoutMilliseconds=30000}={}){
  try{
   this.custody();need(Number.isSafeInteger(timeoutMilliseconds)&&timeoutMilliseconds>=1&&timeoutMilliseconds<=30000,'BOUNDED_RESPONSE_WAIT');
   const p=this.lastPending;need(p&&p.promise&&['AWAITING_SAME_ORIGINAL_RESPONSE','RESPONDED'].includes(p.state),'ORIGINAL_PENDING_RESPONSE_REQUIRED');
   need(p===this.pending||p.state==='RESPONDED'&&p.response===this.lastResponse,'SAME_ORIGINAL_RESPONSE_OWNER');
   need(this.observationWaits.length<999999,'OBSERVATION_BOUND');
   const observation={sequence:p.sequence,command:p.command,timeoutMilliseconds,expired:false};this.observationWaits.push(observation);
   return new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>{
     observation.expired=true;
     resolve(Object.freeze({status:'WAIT_SAME_ORIGINAL_RESPONSE',sequence:p.sequence,command:p.command,newActionAllowed:false}));
    },timeoutMilliseconds);
    p.promise.then(value=>{clearTimeout(timer);resolve(value);},error=>{clearTimeout(timer);reject(error);});
   });
  }catch(error){this.fail(error);throw error;}
 }
}
module.exports={OriginalParentChannel};
