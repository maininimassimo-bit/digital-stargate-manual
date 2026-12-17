"use strict";
const fs = require("node:fs");
const path = require("node:path");

function announceHelper(directory, nonce) {
    if (!/^[a-f0-9]{64}$/.test(nonce) || !path.isAbsolute(directory) ||
        fs.realpathSync.native(directory) !== path.normalize(directory))
        throw new Error("invalid launch directory or nonce");
    const row = {schema:"BKL046_LAYOUT_HELPER_READY_V1", nonce, pid:process.pid, parentPid:process.ppid};
    const raw = Buffer.from(JSON.stringify(row) + "\n");
    const temporary = path.join(directory, "helper-ready.tmp");
    const final = path.join(directory, "helper-ready.json");
    const fd = fs.openSync(temporary, "wx");
    try {
        fs.writeFileSync(fd, raw);
        fs.fsyncSync(fd);
    } finally {
        fs.closeSync(fd);
    }
    // Create the final directory entry without replacing an existing announcement.
    fs.linkSync(temporary, final);
    fs.unlinkSync(temporary);
}

module.exports = {announceHelper};
