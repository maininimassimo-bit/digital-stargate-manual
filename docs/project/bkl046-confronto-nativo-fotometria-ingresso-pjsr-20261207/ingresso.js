"use strict";

function runPhotometryVisit(plan, evidence, broker, dependencies) {
    const need = (condition, code) => { if (!condition) throw Error(code); };
    const {scope, table, encoding, orientation} = evidence;
    const {hashText, bindStampAuthority, bindRaster, decodeFits, measure} = dependencies;
    const roles = ["science", "mask"];
    const held = {}, opened = {}, readers = {};
    const windows = new Set();
    need(typeof broker.holdFits === "function" && typeof broker.openFits === "function" &&
        typeof broker.isLive === "function", "PHOTOMETRY_BROKER");
    const guard = () => need(broker.isLive(scope) === true, "PHOTOMETRY_SCOPE_LOST");
    const decoder = decodeFits(encoding);
    const authority = bindStampAuthority(plan,table,scope,
        current => broker.isLive(current), (current, role, reader, spec) => {
            return reader === readers[role] && held[role].sha256 === spec.sha256 &&
                held[role].valid(current,opened[role]) === true;
        },hashText);
    let primary, result;
    try {
        for (const role of roles) {
            guard();
            const spec = plan.images[role];
            const storage = encoding[role === "science" ? "sciimg" : "mskimg"];
            need(spec.sha256 === storage.fitsSha256,"PHOTOMETRY_ENCODING_PIN");
            held[role] = broker.holdFits(scope,plan.field,plan.visit,role,spec.sha256);
            const hold = held[role];
            need(hold && hold.sha256 === spec.sha256 && typeof hold.path === "string" &&
                 typeof hold.valid === "function" && typeof hold.close === "function" &&
                 hold.valid(scope,null) === true,"PHOTOMETRY_INPUT_NOT_HELD");
            const views = broker.openFits(hold.path);
            need(Array.isArray(views),"PHOTOMETRY_WINDOW_INVENTORY");
            for (const view of views) if (view && typeof view.forceClose === "function") windows.add(view);
            need(views.length === 1 && views[0] && views[0] !== opened.science &&
                 windows.has(views[0]),"PHOTOMETRY_WINDOW_COUNT");
            const view = opened[role] = views[0];
            need(hold.valid(scope,view) === true,"PHOTOMETRY_WINDOW_NOT_BOUND");
            const image = view.mainView.image;
            readers[role] = {mainView:{image:{
                width:image.width,height:image.height,numberOfChannels:image.numberOfChannels,
                sample(x,y,c) { return decoder[role](image.sample(x,y,c)); },
            }}};
        }
        const records = bindRaster(plan,readers,orientation,authority,measure);
        guard();
        result = {records, receipt:authority.finish(records)};
    } catch (error) {
        primary = error;
    }
    const cleanupFailures = [];
    for (const view of [...windows].reverse()) {
        try {
            if (view.forceClose() === false) cleanupFailures.push("WINDOW_CLOSE_RETURNED_FALSE");
        } catch (error) {
            cleanupFailures.push("WINDOW_CLOSE_FAILED");
        }
    }
    for (const role of roles.slice().reverse()) {
        if (held[role] && typeof held[role].close === "function") {
            try {
                if (held[role].close() === false) cleanupFailures.push("INPUT_RELEASE_RETURNED_FALSE");
            } catch (error) {
                cleanupFailures.push("INPUT_RELEASE_FAILED");
            }
        }
    }
    if (cleanupFailures.length > 0) {
        const cause = primary ? ":" + String(primary.message || primary) : "";
        throw Error("PHOTOMETRY_CLEANUP:" + cleanupFailures.join(",") + cause);
    }
    if (primary) throw primary;
    guard();
    return result;
}

function photometryPjsrRuntime(heldInputBroker) {
    return {
        isLive(scope) { return heldInputBroker.isLive(scope); },
        holdFits(...args) { return heldInputBroker.holdFits(...args); },
        openFits(path) {
            return ImageWindow.open(path,"","no-normalize non-interactive verbosity 0",true);
        },
    };
}

function photometryPjsrDependencies() {
    return {
        hashText(text) {
            return new CryptographicHash(CryptographicHash.SHA256)
                .hash(ByteArray.stringToUTF8(text)).toHex();
        },
        bindStampAuthority:bindPhotometryStampAuthority,
        bindRaster:bindPhotometryRaster,
        decodeFits:photometryFitsDecoder,
        measure:photometricMeasure,
    };
}
if (typeof module !== "undefined") module.exports = {runPhotometryVisit,photometryPjsrRuntime,photometryPjsrDependencies};
