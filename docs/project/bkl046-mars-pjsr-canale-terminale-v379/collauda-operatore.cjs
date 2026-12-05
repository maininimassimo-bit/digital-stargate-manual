'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {bindTerminalRead,inspectCanonical,runCanonical}=require('./operatore.cjs');
const tmp=fs.mkdtempSync(path.join(__dirname,'terminal-fixture-'));
const reservation=crypto.randomUUID();
const folder=path.join(tmp,reservation);
const proof=Buffer.from('isolated proof fixture');
async function main(){
    try {
        fs.mkdirSync(folder);
        let live=true;
        const read=bindTerminalRead(folder,reservation,()=>live);
        assert.throws(()=>read(reservation),{code:'ENOENT'});
        fs.writeFileSync(path.join(folder,'terminal-evidence.json'),proof,{flag:'wx'});
        assert.deepEqual(read(reservation),proof);
        assert.throws(()=>read(crypto.randomUUID()),/PJSR_OPERATOR_TERMINAL_SCOPE/);
        live=false;
        assert.throws(()=>read(reservation),/PJSR_OPERATOR_TERMINAL_SCOPE/);
        let checks=0;
        const drift=bindTerminalRead(folder,reservation,()=>++checks===1);
        assert.throws(()=>drift(reservation),/PJSR_OPERATOR_TERMINAL_DRIFT/);
    } finally {
        fs.rmSync(tmp,{force:true,recursive:true});
    }
    const preflight=inspectCanonical();
    assert(preflight.preflightBlockers.includes('R4_ACTIVE_RESERVATION_PRESENT'));
    let permitCalls=0;
    await assert.rejects(runCanonical(()=>{permitCalls++;}),/PJSR_OPERATOR_PREFLIGHT_BLOCKED/);
    assert.equal(permitCalls,0);
    assert.equal(preflight.pixInsightCount,0);
    const report={terminalRead:true,missingRejected:true,wrongReservationRejected:true,leaseDriftRejected:true,
        activeReservation:preflight.activeReservation,preflightBlockers:preflight.preflightBlockers,
        permitCalls,pixInsightCount:preflight.pixInsightCount};
    fs.writeFileSync(process.argv[2],JSON.stringify(report,null,2)+'\n',{flag:'wx',flush:true});
    console.log(JSON.stringify(report));
}
main().catch(error=>{console.error(error);process.exitCode=1;});