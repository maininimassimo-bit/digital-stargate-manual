"use strict";

const ORIENT_OP = "BKL046_MARS_ZTF_ORIENTATION_ONLY";
const ORIENT_FIELDS = ["Orion", "M20"];
const ORIENT_MODES = ["direct", "flipX", "flipY", "flipXY"];
const ORIENT_OFFSETS = [0, 0.5];

function requireOrientation(ok, reason) {
    if (!ok) throw Error(reason);
}

function collectOrientation(scope, plan, runtime) {
    const hex = /^[a-f0-9]{64}$/;
    requireOrientation(scope.operation === ORIENT_OP && scope.reservation === plan.reservation &&
        /^[a-f0-9-]{36}$/.test(scope.reservation) && scope.session > 0 &&
        scope.subjectSha256 === plan.subjectSha256 && hex.test(scope.subjectSha256),
        "ZTF_ORIENTATION_PROBE_SCOPE");

    function guard() {
        requireOrientation(runtime.assertCurrentAdmission(scope) === true &&
            runtime.assertProfileCustody(scope) === true, "ZTF_ORIENTATION_PROBE_ADMISSION");
    }

    const fields = {};
    let pid;
    guard();
    pid = runtime.originalPid();
    requireOrientation(Number.isSafeInteger(pid) && pid > 0, "ZTF_ORIENTATION_PROBE_PID");
    for (const field of ORIENT_FIELDS) {
        const {path, reference} = plan.fields[field];
        guard();
        const pin = runtime.readHeldInput(path);
        requireOrientation(pin.sha256 === reference.input.sha256 && pin.byteLength === reference.input.byteLength &&
            hex.test(pin.sha256), "ZTF_ORIENTATION_PROBE_INPUT");
        const windows = runtime.openReadOnly(path);
        try {
            requireOrientation(Array.isArray(windows) && windows.length === 1,
                "ZTF_ORIENTATION_PROBE_WINDOWS");
            const window = windows[0];
            const image = window.mainView.image;
            const {width, height} = reference;
            requireOrientation(window.hasAstrometricSolution === true && image.width === width &&
                image.height === height && image.numberOfChannels === 1 && image.isReal === true &&
                reference.referenceFrame === "ICRS" && reference.sentinels.length === 5,
                "ZTF_ORIENTATION_PROBE_IMAGE");
            const modes = {};
            for (const name of ORIENT_MODES) {
                guard();
                modes[name] = reference.sentinels.map(row => {
                    const x = name.includes("X") ? width - 1 - row[0] : row[0];
                    const y = name.includes("Y") ? height - 1 - row[1] : row[1];
                    const sample = image.sample(x,y,0);
                    const world = ORIENT_OFFSETS.map(offset => {
                        const point = window.imageToCelestial(x+offset,y+offset);
                        requireOrientation(point && Number.isFinite(point.x) && point.x >= 0 && point.x < 360 &&
                            Number.isFinite(point.y) && Math.abs(point.y) <= 90, "ZTF_ORIENTATION_PROBE_WCS");
                        return [point.x,point.y];
                    });
                    requireOrientation(Number.isFinite(sample), "ZTF_ORIENTATION_PROBE_PIXEL");
                    return {x,y,sample,world};
                });
            }
            guard();
            const current = runtime.readHeldInput(path);
            requireOrientation(current.sha256 === pin.sha256 && current.byteLength === pin.byteLength &&
                runtime.originalPid() === pid, "ZTF_ORIENTATION_PROBE_DRIFT");
            fields[field] = {width,height,input:pin,modes};
        } finally {
            if (Array.isArray(windows)) {
                for (const window of windows) runtime.closeProbeWindow(window);
            }
        }
    }
    guard();
    requireOrientation(runtime.originalPid() === pid, "ZTF_ORIENTATION_PROBE_DRIFT");
    return {schema:"BKL046_ZTF_ORIENTATION_OBSERVATIONS_V1",scope,pid,fields};
}

function runNativeOrientationProbe(scope, plan, security) {
    // These capabilities are bound by the reviewed supervisor to its retained process and inputs.
    function guard() {
        requireOrientation(security.assertCurrentAdmission(scope) === true &&
            security.assertProfileCustody(scope) === true, "ZTF_ORIENTATION_NATIVE_GUARD");
    }
    function readHeldInput(path) {
        guard();
        const field = ORIENT_FIELDS.find(name=>plan.fields[name].path === path);
        requireOrientation(field && security.assertInputHeld(path) === true, "ZTF_ORIENTATION_NATIVE_INPUT");
        const size = new FileInfo(path).size;
        requireOrientation(size === plan.fields[field].reference.input.byteLength && size <= 80*1024**2,
            "ZTF_ORIENTATION_NATIVE_BYTES");
        const raw = File.readFile(path);
        requireOrientation(raw.length === size && new FileInfo(path).size === size &&
            security.assertInputHeld(path) === true, "ZTF_ORIENTATION_NATIVE_INPUT");
        guard();
        const algorithm = new CryptographicHash(CryptographicHash.SHA256);
        return {byteLength:size,sha256:algorithm.hash(raw).toHex()};
    }
    guard();
    const evidence = collectOrientation(scope,plan,{
        assertCurrentAdmission:security.assertCurrentAdmission,
        assertProfileCustody:security.assertProfileCustody,
        originalPid:security.originalPid,
        readHeldInput,
        openReadOnly(path){
            guard();
            requireOrientation(security.assertInputHeld(path) === true, "ZTF_ORIENTATION_NATIVE_INPUT");
            return ImageWindow.open(path,"","no-normalize non-interactive verbosity 0",true);
        },
        closeProbeWindow(window){window.forceClose();}
    });
    guard();
    requireOrientation(security.publishObservation(evidence) === true, "ZTF_ORIENTATION_NATIVE_READBACK");
    return evidence;
}

if (typeof module !== "undefined" && module.exports)
    module.exports = {collectOrientation,runNativeOrientationProbe};
