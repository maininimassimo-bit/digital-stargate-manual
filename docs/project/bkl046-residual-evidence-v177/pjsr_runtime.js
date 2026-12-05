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
