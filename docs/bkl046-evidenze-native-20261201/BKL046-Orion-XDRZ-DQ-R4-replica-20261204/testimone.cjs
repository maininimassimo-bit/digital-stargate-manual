'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const vm = require('node:vm');
const readline = require('node:readline');

const [simulator, stage, oracle, out] = process.argv.slice(2);
const pinned = 'e7cdae172ec326c762c548748f653cf9a0109130c5b229fbbefdceec5759f30d';
const operation = 'BKL046_ORION_XDRZ_DQ_R4_REPLICA_001';
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const uuid = value => typeof value === 'string' && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(value);
const stagePlan = JSON.parse(fs.readFileSync(path.join(stage,'plan.json')));
if (stagePlan.mode !== 'SIMULATION_ONLY') throw Error('REPLICA_SCOPE');
const code = fs.readFileSync(simulator);
if (hash(code) !== pinned) throw Error('SIMULATOR_PIN');
const send = value => process.stdout.write(JSON.stringify(value)+'\n');
const channel = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
const fifo = channel[Symbol.asyncIterator]();

async function next() {
    const row = await fifo.next();
    if (row.done || row.value.length > 4096) throw Error('REPLICA_CHANNEL');
    return JSON.parse(row.value);
}

async function main() {
    send({state:'WAIT_BOUND',pid:process.pid});
    const message = await next();
    const keys = ['command','creationFiletime','operation','pid','planSha256','request','reservation'];
    if (JSON.stringify(Object.keys(message).sort()) !== JSON.stringify(keys) ||
        message.command !== 'RUN' || message.operation !== operation ||
        message.pid !== process.pid || !/^[1-9][0-9]+$/.test(message.creationFiletime) ||
        message.planSha256 !== stagePlan.planSha256 || !digest(message.planSha256) ||
        !uuid(message.request) || !uuid(message.reservation)) throw Error('REPLICA_RUN_BINDING');

    const originalWrite = console.log;
    const originalArgv = process.argv;
    try {
        console.log = value => {
            if (JSON.parse(value).simulation !== true) throw Error('REPLICA_SIMULATION_SCOPE');
        };
        process.argv = [process.execPath, simulator, stage, oracle, out];
        vm.compileFunction(code.toString('utf8'), ['require'], {filename:simulator})(require);
    } finally {
        console.log = originalWrite;
        process.argv = originalArgv;
    }
    const receipt = fs.readFileSync(path.join(out,'detector.json'));
    const receiptSha256 = hash(receipt);
    const {command,...binding} = message;
    send({state:'RECEIPT_HELD',...binding,receiptSha256});
    const close = await next();
    if (JSON.stringify(Object.keys(close).sort()) !== JSON.stringify(['command','receiptSha256']) ||
        close.command !== 'EXIT' || close.receiptSha256 !== receiptSha256)
        throw Error('REPLICA_EXIT_BINDING');
    channel.close();
}

main().catch(error => {
    process.stderr.write(String(error)+'\n');
    channel.close();
    process.exitCode = 1;
});

