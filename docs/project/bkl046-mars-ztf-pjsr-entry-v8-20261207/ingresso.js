"use strict";

function bindZtfPjsrEntry(plan, library, parent, runtime) {
    const endpoint=plan.xspdEndpoint;
    const prefix="\\\\.\\pipe\\BKL046-MARS-PIPE-";
    if(typeof endpoint!=="string" || !endpoint.startsWith(prefix) ||
       !/^[0-9a-f]{32}$/.test(endpoint.slice(prefix.length)) || endpoint===plan.endpoint)
        throw Error("ZTF_PJSR_ENTRY_XSPD_ENDPOINT");
    let used=false;
    const admitted=()=>parent.assertCurrentAdmission(plan.scope)===true;
    return function execute(){
        if(used) throw Error("ZTF_PJSR_ENTRY_REPLAY");
        used=true;
        if(!admitted() || parent.assertPinnedInputs(plan.scope,plan)!==true ||
           runtime.remainsIsolated(plan.xspd.slot,plan.scope.reservation)!==true)
            throw Error("ZTF_PJSR_ENTRY_ADMISSION");
        const transport=bindZtfXspdSupervisor(endpoint,runtime.openLocalPipe,admitted);
        try {
            const xspd=bindZtfSpectralExports(plan,{
                io:runtime.io,FilterManager:runtime.FilterManager,configure:configureZtfWorkingXspd,
                supervisor:transport.supervisor,remainsIsolated:runtime.remainsIsolated
            });
            const connected=Object.create(parent,{
                prepareSpectralProfile:{value:xspd.prepareSpectralProfile},
                readSpectralProfile:{value:xspd.readSpectralProfile}
            });
            const result=bindZtfPjsrAttempt(plan,library,connected)();
            transport.close();
            return result;
        } catch(error) {
            try { transport.close(); } catch (_) { /* Preserve the original stage failure. */ }
            throw error;
        }
    };
}
