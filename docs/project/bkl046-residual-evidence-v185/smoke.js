/* Phase A only: pin the PJSR ExternalProcess and verify pixelData through host storage. */
function runDrizzlePipeLayoutSmoke(spec, host) {
    const check=(ok, label)=>{if(!ok) throw Error(label);};
    const pin=/^[a-f0-9]{64}$/;
    check(spec.schema==="BKL046_PIPE_LAYOUT_SMOKE_V1" && spec.build===1719 &&
        CoreApplication.versionBuild===1719,"smoke version/build");
    const bindings=spec.context;
    const lease=spec.pipeBinding;
    check(bindings.reservation===lease.reservation && bindings.childPid===lease.pid &&
        bindings.childCreationFiletime===lease.creationFiletime &&
        bindings.descriptorSha256===lease.descriptorSha256 && bindings.bindingSha256===lease.bindingSha256 &&
        pin.test(spec.expectedGeneration) && pin.test(spec.helperSha256) && pin.test(spec.handoffSha256),"smoke binding mismatch");
    check(/^[A-Za-z]:\/.*\/node\.exe$/i.test(spec.helper.exe) &&
        /^O:\/BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+\/endpoint\.cjs$/.test(spec.helper.entry) &&
        /^O:\/BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+\/handoff\.json$/.test(spec.helper.handoff) &&
        spec.helper.entry.slice(0,spec.helper.entry.lastIndexOf("/"))===
            spec.helper.handoff.slice(0,spec.helper.handoff.lastIndexOf("/")),"frozen helper paths");
    check(host.verifyPrerequisites(spec) === true && host.verifyProcess(bindings) === true &&
        ImageWindow.windows.length===0,"admitted and empty original process required");

    const proc=new ExternalProcess;
    let wire=null,closed=false;
    const closeChannel=()=>{
        if(!closed) {closed=true;proc.closeStandardInput();}
    };
    try {
        proc.start(spec.helper.exe,[spec.helper.entry,spec.helper.handoff]);
        check(proc.waitForStarted(5000)===true && Number.isInteger(proc.pid) && proc.pid>0 &&
            host.verifyHelper(bindings,proc.pid,spec.helperSha256)===true,"owned helper start");
        const helperPid=proc.pid;
        const directory=spec.helper.handoff.slice(0,spec.helper.handoff.lastIndexOf("/"));
        wire=openCenteredDrizzlePipe(proc,lease,spec.expectedGeneration,host.hash,5000,
            {proof:{file:spec.helper.handoff,sha256:spec.handoffSha256},directory},closeChannel);
        let witness=null;
        const storage={
            writeOnce:()=>{throw Error("smoke cannot stage output planes");},
            read:()=>{throw Error("smoke cannot read integration");},
            hash:host.hash,
            exists:()=>false
        };
        const witnessHost={
            verifyProcess:host.verifyProcess,bindView:host.bindView,sameView:host.sameView,
            stopRequested:()=>false,
            persistLayout(ctx,id,bytes,hash) {
                check(host.verifyProcess(ctx)===true && witness===null &&
                    String(id)==="DSG_BKL046_F32_LAYOUT" && bytes.length===12,"layout scope");
                wire.writeOnce("layout.f32le",bytes);
                const fromDisk=wire.read("layout.f32le");
                check(fromDisk.length===12 && host.hash(fromDisk)===hash,"layout receipt byte readback");
                witness={bytes:12,sha256:hash};
                return true;
            },
            persistLayoutLink:()=>false
        };
        const runtime=prepareCenteredPjsrRuntime(bindings,storage,witnessHost);
        check(witness!==null && runtime.views().length===0 &&
            host.verifyProcess(bindings)===true,"original PJSR witness retained or unbound");
        wire.close();
        check(proc.waitForFinished(5000)===true && proc.exitCode===0 &&
            proc.stderr.length===0 && proc.stdout.length===0,"helper normal exit");
        return {schema:"BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V1",
            reservation:lease.reservation,descriptorSha256:lease.descriptorSha256,
            helperPid,layout:witness,drizzleIntegrationCalls:0,
            scientificAcceptance:false,releaseAuthorized:false};
    } finally {
        if(wire) wire.close();
        else closeChannel();
    }
}
