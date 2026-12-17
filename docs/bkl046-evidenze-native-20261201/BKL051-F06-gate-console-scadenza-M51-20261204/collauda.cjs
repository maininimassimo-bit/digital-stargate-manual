"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const [candidate, report] = process.argv.slice(2);
const digest = raw => crypto.createHash("sha256").update(raw).digest("hex");
const old = fs.readFileSync(path.join(candidate,"launcher","console-review-gate.cjs"));
const next = fs.readFileSync(path.join(__dirname,"console-review-gate.cjs"));
const subject = fs.readFileSync(path.join(candidate,"review-subject.json"));
assert.equal(digest(old),"430d5fbac97cbb35128d6b00a65e53f981aa96dbaaffa39545fada35d59a55be");
assert.equal(digest(subject),"713f174ba03cd23ba82a781fb5043845bf4509137a5740e3f24865fe862f8b9b");

const answer = {accepted:true,consoleSha256:"a".repeat(64)};

function fixture(raw) {
    const module = {exports:{}};
    const timers = new Map();
    const readings = [];
    let now = 0n;
    let id = 0;
    vm.compileFunction(raw.toString("utf8"),["require","module","process","setTimeout","clearTimeout"])(
        require,module,{hrtime:{bigint:()=>readings.length ? readings.shift() : now}},
        callback=>{timers.set(++id,callback);return id;},timer=>timers.delete(timer));
    return {
        gate:module.exports.makeConsoleGate(40),
        at:ms=>{now=BigInt(ms)*1000000n;},
        setReadings:(...ms)=>readings.push(...ms.map(x=>BigInt(x)*1000000n)),
        expire:()=>{for(const callback of [...timers.values()])callback();},
        pending:()=>timers.size
    };
}

async function refused(f, review, error) {
    const pending=f.gate.waitForReview();
    const result=assert.rejects(pending,error);
    assert.throws(()=>f.gate.submitReview(review),error);
    await result;
    assert.equal(f.gate.status().phase,"FENCED");
    assert.equal(f.gate.status().evidence,null);
    assert.equal(f.pending(),0);
    assert.throws(()=>f.gate.submitReview(answer),/CONSOLE_GATE_NOT_WAITING/);
}

async function main() {
    const legacy = fixture(old);
    const previous = legacy.gate.waitForReview();
    legacy.at(41);
    legacy.gate.submitReview(answer);
    assert.equal(await previous,true);

    const passed=[];
    for (const boundary of [40,41]) {
        const f=fixture(next);
        f.setReadings(0,boundary);
        await refused(f,answer,/CONSOLE_GATE_TIMEOUT/);
        passed.push(boundary===40?"deadlineBoundary":"timerDeliveryDelayed");
    }
    const stalled=fixture(next);
    stalled.setReadings(0,39,41);
    await refused(stalled,answer,/CONSOLE_GATE_TIMEOUT/);
    passed.push("expiresDuringValidation");

    const noReading=fixture(next);
    const pending=noReading.gate.waitForReview();
    const timedOut=assert.rejects(pending,/CONSOLE_GATE_TIMEOUT/);
    noReading.at(40);
    noReading.expire();
    await timedOut;
    assert.equal(noReading.gate.status().phase,"FENCED");
    assert.equal(noReading.pending(),0);
    passed.push("noReply");

    const invalid=fixture(next);
    await refused(invalid,{accepted:true,consoleSha256:"invalid"},/CONSOLE_GATE_REVIEW_INVALID/);
    passed.push("malformedEvidenceClearsTimer");

    let touched=0;
    const getter={accepted:true,get consoleSha256(){touched++;return "a".repeat(64);}};
    await refused(fixture(next),getter,/CONSOLE_GATE_REVIEW_INVALID/);
    const proxy=new Proxy(answer,{ownKeys(obj){touched++;return Reflect.ownKeys(obj);}});
    await refused(fixture(next),proxy,/CONSOLE_GATE_REVIEW_INVALID/);
    assert.equal(touched,0);
    passed.push("accessorsAndProxyNeverEvaluated");

    for(const accepted of [true,false]){
        const f=fixture(next);
        const decision=f.gate.waitForReview();
        const evidence={...answer,accepted};
        f.at(39);
        f.gate.submitReview(evidence);
        evidence.accepted=!accepted;
        assert.equal(await decision,accepted);
        assert.equal(f.gate.status().evidence.accepted,accepted);
        assert.equal(f.pending(),0);
        f.expire();
        assert.throws(()=>f.gate.waitForReview(),/CONSOLE_GATE_CONSUMED/);
        passed.push(accepted?"timelyAcceptance":"timelyRejection");
    }
    fs.writeFileSync(report,JSON.stringify({
        schema:"BKL051_F06_CONSOLE_DEADLINE_REHEARSAL_V1",historicalSubjectSha256:digest(subject),
        historicalGateSha256:digest(old),correctedGateSha256:digest(next),legacyAcceptedAfterDeadline:true,
        checkedCases:passed,productionAuthority:false,nativeExecutions:0,canonicalAdmission:false
    },null,2)+"\n",{flag:"wx"});
    console.log(JSON.stringify({passed:passed.length}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});