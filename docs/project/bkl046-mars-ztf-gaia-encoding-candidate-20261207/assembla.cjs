"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const source = process.argv[2];
const target = process.argv[3];
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
function read(name, hash) {
    const bytes = fs.readFileSync(path.join(source, name));
    assert.equal(sha(bytes), hash, name);
    return bytes.toString("utf8");
}
function replaceOnce(text, before, after) {
    const position = text.indexOf(before);
    assert.ok(position >= 0);
    assert.equal(text.indexOf(before, position + before.length), -1);
    return text.slice(0, position) + after + text.slice(position + before.length);
}
const bundlePin = "9256640ca12cb0137c696690e5998f7b0ce35e51b99d499a04b9ac523d57a26a";
const bundle = read("bundle-pjsr.js", bundlePin);
const combined = read("candidata-pjsr.js", "3a24df2759b38dc4b715eb484094f707a67d7ffaa37717290e1884eb5528ea3d");
const driver = read("chiamante.js", "b4aaa305e05fb8e8f0ca49e5567e7cf1ab2976b51d75fc6ba954b707a435819c");
assert.equal(combined, bundle + "\n" + driver);

const nl = bundle.includes("\r\n") ? "\r\n" : "\n";
const candidate = replaceOnce(bundle, "    return { paths, grid };", [
    "    const spectrumBits = query.databaseSpectrumBits;",
    "    requireGaia(spectrumBits === 8, \"GAIA_SPECTRAL_ENCODING_DIFFERS\");",
    "    return { paths, grid, spectrumBits };",
].join(nl));
let test = read("collauda.cjs", "b254926c418d1841b0f8b13e6eff0bb64d83ecbb2a1078b5a0aa509d47793ca7");
const testNl = test.includes("\r\n") ? "\r\n" : "\n";
test = replaceOnce(test, bundlePin, sha(candidate));
const grid = '            this.databaseSpectrumCount=mode==="gaiaGridDifferent"?342:343;';
test = replaceOnce(test, grid, [grid,
    '            if (mode!=="gaiaBitsAbsent")',
    '                this.databaseSpectrumBits=mode==="gaiaBitsDifferent" ||',
    '                    (mode==="gaiaBitsDrift" && counters.gaiaInfo===2)?16:8;',
].join(testNl));
const check = "            assert.equal(observed.after.paths.length,4);";
test = replaceOnce(test, check, [check,
    "            assert.equal(observed.before.spectrumBits,8);",
    "            assert.equal(observed.after.spectrumBits,8);",
].join(testNl));
const loss = '    ["gaiaAdmissionLost","ADMISSION_LOST",5,1]';
test = replaceOnce(test, loss, [
    '    ["gaiaBitsAbsent","GAIA_SPECTRAL_ENCODING_DIFFERS",0,1],',
    '    ["gaiaBitsDifferent","GAIA_SPECTRAL_ENCODING_DIFFERS",0,1],',
    '    ["gaiaBitsDrift","GAIA_SPECTRAL_ENCODING_DIFFERS",17,2],',
    loss,
].join(testNl));
fs.mkdirSync(target);
const files = {
    "bundle-pjsr.js": candidate,
    "candidata-pjsr.js": candidate + "\n" + driver,
    "chiamante.js": driver,
    "collauda.cjs": test,
    "geometria-coni.json": read("geometria-coni.json", "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"),
    "riferimento-orientamento.json": read("riferimento-orientamento.json", "f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725"),
};
for (const [name, content] of Object.entries(files))
    fs.writeFileSync(path.join(target, name), content, {flag: "wx"});
