'use strict';
// External operator sequence only. No spawn, process adoption, timeout reset or retry.
function makeSequence({send,readDiagnostic,pause,record,inspectConsole,observeNormalClose}) {
  if (![send,readDiagnostic,pause,record,inspectConsole].every(x=>typeof x==='function')) throw Error('SEQUENCE_CONTEXT');
  let consumed=false;
  async function checked(command) {
    const response=await send(command);
    if(!response || response.ok!==true || !response.status || response.status.failed!==false || response.status.protocol!=='DSG_NATIVE_DARK_DRIVER_V1') throw Error('COMMAND_FAILED:'+command.command);
    return response.status;
  }
  async function diagnosticGate() {
    const value=await readDiagnostic();
    if(value!==null) { record({nativeDiagnostic:value}); throw Error('NATIVE_DIAGNOSTIC_PRESENT'); }
  }
  return async function run(prepare) {
    if(consumed) throw Error('SEQUENCE_CONSUMED');consumed=true;
    try {
      if(!prepare || prepare.command!=='PREPARE' || !Number.isSafeInteger(prepare.budgetSeconds) ||
         prepare.budgetSeconds<1 || prepare.budgetSeconds>3600) throw Error('SEQUENCE_PREPARE');
      const initial=await checked({command:'STATUS'});
      if(initial.prepareAttemptConsumed!==false || initial.preparation!==null || initial.supervisor!==null || initial.filesReleased!==false)throw Error('INITIAL_STATE');
      const ready=await checked(prepare);
      if(ready.prepareAttemptConsumed!==true || ready.preparation?.state!=='STAGED_NO_START_GRANT' || ready.preparation?.sourceLocks?.state!=='HELD' || ready.preparation?.staticLocks?.state!=='HELD' || ready.supervisor?.state!=='PREPARED_NO_START_AUTHORITY')throw Error('PREPARED_STATE');
      // No timer, user/tool round-trip or external work between verified PREPARE and START.
      let status=await checked({command:'START'});
      if(status.supervisor?.state!=='RUNNING_OBSERVING' || status.supervisor?.heldReferenceRetained!==true || status.supervisor?.popenReferenceRetained!==true)throw Error('START_STATE');
      while(status.supervisor?.state==='RUNNING_OBSERVING') {
        await diagnosticGate();status=await checked({command:'TICK'});await diagnosticGate();
        if(status.supervisor?.state==='RUNNING_OBSERVING')await pause(100);
      }
      // TICK already checks return; never duplicate CHECK_RETURN.
      if(status.supervisor?.state!=='RETURN_AND_PRODUCT_BYTES_CHECKED_UNRETAINED' || status.supervisor?.productByteCheckRecorded!==true)throw Error('RETURN_STATE');
      status=await checked({command:'AUDIT_HISTORY'});
      if(status.supervisor?.historyAuditRecorded!==true)throw Error('HISTORY_STATE');
      status=await checked({command:'RETAIN'});
      if(status.supervisor?.state!=='EVIDENCE_COPIES_VERIFIED_NOT_CLOSED' || status.supervisor?.evidenceCopiesVerified!==true)throw Error('RETAIN_STATE');
      record({retained:true,status});
      // Trusted operator must preserve and inspect actual native console before closure.
      if(await inspectConsole()!==true)throw Error('CONSOLE_REVIEW_NOT_ACCEPTED');
      // Existing reviewed supervisor enforces original owned handle, budget, scope and policy.
      if(observeNormalClose===undefined) {
        status=await checked({command:'CLOSE_OWNED'});
      } else {
        const observed=await observeNormalClose();
        status=await checked({command:'CLOSE_NATURAL'});
        const receipt=status.supervisor?.nativeClosure;
        if(!receipt||receipt.protocol!=='DSG_DARK_NATURAL_CLOSURE_V1'||
           receipt.exitCode!==0||receipt.closeMethod!=='NATURAL_EXIT_OBSERVED'||receipt.forcedTermination!==false||
           receipt.nativeProcessId!==String(observed.nativePid)||
           !/^[a-f0-9]{16}$/.test(receipt.processCreationFileTime)||
           BigInt('0x'+receipt.processCreationFileTime).toString()!==observed.nativeCreationFiletime)
          throw Error('CLOSE_NATURAL_ORIGINAL_HANDLE_NOT_VERIFIED');
      }
      if(status.supervisor?.state!=='CLOSED_RETAINED_LOCKS_HELD')throw Error('CLOSE_STATE');
      status=await checked({command:'RELEASE_FILES'});
      if(status.filesReleased!==true)throw Error('RELEASE_STATE');
      status=await checked({command:'EXIT'});
      if(status.driverExitCommitted!==true)throw Error('EXIT_STATE');
      const result={state:'PROTOCOL_COMPLETED_VERIFY_ARTIFACTS',status,scientificAcceptance:false};record(result);return result;
    } catch(error) { record({state:'STOPPED_NO_RETRY',error:String(error)});throw error; }
  };
}
module.exports={makeSequence};
