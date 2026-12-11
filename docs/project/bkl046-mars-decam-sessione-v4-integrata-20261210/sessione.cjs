'use strict';

const {openAuthority,verifyChain}=require('../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs');
const {runInstalled}=require('../BKL046-MARS-DECam-Custodia-Senza-Handle-20261209/operatore.cjs');
const {makeController}=require('../BKL046-MARS-DECam-Canale-Differenziale-20261209/canale.cjs');

function need(value,reason){if(!value)throw Error(reason);}

function runSession({python,chain,reader,spawnParent,attachWire,makeSigner,observeWindow,verifyWin32,armExit,
                     runOperator=runInstalled,signerDeadlineMs=12000}){
    const reviewed=verifyChain(chain);
    need([reader?.bind,reader?.sample,spawnParent,attachWire,makeSigner,observeWindow,verifyWin32,armExit,runOperator]
        .every(value=>typeof value==='function'),'DECAM_SESSION_CONFIGURATION');
    let fd3,nativeScope,claim,child,requestedStart,started=false,requestedClose,exitObserver,exitRecord,release;
    const readLease=()=>reader.sample();
    const live=()=>{
        if(!child||child.exitCode!==null) return false;
        try {return readLease().originalParentPid===child.pid;}
        catch {return false;}
    };
    const readWindow=verifyOriginal=>{
        need(started&&live(),'DECAM_SESSION_WINDOW_BEFORE_START');
        return observeWindow({scope:nativeScope,verifiedStart:requestedStart,verifyOriginal,live});
    };
    const verifiedWindow=()=>readWindow(verifyWin32);
    const authority=openAuthority({...chain,readReservation:readLease,
        readOriginal:verifiedWindow,
        readTerminal(){const value=verifiedWindow();return {...value,receiptSha256:value.terminalSha256};},
        verifyExit(proof){
            return exitRecord?.originalHandleVerified===true&&exitRecord?.windowGone===true&&
                ['pid','creationFiletime','exitCode'].every(key=>exitRecord[key]===proof[key])&&
                exitRecord.hwnd===requestedClose?.hwnd&&exitRecord.session===fd3.scope.session;
        }
    });
    return runOperator({
        python,subjectSha256:reviewed.subjectSha256,spawnParent,
        authorizeAcquire(){
            claim=authority.acquire();
            return claim;
        },
        collectBound(ack){
            fd3=reader.bind(ack);
            return fd3;
        },
        attachBound(original,collected,enrollment){
            need(collected===fd3&&enrollment===claim&&original.pid===fd3.scope.originalParentPid,
                'DECAM_SESSION_ORIGINAL');
            child=original;
            const scope=nativeScope=Object.freeze({...fd3.scope,descriptorSha256:reviewed.program.descriptorSha256,nonce:fd3.nonce});
            const issue=makeSigner({scope,claim,readLease,readWindow,live});
            need(typeof issue==='function','DECAM_SESSION_SIGNER');
            const controller=makeController({
                scope,guard:seen=>seen.originalParentPid===child.pid&&live(),
                authority:{...authority,consumeStart(permit,request){
                    const consumed=authority.consumeStart(permit,request);
                    started=consumed===true;
                    return consumed;
                }},
                issueStartPacket(target,signal){
                    requestedStart=target;
                    return issue(target,signal);
                },
                async issueClosePacket(target,signal){
                    requestedClose=target;
                    const ticket=verifiedWindow();
                    need(ticket.frameSha256===target.frameSha256&&ticket.terminalSha256===target.terminalSha256,
                        'DECAM_SESSION_CLOSE_SCOPE');
                    exitObserver=await armExit(ticket);
                    need(typeof exitObserver==='function'&&!signal.aborted,'DECAM_SESSION_EXIT_OBSERVER');
                    return issue(target,signal);
                },
                recordOutcome(proof,grant){
                    need(!release&&grant.claimSha256===claim.claimSha256&&grant.reservation===proof.reservation,
                        'DECAM_SESSION_RELEASE_SCOPE');
                    release=grant;
                    return true;
                },
                reviewedUi:fd3.reviewed_ui,descriptorSha256:reviewed.program.descriptorSha256,signerDeadlineMs
            });
            const wire=attachWire(child,async raw=>{
                if(JSON.parse(raw).verb==='OUTCOME'){
                    need(exitObserver,'DECAM_SESSION_EXIT_OBSERVER');
                    exitRecord=await exitObserver();
                }
                return controller(raw);
            });
            need(typeof wire==='function','DECAM_SESSION_WIRE');
            return ()=>{
                need(!wire(),'DECAM_SESSION_WIRE_FENCED');
                return release;
            };
        }
    });
}

module.exports={runSession};
