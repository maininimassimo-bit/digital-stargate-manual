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
