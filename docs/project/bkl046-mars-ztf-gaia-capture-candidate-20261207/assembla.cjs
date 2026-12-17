"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const [source, target] = process.argv.slice(2);
const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
function read(name, hash) {
    const bytes = fs.readFileSync(path.join(source, name));
    assert.equal(sha(bytes), hash, name);
    return bytes.toString("utf8");
}
function replaceOnce(text, before, lines) {
    const position = text.indexOf(before);
    assert.ok(position >= 0);
    assert.equal(text.indexOf(before, position + before.length), -1);
    const newline = text.includes("\r\n") ? "\r\n" : "\n";
    return text.slice(0, position) + lines.join(newline) + text.slice(position + before.length);
}

const bundle = read("bundle-pjsr.js", "ccc66fce0ec06fef4391eb6f25fb04c3e95fd6c30ea95cc21da9747493c3844b");
const driver = read("chiamante.js", "b4aaa305e05fb8e8f0ca49e5567e7cf1ab2976b51d75fc6ba954b707a435819c");
const previous = read("candidata-pjsr.js", "c3631df63ae37f4e1655efad0b7affc752b906ab9589b4cb4f8a7a5bfe0c75f1");
assert.equal(previous, bundle + "\n" + driver);

const updated = replaceOnce(driver, "                return finish(null,parent.attestGaia(scope,result));", [
    "                const evidence = JSON.stringify({",
    '                    schema: "BKL046_ZTF_GAIA_OBSERVATION_V1",',
    "                    operation: scope.operation, request: scope.request, reservation: scope.reservation,",
    "                    session: scope.session, subjectSha256: scope.subjectSha256,",
    "                    invocation: orion.invocation, descriptorSha256: orion.descriptorSha256, nonce: orion.nonce,",
    "                    before: result.before, after: result.after,",
    "                    cones: result.cones.map(({id,sourceCount,withFiniteSpectrum}) => ({id,sourceCount,withFiniteSpectrum}))",
    "                });",
    '                ztfRequire(/^[\\x20-\\x7e]{1,8192}$/.test(evidence), "ZTF_PJSR_GAIA_EVIDENCE_ENCODING");',
    "                const evidenceSha256 = hashAscii(evidence);",
    "                const attested = parent.attestGaia(scope,result,evidence);",
    "                const pin = attested && attested.capture;",
    "                ztfRequire(pin && digest.test(evidenceSha256) && pin.sha256===evidenceSha256 &&",
    '                    pin.byteLength===evidence.length, "ZTF_PJSR_GAIA_CAPTURE_DIFFERS");',
    "                return finish(null,attested);",
]);

let test = read("collauda.cjs", "8a5ba0cc1badc090b9afd0344b4c441d94683446c6766ef5cf39ae3ad61f462b");
test = replaceOnce(test, "        attestGaia(_,observed){", ["        attestGaia(_,observed,evidence){"]);
test = replaceOnce(test, '            return result({catalogProfileVerified:true,queryCones:observed.cones.length,capture:make("gaia")});', [
    "            const record=JSON.parse(evidence);",
    "            assert.equal(record.request,scope.request);",
    "            assert.equal(record.reservation,scope.reservation);",
    "            assert.equal(record.session,scope.session);",
    "            assert.equal(record.descriptorSha256,plan.launchDescriptorSha256);",
    "            assert.equal(record.nonce,plan.nonce);",
    "            assert.equal(record.invocation,plan.fields.Orion.invocation);",
    "            assert.deepEqual(record.cones.map(cone=>cone.withFiniteSpectrum),new Array(17).fill(1));",
    '            let capture=make("gaia",evidence);',
    '            if (mode==="gaiaCaptureForeignRequest") {',
    '                const foreign={...record,request:"foreign"};',
    '                capture={...capture,sha256:sha(JSON.stringify(foreign))};',
    "            }",
    '            if (mode==="gaiaCaptureWrongLength") capture.byteLength++;',
    '            if (mode==="gaiaCaptureMissing") capture=null;',
    "            return result({catalogProfileVerified:true,queryCones:observed.cones.length,capture});",
]);
test = replaceOnce(test, 'const inconclusive=simulate("missingDiagnostic");', [
    'const gaiaCaptureFailures=["gaiaCaptureForeignRequest","gaiaCaptureWrongLength","gaiaCaptureMissing"];',
    "for (const mode of gaiaCaptureFailures) {",
    "    const fixture=simulate(mode);",
    '    assert.throws(fixture.execute,{message:"ZTF_PJSR_GAIA_CAPTURE_DIFFERS"});',
    '    assert.deepEqual(fixture.counters.calls,["Gaia"]);',
    "    assert.deepEqual([fixture.counters.gaiaAttested,fixture.counters.opened,fixture.counters.pipeSends],[1,0,0]);",
    "}",
    'const inconclusive=simulate("missingDiagnostic");',
]);
test = replaceOnce(test, "    terminalClaimSentOnOriginalChannel:true,", [
    "    gaiaCaptureFailures,gaiaExactCaptureChecked:true,",
    "    terminalClaimSentOnOriginalChannel:true,",
]);

fs.mkdirSync(target);
const files = {
    "bundle-pjsr.js": bundle,
    "candidata-pjsr.js": bundle + "\n" + updated,
    "chiamante.js": updated,
    "collauda.cjs": test,
    "geometria-coni.json": read("geometria-coni.json", "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"),
    "riferimento-orientamento.json": read("riferimento-orientamento.json", "f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725"),
};
for (const [name, content] of Object.entries(files))
    fs.writeFileSync(path.join(target, name), content, {flag: "wx"});
