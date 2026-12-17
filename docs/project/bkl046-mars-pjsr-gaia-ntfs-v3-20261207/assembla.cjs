"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const sha = data => crypto.createHash("sha256").update(data).digest("hex");
const [ntfsDir, gaiaDir, output] = process.argv.slice(2);
function pinned(directory, name, pin) {
    const raw = fs.readFileSync(path.join(directory, name));
    assert.equal(sha(raw), pin, name);
    return raw.toString("utf8");
}

function section(raw, start, end) {
    const first = raw.indexOf(start);
    const last = raw.indexOf(end, first + start.length);
    assert.ok(first >= 0 && last > first && raw.indexOf(start, first + start.length) === -1, start);
    return [first, last];
}

function take(raw, update, start, end) {
    const [first, last] = section(raw, start, end);
    const [newFirst, newLast] = section(update, start, end);
    return raw.slice(0, first) + update.slice(newFirst, newLast) + raw.slice(last);
}

const bundle = pinned(ntfsDir, "bundle-pjsr.js", "53e60f40477470f4a9b21c0ae851d40b70b91ad0f8d77b49be827ea34b4ababf");
const gaiaBundle = pinned(gaiaDir, "bundle-pjsr.js", "bbd640dbcd6f1a2a558b4d9868ab725f02f23ff8b9e596845f4b61568a1aeb8b");
const driver = pinned(ntfsDir, "chiamante.js", "45ee800297d5dcfc296760e17dc8e2b409630b870655b31836baf719addfa944");
const gaiaDriver = pinned(gaiaDir, "chiamante.js", "1e02125d89ec65b2a45af773a2d78dbc862033e61afc238e08e6966a0dc4832d");
const mergedBundle = take(bundle, gaiaBundle, "function captureMARSLocalGaia(", 'if (typeof module !== "undefined"');
const mergedDriver = take(driver, gaiaDriver, "            captureGaia() {", "            runSpfc(_,arg) {");
assert.match(mergedBundle, /MARS_ARTIFACT_ALIAS/);
assert.match(mergedBundle, /GAIA_ADMISSION_PROBE_REQUIRED/);
assert.match(mergedDriver, /TERMINAL_RECEIPT_READ_V2/);
assert.match(mergedDriver, /first\.objectId===second\.objectId/);

const combined = mergedBundle + "\n" + mergedDriver;
for (const [file, raw] of Object.entries({
    "bundle-pjsr.js": mergedBundle, "chiamante.js": mergedDriver, "candidata-pjsr.js": combined,
})) {
    fs.writeFileSync(path.join(output, file), raw, {flag: "wx"});
}
console.log(JSON.stringify({bundleSha256: sha(mergedBundle), driverSha256: sha(mergedDriver), combinedSha256: sha(combined)}));
