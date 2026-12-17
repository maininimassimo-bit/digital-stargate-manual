"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {createHash} = require("node:crypto");
const root = process.argv[2];
const hash = data => createHash("sha256").update(data).digest("hex");
const binding = fs.readFileSync(path.join(root, "binding.json"));
assert.equal(hash(binding), "960c0ecbf0e85421dd09690b00b2e938c7bac25090679e79eea41e28726491d4");
const raw = fs.readFileSync(path.join(__dirname, "factory.js"));
const sandbox = vm.createContext({});
vm.runInContext(raw.toString("utf8"),sandbox);
const factory = sandbox.prepareCenteredDrizzleParameters;
let executionCalls = 0;
function simulatedProcess(packet, fault = null) {
    class Mock {
        constructor() {
            for (const key of Object.keys(packet)) {
                if (!key.endsWith("Symbol") && key !== fault && key !== "dropShrink")
                    this[key] = null;
            }
            this.kernelFunction = null;
            this.onError = null;
            if (fault === "dropShrink")
                Object.defineProperty(this,"dropShrink",{get:()=>0,set:()=>{}});
            else
                this.dropShrink = 0;
        }
        executeGlobal() {
            executionCalls++;
            throw Error("synthetic process must not run");
        }
    }
    Mock.Kernel_Square = fault === "enum" ? 17 : 0;
    Mock.Abort = 1;
    return Mock;
}
const arms = JSON.parse(binding).arms;
let checked = 0;
for (const arm of arms) {
    const bytes = fs.readFileSync(arm.boundPacketPath);
    assert.equal(hash(bytes),arm.boundPacketSha256);
    const packet = JSON.parse(bytes);
    const model = simulatedProcess(packet);
    const result = factory(packet,model,1719);
    assert.equal(result.process.inputData[0][1],arm.boundSidecarPath);
    assert.equal(result.observed.scale,1);
    assert.equal(result.observed.dropShrink,1);
    assert.equal(result.observed.kernelFunction,0);
    assert.equal(result.observed.onError,1);
    checked++;
}
const exemplar=JSON.parse(fs.readFileSync(arms[0].boundPacketPath));
const refusals = {
    wrongBuild: () => factory(exemplar,simulatedProcess(exemplar),1706),
    relativePath: () => factory({...exemplar,inputData:[[true,"unbound.xdrz",""]]},simulatedProcess(exemplar),1719),
    wrongEnum: () => factory(exemplar,simulatedProcess(exemplar,"enum"),1719),
    missingProperty: () => factory(exemplar,simulatedProcess(exemplar,"originX"),1719),
    setterMismatch: () => factory(exemplar,simulatedProcess(exemplar,"dropShrink"),1719),
};
for (const check of Object.values(refusals))
    assert.throws(check);
assert.equal(checked,8);
assert.equal(executionCalls,0);
console.log(JSON.stringify({schema:"BKL046_CENTERED_DRIZZLE_FACTORY_MOCK_V1",
    factorySha256:hash(raw),simulatedPacketsChecked:checked,refusals:Object.keys(refusals),
    executeGlobalCalls:executionCalls,nativePropertyReadbackVerified:false}));
