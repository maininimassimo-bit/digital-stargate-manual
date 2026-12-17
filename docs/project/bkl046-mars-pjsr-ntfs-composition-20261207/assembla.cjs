"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const hash = data => crypto.createHash("sha256").update(data).digest("hex");
const inputs = {
    "bundle-pjsr.js": "53e60f40477470f4a9b21c0ae851d40b70b91ad0f8d77b49be827ea34b4ababf",
    "chiamante.js": "45ee800297d5dcfc296760e17dc8e2b409630b870655b31836baf719addfa944",
};
const [directory, outputFile] = process.argv.slice(2);
const sources = Object.entries(inputs).map(([name, pin]) => {
    const raw = fs.readFileSync(path.join(directory, name));
    assert.equal(hash(raw), pin, name);
    return raw;
});
const output = Buffer.concat([sources[0], Buffer.from("\n"), sources[1]]);
const result = hash(output);
assert.equal(result, "487ec7a06aa192193b1aaf46e4ee15dc58703000e74040d8f7745939b2e55ce1");
fs.writeFileSync(outputFile, output, {flag: "wx"});
console.log(result);
