"use strict";

function bindZtfNativeProfile(core, profile, assertProfileCustody) {
    if (!profile || !Number.isInteger(profile.slot) || profile.slot < 2 || profile.slot > 256 ||
        !/^[a-f0-9-]{36}$/.test(profile.reservation) ||
        typeof profile.configDirectory !== "string" ||
        !/^[A-Z]:\/[^\\]+$/.test(profile.configDirectory) ||
        /(?:^|\/)\.{1,2}(?:\/|$)|\/$/.test(profile.configDirectory) ||
        typeof assertProfileCustody !== "function")
        throw Error("ZTF_NATIVE_PROFILE_CONTRACT");

    const {slot, reservation, configDirectory} = profile;
    const suffix = ("00" + slot).slice(-3) + "-pxi.xspd";
    const filters = configDirectory + "/filters-" + suffix;
    const whiteReferences = configDirectory + "/white-references-" + suffix;

    function observedPid() {
        if (core.instance !== slot || core.automationMode !== true ||
            core.versionMajor !== 1 || core.versionMinor !== 9 || core.versionRelease !== 6 ||
            typeof core.configDirPath !== "string" ||
            core.configDirPath.replace(/\/$/, "") !== configDirectory ||
            typeof core.pid !== "string" || !/^[1-9][0-9]{0,9}$/.test(core.pid) ||
            Number(core.pid) > 4294967295 || core.otherInstancesRunning() !== false)
            return null;
        return Number(core.pid);
    }

    return function remainsIsolated(expectedSlot, expectedReservation) {
        if (slot !== expectedSlot || reservation !== expectedReservation)
            return false;
        const pid = observedPid();
        if (pid === null) return false;
        return assertProfileCustody(Object.freeze({
            reservation, slot, pid, configDirectory, filters, whiteReferences
        })) === true && observedPid() === pid;
    };
}
