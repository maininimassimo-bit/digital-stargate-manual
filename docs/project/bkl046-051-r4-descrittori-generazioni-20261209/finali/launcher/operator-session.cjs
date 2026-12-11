'use strict';
// External operator adapter. Caller must supply the already original transport;
// neither this reference check nor a console SHA authenticates human authority.
// Reuses the existing sequence. No spawn, process adoption, IO, timer or budget.
const {makeSequence}=require('./operator-sequence.cjs');
const {makeConsoleGate}=require('./console-review-gate.cjs');
const transports=new WeakSet(),children=new WeakSet();
function makeOperatorSession({transport,readDiagnostic,pause,record,observeNormalClose}){
 if(!transport||typeof transport!=='object'||typeof transport.send!=='function'
  ||!transport.child||typeof transport.child!=='object'||!Number.isSafeInteger(transport.child.pid)
  ||transport.child.pid<=0||!transport.child.stdin||typeof transport.child.stdin!=='object'
  ||![readDiagnostic,pause,record].every(x=>typeof x==='function'))throw Error('OPERATOR_SESSION_CONTEXT');
 if(transports.has(transport)||children.has(transport.child))throw Error('OPERATOR_SESSION_RECONSTRUCTION');
 const child=transport.child,stdin=child.stdin,pid=child.pid,send=transport.send,gate=makeConsoleGate();
 transports.add(transport);children.add(child);
 let phase='NOT_STARTED',consumed=false,promise=null,failure=null;
 const intact=()=>transport.child===child&&child.stdin===stdin&&child.pid===pid&&transport.send===send;
 function assertCustody(){if(!intact())throw Error('OPERATOR_SESSION_CUSTODY_CHANGED');}
 const sequence=makeSequence({
  send:command=>{assertCustody();return send(command);},
  readDiagnostic:()=>{assertCustody();return readDiagnostic();},pause,record,
  inspectConsole:()=>gate.waitForReview(),observeNormalClose
 });
 function status(){return {phase,runAttemptConsumed:consumed,parentPid:pid,
  originalReferencesIntact:intact(),pendingCommand:transport.pending?.command??null,
  driverState:transport.last?.status?.supervisor?.state??null,
  parentExit:transport.exit?{...transport.exit}:null,console:gate.status(),failure,
  operatorAuthorityAuthenticated:false,scientificAcceptance:false};}
 function start(prepare){
  if(consumed)throw Error('OPERATOR_SESSION_CONSUMED');
  consumed=true;phase='RUNNING';
  promise=sequence(prepare).then(result=>{phase='COMPLETED';return result;},error=>{
   phase='STOPPED_NO_RETRY';failure=String(error);throw error;
  });
  // Retain the rejecting original promise without an unhandled-rejection race
  // while the trusted operator inspects the console in a later REPL call.
  promise.catch(()=>{});
  return status();
 }
 function wait(){if(promise===null)throw Error('OPERATOR_SESSION_NOT_STARTED');return promise;}
 function submitConsoleReview(review){gate.submitReview(review);return status();}
 return Object.freeze({start,wait,submitConsoleReview,failConsole:gate.fail,status});
}
module.exports={makeOperatorSession};
