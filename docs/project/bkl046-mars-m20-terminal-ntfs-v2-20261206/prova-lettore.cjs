"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const {bindTerminalReader} = require("./lettore.cjs");
const hash = raw => crypto.createHash("sha256").update(raw).digest("hex");
function canonical(value) {
    if (value === null || typeof value !== "object") return JSON.stringify(value);
    return "{" + Object.keys(value).sort().map(key => JSON.stringify(key) + ":" + canonical(value[key])).join(",") + "}";
}
const {config, packet} = JSON.parse(fs.readFileSync(0, "utf8"));
function read(raw) {
    return bindTerminalReader(() => raw, {...config, packetSha256: hash(raw), assertCurrent: () => true})()
}
assert.equal(read(packet).outcome, "NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW");
for (const [change, error] of [
    [claim => { claim.artifacts.after.objectId = claim.artifacts.before.objectId; }, "M20_READER_ARTIFACT_ALIAS"],
    [claim => { delete claim.artifacts.console.objectId; }, "M20_READER_ARTIFACT_PIN"],
    [claim => { claim.artifacts.after.sha256 = "0".repeat(64); }, "M20_READER_SNAPSHOT_DIFFERS"],
    [claim => { claim.schema = "BKL046_ZTF_M20_TERMINAL_CLAIM_V1"; }, "M20_READER_CLAIM"],
]) {
    const changed = JSON.parse(packet);
    const claim = JSON.parse(changed.claim);
    change(claim);
    changed.claim = canonical(claim);
    assert.throws(() => read(canonical(changed)), {message: error});
}
process.stdout.write("READER_OK\n");
