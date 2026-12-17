"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const readline = require("node:readline");
const vm = require("node:vm");

const [stage, simulator] = process.argv.slice(2);
const digest = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const simPin = "3c64f27d3cfd74a04bd5609b2f496af9893b702c71f549fa4250c39b785b1a62";
const channel = readline.createInterface({input:process.stdin, crlfDelay:Infinity});
const fifo = channel[Symbol.asyncIterator]();
const send = value => process.stdout.write(JSON.stringify(value)+"\n");

async function next() {
    const row = await fifo.next();
    if (row.done || row.value.length > 4096) throw Error("N11B_REPLICA_CHANNEL");
    return JSON.parse(row.value);
}

async function main() {
    send({state:"WAIT_BOUND",pid:process.pid});
    const message = await next();
    const raw = fs.readFileSync(path.join(stage,"plan.json"));
    const plan = JSON.parse(raw);
    const {command, planFileSha256, ...scope} = message;
    if (scope.pid !== process.pid || scope.leaseMode !== "OFFLINE_FIXTURE" ||
        scope.operation !== "BKL046_N11B_COMBINED_WITNESS_R4_REPLICA_001" ||
        command !== "RUN" || planFileSha256 !== digest(raw))
        throw Error("N11B_REPLICA_SCOPE");
    assert.deepEqual(scope, plan.binding);
    const simulatorBytes = fs.readFileSync(simulator);
    assert.equal(digest(simulatorBytes),simPin);
    const simulate = vm.compileFunction(simulatorBytes.toString("utf8"),["require","console","process"],
                                        {filename:simulator});
    simulate(require,{log(text) { assert.equal(JSON.parse(text).calls,8); }},
             {...process,argv:[process.execPath,simulator,stage,"success"]});
    const receipt = fs.readFileSync(plan.output);
    const receiptSha256 = digest(receipt);
    send({state:"RECEIPT_HELD",...scope,receiptSha256});
    const close = await next();
    assert.deepEqual(close,{command:"EXIT",receiptSha256});
    channel.close();
}

main().catch(error => {
    process.stderr.write(String(error)+"\n");
    channel.close();
    process.exitCode = 1;
});