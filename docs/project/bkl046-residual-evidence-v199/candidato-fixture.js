#engine v8-private
/* Save one original PJSR mono plane. The embedding host owns its process and views. */
function createCenteredDrizzleCapture(context, deps) {
    const {io, ownership, layout} = deps;
    const assert = (ok, why) => { if (!ok) throw Error(why); };
    const state = JSON.stringify(context);
    const byteArray = value => new Uint8Array(value instanceof Uint8Array ? value.slice() : value);
    const checked = callback => {
        assert(JSON.stringify(context) === state && ownership.verifyProcess(context) === true,
            "original process custody");
        return callback();
    };
    const identifier = /^[A-Za-z_][A-Za-z0-9_]{0,127}$/;
    const fileName = /^(identity|centered)-[ab]-float(32|64)\.(integration|weight)\.f32le$/;
    assert(Number.isInteger(context.childPid) && context.childPid>0 &&
        typeof context.childCreationFiletime==="string" && /^[1-9]\d+$/.test(context.childCreationFiletime) &&
        typeof context.reservation==="string" && context.reservation.length>0 &&
        /^[0-9a-f]{64}$/.test(context.descriptorSha256),"qualified identity required");

    // Three exact typed samples verify signed zero and byte order of pixelData.
    const observed = checked(() => layout.observe(context));
    assert(observed && observed.contextJson === state && observed.bitsPerSample === 32 &&
        observed.numberOfChannels === 1 && observed.width === 3 && observed.height === 1,
        "layout observation belongs to original process");
    const sentinels = byteArray(observed.byteData);
    const expected = [0,0,128,63, 0,0,0,128, 0,0,0,62];
    assert(sentinels.length === expected.length && expected.every((word,index)=>sentinels[index]===word),
        "native pixelData little-endian sentinels");
    const layoutSha256=io.hash(sentinels);
    const captured = new Map();

    function capture(viewId, leaf) {
        assert(identifier.test(viewId) && fileName.test(leaf), "scoped output identity");
        assert(!captured.has(viewId) && !io.exists(leaf), "existing capture");
        const owned=checked(() => ownership.findView(context,viewId));
        assert(owned && owned.contextJson===state && owned.id===viewId &&
            owned.handle!=null && typeof owned.stableToken==="string" && owned.stableToken.length,
            "same-process view binding");
        const image=owned.handle.mainView.image;
        assert(owned.handle.isNull===false && owned.handle.mainView.fullId===viewId &&
            image.width===64 && image.height===64 && image.numberOfChannels===1 &&
            image.isReal===true && image.bitsPerSample===32, "raw view metadata");
        const data=byteArray(image.pixelData(0));
        assert(data.byteLength===16384,"exact raw plane length");
        const sha256=io.hash(data);
        assert(/^[0-9a-f]{64}$/.test(sha256),"raw digest");
        checked(() => {
            assert(ownership.sameView(context,viewId,owned.stableToken)===true,
                "view changed during acquisition");
            assert(!io.exists(leaf),"capture destination appeared");
            io.writeOnce(leaf,data);
        });
        const reread=byteArray(io.read(leaf));
        assert(reread.length===data.length && io.hash(reread)===sha256,"raw plane byte readback");
        checked(() => assert(ownership.sameView(context,viewId,owned.stableToken)===true,
            "view changed after readback"));
        captured.set(viewId,{owned,leaf,sha256});
        return {encoding:"Float32LE",geometry:[64,64,1],bytes:data.length,sha256,layoutSha256};
    }

    function closeOwned(viewId) {
        assert(captured.has(viewId),"capture required before cleanup");
        const {owned,leaf,sha256}=captured.get(viewId);
        checked(() => {
            assert(ownership.sameView(context,viewId,owned.stableToken)===true,
                "view changed before cleanup");
            assert(io.hash(io.read(leaf))===sha256,"capture changed before cleanup");
            ownership.closeView(context,viewId,owned.stableToken);
        });
        captured.delete(viewId);
    }

    return {capture,closeOwned};
}

/* PJSR-only runtime construction for the centered Drizzle diagnostic. */
function prepareCenteredPjsrRuntime(context, io, host) {
    const ensure = (test, message) => { if (!test) throw Error(message); };
    const contextJson = JSON.stringify(context);
    const scratchId = "DSG_BKL046_F32_LAYOUT";
    const guarded = callback => {
        ensure(JSON.stringify(context) === contextJson && host.verifyProcess(context) === true,
            "original PixInsight process must be bound");
        return callback();
    };
    const views = () => ImageWindow.windows.map(window => String(window.mainView.fullId));
    const liveView = id => {
        const window = ImageWindow.windowById(id);
        ensure(window && window.isNull === false && String(window.mainView.fullId) === id,
            "PJSR view did not resolve");
        return window;
    };
    ensure(CoreApplication.versionBuild === 1719 && UndoFlag_NoSwapFile === 4294967295,
        "PJSR build or undo flag");
    ensure(typeof io.writeOnce === "function" && typeof io.read === "function" &&
        typeof io.hash === "function" && typeof host.verifyProcess === "function" &&
        typeof host.bindView === "function" && typeof host.sameView === "function" &&
        typeof host.persistLayout === "function" && typeof host.persistLayoutLink === "function" &&
        typeof host.stopRequested === "function","reviewed host transport required");
    ensure(guarded(views).length === 0,"unowned views at startup");

    const layout = { observe() {
        // The scratch view stays open on any mismatch, for the supervisor to inspect.
        return guarded(() => {
            ensure(views().length === 0,"unexpected view before byte-order witness");
            const window = new ImageWindow(3,1,1,32,true,false,scratchId);
            ensure(window && window.isNull === false && String(window.mainView.fullId) === scratchId &&
                JSON.stringify(views()) === JSON.stringify([scratchId]),"scratch view identity");
            const stableToken=host.bindView(context,scratchId,window);
            ensure(typeof stableToken === "string" && stableToken.length,"scratch view token");
            const view=window.mainView;
            view.beginProcess(UndoFlag_NoSwapFile);
            try {
                view.image.setSamples(new Float32Array([1,-0,0.125]),new Rect(0,0,3,1),0);
            } finally {
                view.endProcess();
            }
            const image=view.image;
            ensure(image.width===3 && image.height===1 && image.numberOfChannels===1 &&
                image.isReal===true && image.bitsPerSample===32,"scratch view format");
            const bytes=new Uint8Array(image.pixelData(0));
            const expect=[0,0,128,63,0,0,0,128,0,0,0,62];
            ensure(bytes.length===expect.length && expect.every((value,index)=>bytes[index]===value),
                "PJSR pixelData layout or signed zero");
            const sha256=io.hash(bytes);
            ensure(/^[a-f0-9]{64}$/.test(sha256) && host.persistLayout(context,scratchId,bytes,sha256)===true,
                "layout evidence not persisted");
            guarded(() => {
                ensure(host.sameView(context,scratchId,stableToken,window)===true &&
                    JSON.stringify(views())===JSON.stringify([scratchId]),"scratch view changed");
                window.forceClose();
            });
            ensure(views().length===0,"layout view cleanup did not complete");
            return {contextJson, width:3,height:1,numberOfChannels:1,bitsPerSample:32,byteData:bytes};
        });
    }};

    const checkView = (ctx,id,token) => guarded(() => {
        const window=liveView(id);
        return host.sameView(ctx,id,token,window)===true;
    });
    const ownership = {
        verifyProcess:ctx=>JSON.stringify(ctx)===contextJson && host.verifyProcess(ctx)===true,
        findView: (ctx,id) => guarded(() => {
            ensure(id!==scratchId,"scratch view is not a Drizzle output");
            const window=liveView(id);
            const token=host.bindView(ctx,id,window);
            return {id,stableToken:token,handle:window,contextJson};
        }),
        sameView: checkView,
        closeView: (ctx,id,token) => guarded(() => {
            const window=liveView(id);
            ensure(host.sameView(ctx,id,token,window)===true,"output view substituted");
            window.forceClose();
        })
    };

    const capture=guarded(()=>createCenteredDrizzleCapture(context,{io,ownership,layout}));
    return {build:CoreApplication.versionBuild,Process:DrizzleIntegration,views,
        stopRequested:()=>Boolean(console.abortRequested || host.stopRequested()),
        closeOwned:capture.closeOwned,
        capture: (id,leaf)=>{
            const output=capture.capture(id,leaf);
            ensure(host.persistLayoutLink(context,id,leaf,output)===true,"plane-to-layout receipt not persisted");
            return output;
        }
    };
}

/* Bounded synchronous client for an already-bound PJSR ExternalProcess. */
function openCenteredDrizzlePipe(proc, binding, expectedGeneration, hash, timeoutMs, bootstrap, closeChannel) {
    const ensure=(ok, label)=>{if(!ok) throw Error(label);};
    const hex=/^[0-9a-f]{64}$/;
    const maxFrame=32768;
    const keys=(record,expected)=>record && typeof record==="object" && !Array.isArray(record) &&
        Object.keys(record).length===expected.length && expected.every(k=>Object.prototype.hasOwnProperty.call(record,k));
    ensure(proc && typeof proc.waitForDataWritten==="function" &&
        typeof proc.waitForDataAvailable==="function" && typeof proc.closeStandardInput==="function",
        "authenticated ExternalProcess transport required");
    ensure(keys(binding,["reservation","pid","creationFiletime","descriptorSha256","bindingSha256"]) &&
        hex.test(expectedGeneration) && typeof hash==="function" &&
        Number.isInteger(timeoutMs) && timeoutMs>=100 && timeoutMs<=10000,"pipe context");
    const snapshot=JSON.stringify(binding);
    let seq=bootstrap?-1:0, state="READY", closed=false;
    function closeInput() {
        if (!closed) {
            closed=true;
            if (closeChannel) closeChannel();
            else proc.closeStandardInput();
        }
    }

    function roundtrip(action,args, direct) {
        ensure(state==="READY","transport closed after failure or completion");
        try {
            ensure(JSON.stringify(binding)===snapshot,"binding changed");
            const request=direct ? {seq:++seq,action,proof:args.proof,directory:args.directory} : {seq:++seq,action,args};
            const encoded=JSON.stringify(request);
            ensure(/^[\x20-\x7e]+$/.test(encoded)&&encoded.length<=maxFrame,"outgoing frame");
            const deadline=Date.now()+timeoutMs;
            proc.standardInput=encoded+"\n";
            ensure(proc.waitForDataWritten(Math.max(1,deadline-Date.now())),"native pipe write timed out");
            let text="";
            while (Date.now()<deadline) {
                const err=proc.stderr;
                ensure(err.length===0,"endpoint stderr");
                const incoming=proc.stdout;
                ensure(text.length+incoming.length<=maxFrame,"incoming frame length");
                for(let j=0;j<incoming.length;j++) {
                    const ch=incoming.at(j);
                    ensure(ch===10||(ch>=32&&ch<=126),"ASCII response");
                    text+=String.fromCharCode(ch);
                }
                const cut=text.indexOf("\n");
                if (cut>=0) {
                    ensure(cut===text.length-1 && cut>0,"unexpected trailing response");
                    const answer=JSON.parse(text.slice(0,cut));
                    ensure(answer && answer.ok===true && answer.seq===seq,"endpoint response binding");
                    return answer;
                }
                const remain=deadline-Date.now();
                ensure(remain>0 && proc.waitForDataAvailable(remain),"native pipe reply timed out");
            }
            throw Error("native pipe reply timed out");
        } catch(error) {
            state="FAILED";
            closeInput();
            throw error;
        }
    }

    function checked(callback) {
        ensure(state==="READY","transport closed after failure or completion");
        try {
            return callback();
        } catch(error) {
            state="FAILED";
            closeInput();
            throw error;
        }
    }

    checked(() => {
        if (bootstrap) {
            ensure(keys(bootstrap,["proof","directory"]) && keys(bootstrap.proof,["file","sha256"]) &&
                hex.test(bootstrap.proof.sha256) && typeof bootstrap.directory==="string" &&
                bootstrap.proof.file===bootstrap.directory+"/handoff.json","exact bootstrap envelope");
            const ack=roundtrip("bootstrap",bootstrap,true);
            ensure(keys(ack,["seq","ok","authorityGeneration","handoffSha256"]) &&
                ack.handoffSha256===bootstrap.proof.sha256 && ack.authorityGeneration===expectedGeneration,
                "bootstrap digest or generation mismatch");
        }
        const opened=roundtrip("open",binding);
        ensure(keys(opened,["seq","ok","authorityGeneration"]) &&
            expectedGeneration===opened.authorityGeneration,"foreign endpoint generation");
    });

    return {
        writeOnce(leaf, data) {
            return checked(()=>{
                const bytes=typeof data==="string"?ByteArray.stringToUTF8(data):new ByteArray(data);
                const sha256=hash(bytes);
                ensure(bytes.length>0 && hex.test(sha256),"write input bytes");
                const reply=roundtrip("put",{leaf,sha256,base64:bytes.toBase64()});
                ensure(keys(reply,["seq","ok","leaf","sha256","size"]) && reply.leaf===leaf &&
                       reply.sha256===sha256 && reply.size===bytes.length,"wrong write acknowledgement");
                return {leaf,sha256,bytes:reply.size};
            });
        },
        read(leaf) {
            return checked(()=>{
                const reply=roundtrip("read",{leaf});
                ensure(keys(reply,["seq","ok","leaf","sha256","base64"]) && reply.leaf===leaf &&
                       hex.test(reply.sha256) && typeof reply.base64==="string","wrong read acknowledgement");
                const value=ByteArray.fromBase64(reply.base64);
                ensure(value.toBase64()===reply.base64 && hash(value)===reply.sha256,"received bytes differ");
                return value;
            });
        },
        close() {
            if(state==="READY") state="CLOSED";
            closeInput();
        }
    };
}

/* Phase A only: pin the PJSR ExternalProcess and verify pixelData through host storage. */
function runDrizzlePipeLayoutSmoke(spec, host) {
    const check=(ok, label)=>{if(!ok) throw Error(label);};
    const pin=/^[a-f0-9]{64}$/;
    check(spec.schema==="BKL046_PIPE_LAYOUT_SMOKE_V2" && spec.build===1719 &&
        CoreApplication.versionBuild===1719,"smoke version/build");
    const bindings=spec.context;
    const lease=spec.pipeBinding;
    check(bindings.reservation===lease.reservation && bindings.childPid===lease.pid &&
        bindings.childCreationFiletime===lease.creationFiletime &&
        bindings.descriptorSha256===lease.descriptorSha256 && bindings.bindingSha256===lease.bindingSha256 &&
        pin.test(spec.expectedGeneration) && pin.test(spec.helperSha256) && pin.test(spec.launchNonce),"smoke binding mismatch");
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
        proc.start(spec.helper.exe,[spec.helper.entry,spec.helper.handoff,spec.launchNonce]);
        check(proc.waitForStarted(5000)===true && Number.isInteger(proc.pid) && proc.pid>0,
            "owned helper start");
        const helperPid=proc.pid;
        const directory=spec.helper.handoff.slice(0,spec.helper.handoff.lastIndexOf("/"));
        const handoff=host.awaitHelperHandoff(bindings,helperPid,spec.helperSha256,spec.launchNonce,5000);
        check(handoff && handoff.helperPid===helperPid && handoff.launchNonce===spec.launchNonce &&
            handoff.reservation===lease.reservation && handoff.descriptorSha256===lease.descriptorSha256 &&
            handoff.generation===spec.expectedGeneration && /^[1-9][0-9]{0,19}$/.test(handoff.helperCreationFiletime) &&
            pin.test(handoff.sha256) && pin.test(handoff.helperReadySha256) &&
            host.verifyProcess(bindings)===true && proc.pid===helperPid,"same helper handoff required");
        wire=openCenteredDrizzlePipe(proc,lease,spec.expectedGeneration,host.hash,5000,
            {proof:{file:spec.helper.handoff,sha256:handoff.sha256},directory},closeChannel);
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
        return {schema:"BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V2",
            reservation:lease.reservation,descriptorSha256:lease.descriptorSha256,
            bindingSha256:lease.bindingSha256, childPid:bindings.childPid,
            childCreationFiletime:bindings.childCreationFiletime, helperPid,
            helperCreationFiletime:handoff.helperCreationFiletime, generation:handoff.generation,
            helperReadySha256:handoff.helperReadySha256, handoffSha256:handoff.sha256, layout:witness,
            helperExitCode:proc.exitCode, drizzleIntegrationCalls:0,
            scientificAcceptance:false,releaseAuthorized:false};
    } finally {
        if(wire) wire.close();
        else closeChannel();
    }
}

/* Publish the outcome in the admitted operation's private directory. */
function publishDrizzleLayoutReceipt(spec, host) {
    const handoff = spec.helper.handoff;
    const terminal = handoff.slice(0, handoff.lastIndexOf("/") + 1) + "terminal.json";
    const demand = (ok, reason) => { if (!ok) throw Error(reason); };
    demand(host.verifyPrerequisites(spec) === true && host.verifyProcess(spec.context) === true,
        "terminal publication outside launch scope");
    demand(!File.exists(terminal), "terminal already present");
    const receipt = runDrizzlePipeLayoutSmoke(spec, host);
    demand(host.verifyProcess(spec.context) === true && !File.exists(terminal),
        "terminal collision or process changed");
    const encoded = JSON.stringify(receipt);
    const pin = host.hash(ByteArray.stringToUTF8(encoded));
    demand(/^[a-f0-9]{64}$/.test(pin), "invalid terminal digest");
    File.writeTextFile(terminal, encoded);
    const raw = File.readFile(terminal);
    demand(raw.length === encoded.length && host.hash(raw) === pin &&
        host.verifyProcess(spec.context) === true, "terminal readback or process changed");
    console.writeln(["DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2", receipt.reservation,
        receipt.descriptorSha256, receipt.bindingSha256, pin].join(" "));
    console.flush();
    return receipt;
}

/* Native adapter for the Phase A layout stub. The supervisor owns the mailbox. */
function runFrozenDrizzleLayout(root, launchNonce, descriptorSha256) {
    const require = (ok, reason) => { if (!ok) throw Error(reason); };
    const hex = /^[0-9a-f]{64}$/;
    require(/^O:\/BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+$/.test(root) &&
        hex.test(launchNonce) && hex.test(descriptorSha256), "invalid launcher scope");
    const digest = value => String(new CryptographicHash(256).hash(
        value instanceof ByteArray ? value : new ByteArray(value)).toHex()).toLowerCase();
    let sequence = 0;
    function exchange(action, payload, timeout) {
        const index = ++sequence;
        const request = root + "/supervisor-" + index + "-request.json";
        const response = root + "/supervisor-" + index + "-response.json";
        require(!File.exists(request) && !File.exists(response), "stale supervisor mailbox");
        const body = JSON.stringify({sequence:index, action, launchNonce, descriptorSha256, payload});
        const pin = digest(ByteArray.stringToUTF8(body));
        File.writeTextFile(request, body);
        const deadline = Date.now() + timeout;
        while (!File.exists(response)) {
            require(Date.now() < deadline && !console.abortRequested, "supervisor exchange stopped");
            System.msleep(20);
        }
        require(Date.now() < deadline, "supervisor response expired");
        const raw = File.readFile(response);
        require(raw.length > 0 && raw.length <= 8192, "supervisor response extent");
        const reply = JSON.parse(raw.utf8ToString());
        require(reply.sequence === index && reply.requestSha256 === pin && reply.ok === true,
            "supervisor response does not belong to this request");
        return reply.value;
    }

    const spec = exchange("boot", {}, 10000);
    require(spec && spec.context.descriptorSha256 === descriptorSha256 && spec.launchNonce === launchNonce &&
        spec.helper.entry === root + "/endpoint.cjs" && spec.helper.handoff === root + "/handoff.json",
        "boot response scope differs");
    const scoped = JSON.stringify(spec.context);
    let scratch;
    return publishDrizzleLayoutReceipt(spec, {
        hash:digest,
        verifyPrerequisites: candidate => candidate === spec,
        verifyProcess: context => JSON.stringify(context) === scoped &&
            exchange("verify-process", {context}, 5000) === true,
        awaitHelperHandoff: (context, pid, helperSha256, nonce, timeout) =>
            exchange("helper-handoff", {context, pid, helperSha256, nonce}, timeout),
        bindView(context, id, window) {
            require(JSON.stringify(context) === scoped && !scratch && id === "DSG_BKL046_F32_LAYOUT",
                "unexpected scratch view");
            scratch = window;
            return launchNonce;
        },
        sameView: (context, id, token, window) => JSON.stringify(context) === scoped &&
            id === "DSG_BKL046_F32_LAYOUT" && token === launchNonce && scratch === window,
    });
}

runFrozenDrizzleLayout("O:/BKL046-Drizzle-pipe-smoke-mock", "bbfa03793ce3f788c14b6a1f0a4fe6d9ca14c53b4d5c48dd5c9d5cea9f6fb793", "c4adc952c38851edf91caef3df9eb7defcb7324f7853501c74c409a8bb9f883f");
