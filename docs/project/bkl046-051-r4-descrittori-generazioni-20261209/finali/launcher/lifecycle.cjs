'use strict';
const {makeOriginalAuthorityChannel}=require('./original-authority.cjs');
// The trusted deployment supplies its authority and console verifiers. No
// signatures, coordinator admission or scientific validity originate here.
function makeLifecycle({operation, prepare, context, coordination, spawnParent, attachTransport, claimJournal, makeSession,
                        verifyAuthority, verifyConsole, observeNormalClose, makeEvidenceManifest, record, authorityBytes}) {
    if(!/^[a-f0-9]{32}$/.test(operation)||prepare?.command!=='PREPARE'||
       !['planSha256','approvalSha256'].every(key=>/^[a-f0-9]{64}$/.test(prepare[key]))||
       ![spawnParent,attachTransport,claimJournal,makeSession,verifyAuthority,verifyConsole,observeNormalClose,makeEvidenceManifest,record].every(fn=>typeof fn==='function'))
        throw Error('F06_LIFECYCLE_CONFIGURATION');
    const authorization=makeOriginalAuthorityChannel({operation,readGrant:coordination.authorityGrant,authorityBytes});
    const command=Object.freeze({...prepare});
    let consumed=false, lease=null, session=null, promise=null, phase='READY', failure=null;
    let approvedClose=null, reviewedWindow=null;

    async function authority(action, reservation) {
        const scope=Object.freeze({action,operation,reservation,planSha256:command.planSha256,
                                   approvalSha256:command.approvalSha256});
        const permit=await verifyAuthority(scope);
        if(!permit||Object.keys(scope).some(key=>permit[key]!==scope[key])||
           permit.authorized!==true||!Number.isSafeInteger(permit.expiresAtMs)||
           permit.expiresAtMs<=Date.now())
            throw Error('F06_LIFECYCLE_AUTHORITY:'+action);
        return Object.freeze({...scope,expiresAtMs:permit.expiresAtMs});
    }

    function live() {
        const state=coordination.assertLive(context).value;
        if(!lease || state.operation!==operation||state.reservation!==context.coordinationRecord.reservation||
           context.child!==lease.child||context.transport?.child!==lease.child)
            throw Error('F06_LIFECYCLE_LEASE');
        authorization.assertBound(context,lease);
        return state.reservation;
    }

    function graphicalScope() {
        if(!session||session.status().console.phase!=='WAITING_OPERATOR')throw Error('F06_CONSOLE_NOT_WAITING');
        return originalWindowScope();
    }

    function originalWindowScope() {
        const reservation=live();
        const response=context.transport.last;
        const supervisor=response?.status?.supervisor;
        const identity=supervisor?.nativeIdentity;
        const pid=identity?.nativeProcessId;
        const filetime=identity?.processCreationFileTime;
        const retainedIndexSha256=supervisor?.retainedIndexSha256;
        if(response?.ok!==true||response.status?.protocol!=='DSG_NATIVE_DARK_DRIVER_V1'||
           response.status.failed!==false||supervisor.state!=='EVIDENCE_COPIES_VERIFIED_NOT_CLOSED'||
           !/^[a-f0-9]{64}$/.test(retainedIndexSha256)||
           supervisor.heldReferenceRetained!==true||supervisor.evidenceCopiesVerified!==true||
           typeof pid!=='string'||!/^[1-9][0-9]{0,9}$/.test(pid)||Number(pid)>0xffffffff||
           Number(pid)===lease.child.pid||typeof filetime!=='string'||!/^[a-f0-9]{16}$/.test(filetime)||
           filetime==='0000000000000000')throw Error('F06_LIFECYCLE_ORIGINAL_NATIVE_IDENTITY');
        return Object.freeze({operation,reservation,parentPid:lease.child.pid,nativePid:Number(pid),
                            nativeCreationFiletime:BigInt('0x'+filetime).toString(),retainedIndexSha256});
    }

    function matchesWindow(a,b) {
        return b && ['operation','reservation','parentPid','nativePid','nativeCreationFiletime','retainedIndexSha256']
            .every(k=>a[k]===b[k]);
    }
    function start() {
        if(consumed)throw Error('F06_LIFECYCLE_CONSUMED');
        consumed=true;
        phase='AUTHORIZING';
        let journals;
        promise=(async()=>{
            await authority('ACQUIRE',null);
            journals=claimJournal();
            lease=await coordination.start(context,()=>{
                const child=spawnParent(journals);
                context.child=child;
                context.transport=attachTransport(child,journals);
                context.parentClose=new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})));
                return child;
            });
            await authorization.deliver(context,lease);
            live();
            const transport=context.transport;
            const send=transport.send;
            transport.send=async message=>{
                const reservation=live();
                if(['PREPARE','START'].includes(message.command)) {
                    await authority(message.command,reservation);
                    if(live()!==reservation)throw Error('F06_LIFECYCLE_LEASE_CHANGED');
                }
                if(message.command==='CLOSE_NATURAL') {
                    if(!approvedClose||approvedClose.reservation!==reservation||
                       !matchesWindow(originalWindowScope(),reviewedWindow)||approvedClose.expiresAtMs<=Date.now())
                        throw Error('F06_LIFECYCLE_CLOSE_CONFIRMATION_DENIED');
                    approvedClose=null;
                }
                return send(message);
            };
            session=makeSession({transport,readDiagnostic:async()=>context.readNativeDiagnostic(),
                pause:ms=>new Promise(resolve=>setTimeout(resolve,ms)),record,
                observeNormalClose:async()=>{
                    const scope=originalWindowScope();
                    if(!matchesWindow(scope,reviewedWindow))throw Error('F06_LIFECYCLE_REVIEWED_NATIVE_CHANGED');
                    const reservation=scope.reservation;
                    const permit=await authority('CLOSE_NATURAL',reservation);
                    function assertCloseAllowed() {
                        if(!matchesWindow(scope,originalWindowScope())||permit.expiresAtMs<=Date.now())
                            throw Error('F06_LIFECYCLE_CLOSE_AUTHORITY_LOST');
                    }
                    assertCloseAllowed();
                    let checkedImmediatelyBeforeAction=false;
                    const evidence=await observeNormalClose(scope,
                        () => {
                            if(checkedImmediatelyBeforeAction)throw Error('F06_LIFECYCLE_CLOSE_REPLAY');
                            assertCloseAllowed();
                            checkedImmediatelyBeforeAction=true;
                            return permit;
                        });
                    if(!checkedImmediatelyBeforeAction)throw Error('F06_LIFECYCLE_CLOSE_CHECK_MISSING');
                    if(!matchesWindow(scope,originalWindowScope())||!matchesWindow(scope,evidence)||
                       evidence.normalCloseObserved!==true||evidence.requiresOriginalNativeHandleExitCheck!==true||
                       !/^[a-f0-9]{64}$/.test(evidence.closePacketSha256)||
                       !Number.isSafeInteger(evidence.nativePid)||evidence.nativePid<=0||
                       !/^[1-9][0-9]{0,19}$/.test(evidence.nativeCreationFiletime))
                        throw Error('F06_LIFECYCLE_NORMAL_CLOSE');
                    approvedClose=permit;
                    record({normalCloseEvidence:evidence});
                    return evidence;
                }});
            context.session=session;
            phase='OPERATING';
            session.start(command);
            const result=await session.wait();
            const reservation=live();
            const receipt=await coordination.finish(context,result,{
                makeCustodyManifest:makeEvidenceManifest,
                approve:()=>authority('RELEASE',reservation),
            });
            if(receipt?.status!=='LEASE_RELEASED')throw Error('F06_LIFECYCLE_RELEASE');
            phase='COMPLETED';
            return {phase,reservation,scientificAcceptance:false};
        })().catch(error=>{
            phase='STOPPED_NO_RETRY';
            failure=String(error);
            record({phase,error:failure});
            throw error;
        });
        promise=promise.finally(async()=>{
            if(context.transport) {
                await context.transport.dispose();
            } else if(journals) {
                await journals.close();
            }
        });
        promise.catch(()=>{});
    }

    async function submitConsole(evidence) {
        try {
            const scope=graphicalScope();
            const checked=await verifyConsole(evidence,scope);
            if(!matchesWindow(scope,graphicalScope())||!matchesWindow(scope,checked)||
               typeof checked.accepted!=='boolean'||
               !/^[a-f0-9]{64}$/.test(checked.consoleSha256))throw Error('F06_CONSOLE_BINDING');
            if(checked.accepted)reviewedWindow=scope;
            session.submitConsoleReview({accepted:checked.accepted,consoleSha256:checked.consoleSha256});
        } catch(error) {
            session?.failConsole(error);
            throw error;
        }
    }

    return Object.freeze({start,submitConsole,graphicalScope,
        status:()=>({phase,failure,session:session?.status()??null}),
        wait:()=>{if(!promise)throw Error('F06_LIFECYCLE_NOT_STARTED');return promise;}});
}
module.exports={makeLifecycle};
