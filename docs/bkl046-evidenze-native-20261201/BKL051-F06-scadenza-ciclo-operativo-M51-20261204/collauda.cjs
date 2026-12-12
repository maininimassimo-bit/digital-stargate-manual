"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const {EventEmitter} = require("node:events");
const vm = require("node:vm");

const [newDir, oldDir, report] = process.argv.slice(2);
const digest = value => crypto.createHash("sha256").update(value).digest("hex");
const operation = "05664aa9514d4debb235d72284e00693";
const reservation = "bac4739b-0b62-4ad2-8e15-05ede153c6bd";
const pin = "2".repeat(64);

function packages(directory, clock, timers) {
    const cache = new Map();
    function load(name) {
        if (cache.has(name)) return cache.get(name).exports;
        const module = {exports:{}};
        cache.set(name,module);
        const source = fs.readFileSync(path.join(directory,name),"utf8");
        const localRequire = id => {
            if (id === "./original-authority.cjs") {
                return {makeOriginalAuthorityChannel:()=>({deliver:async()=>{},assertBound:()=>{}})};
            }
            if (id.startsWith("./")) return load(id.slice(2));
            return require(id);
        };
        const timeout = name === "console-review-gate.cjs" ? timers.add : setTimeout;
        const cancel = name === "console-review-gate.cjs" ? timers.remove : clearTimeout;
        vm.compileFunction(source,["require","module","process","setTimeout","clearTimeout"])(
            localRequire,module,{hrtime:{bigint:()=>clock.now}},timeout,cancel);
        return module.exports;
    }
    return {life:load("lifecycle.cjs"),session:load("operator-session.cjs")};
}

function protocol(command, variant) {
    const outer = {failed:false,protocol:"DSG_NATIVE_DARK_DRIVER_V1"};
    const retained = {state:"EVIDENCE_COPIES_VERIFIED_NOT_CLOSED",heldReferenceRetained:true,
                      evidenceCopiesVerified:true,retainedIndexSha256:pin,
                      nativeIdentity:{nativeProcessId:"5320",processCreationFileTime:"01dd8877ae0033ab"}};
    const answers = {
        STATUS:{prepareAttemptConsumed:false,preparation:null,supervisor:null,filesReleased:false},
        PREPARE:{prepareAttemptConsumed:true,preparation:{state:"STAGED_NO_START_GRANT",
                sourceLocks:{state:"HELD"},staticLocks:{state:"HELD"}},supervisor:{state:"PREPARED_NO_START_AUTHORITY"}},
        START:{supervisor:{state:"RUNNING_OBSERVING",heldReferenceRetained:true,popenReferenceRetained:true}},
        TICK:{supervisor:{state:"RETURN_AND_PRODUCT_BYTES_CHECKED_UNRETAINED",productByteCheckRecorded:true}},
        AUDIT_HISTORY:{supervisor:{historyAuditRecorded:true}},
        RETAIN:{supervisor:retained},
        CLOSE_NATURAL:{supervisor:{state:"CLOSED_RETAINED_LOCKS_HELD",
            nativeClosure:{protocol:"DSG_DARK_NATURAL_CLOSURE_V1",exitCode:0,
                           closeMethod:"NATURAL_EXIT_OBSERVED",forcedTermination:false,nativeProcessId:"5320",
                           processCreationFileTime:retained.nativeIdentity.processCreationFileTime}}},
        RELEASE_FILES:{filesReleased:true},
        EXIT:{driverExitCommitted:true}
    };
    assert.ok(Object.hasOwn(answers,command));
    return {ok:true,status:{...outer,...answers[command]}};
}

async function scenario(directory, scenario) {
    const clock = {now:0n};
    const storage = new Map();
    let next = 0;
    const timers = {
        add:callback=>{storage.set(++next,callback);return next;},
        remove:id=>storage.delete(id)
    };
    const {life,session} = packages(directory,clock,timers);
    const trace = {driver:[],authority:[],releaseCalls:0,closeActions:0,custodyCalls:0};
    const child = new EventEmitter();
    child.pid=4560;
    child.stdin={};
    const context = {execution:"O:/fixture",readNativeDiagnostic:()=>null};
    let verifyStarted;
    const heard = new Promise(resolve=>{verifyStarted=resolve;});
    let provide;
    const verification = new Promise(resolve=>{provide=resolve;});
    let consoleScope;
    const transport = {
        child,last:null,pending:null,exit:null,
        async send(message) {
            trace.driver.push(message.command);
            transport.last=protocol(message.command,scenario);
            return transport.last;
        }
    };
    const coordination = {
        authorityGrant:()=>{throw Error("fixture never loads a production grant");},
        async start(ctx,create) {
            const original=create();
            ctx.coordinationRecord={operation,reservation};
            return {child:original};
        },
        assertLive:()=>({value:{operation,reservation}}),
        async finish(_ctx,result,{approve}) {
            assert.equal(result.state,"PROTOCOL_COMPLETED_VERIFY_ARTIFACTS");
            await approve();
            trace.releaseCalls++;
            return {status:"LEASE_RELEASED"};
        }
    };
    const run = life.makeLifecycle({
        operation,prepare:{command:"PREPARE",budgetSeconds:3600,planSha256:pin,approvalSha256:pin},
        context,coordination,spawnParent:()=>child,attachTransport:()=>transport,makeSession:session.makeOperatorSession,
        async verifyAuthority(scope) {
            trace.authority.push(scope.action);
            return {...scope,authorized:true,expiresAtMs:Date.now()+10000};
        },
        async verifyConsole(_evidence,scope) {
            consoleScope=scope;
            verifyStarted();
            return verification;
        },
        async observeNormalClose(scope,assertAllowed) {
            assertAllowed();
            trace.closeActions++;
            return {...scope,normalCloseObserved:true,requiresOriginalNativeHandleExitCheck:true,closePacketSha256:pin};
        },
        async acquireEvidenceCustody(){
            trace.custodyCalls++;
            return {async close(){}};
        },
        record(){},
        authorityBytes:Buffer.alloc(0)
    });
    function tick() { return new Promise(resolve=>setImmediate(resolve)); }

    run.start();
    for(let i=0;i<80&&run.status().session?.console.phase!=="WAITING_OPERATOR";i++)await tick();
    assert.equal(run.status().session.console.phase,"WAITING_OPERATOR");
    const submit=run.submitConsole({fixture:true});
    await heard;
    if (scenario==="lateDelayedTimer"||scenario==="legacyLate"||scenario==="lateDeliveredTimer")
        clock.now=60_001_000_000n;
    if (scenario==="lateDeliveredTimer")
        for (const callback of [...storage.values()]) callback();
    if (scenario==="differentWindow")
        transport.last.status.supervisor.nativeIdentity.nativeProcessId="5321";
    provide({...consoleScope,consoleSha256:pin,accepted:scenario!=="negativeReview"});
    const outcomes=await Promise.allSettled([submit,run.wait()]);
    const timely=scenario==="timely"||scenario==="legacyLate";
    if(timely){
        assert.ok(outcomes.every(row=>row.status==="fulfilled"));
        assert.deepEqual(trace.driver,["STATUS","PREPARE","START","TICK","AUDIT_HISTORY","RETAIN",
                                     "CLOSE_NATURAL","RELEASE_FILES","EXIT"]);
        assert.deepEqual(trace.authority,["ACQUIRE","PREPARE","START","CLOSE_NATURAL","RELEASE"]);
        assert.equal(trace.closeActions,1);
        assert.equal(trace.releaseCalls,1);
        assert.equal(trace.custodyCalls,1);
    }else{
        assert.equal(outcomes[1].status,"rejected");
        assert.match(String(outcomes[1].reason),/CONSOLE_GATE_TIMEOUT|F06_CONSOLE_BINDING|CONSOLE_REVIEW_NOT_ACCEPTED/);
        assert.equal(run.status().phase,"STOPPED_NO_RETRY");
        assert.deepEqual(trace.driver,["STATUS","PREPARE","START","TICK","AUDIT_HISTORY","RETAIN"]);
        assert.deepEqual(trace.authority,["ACQUIRE","PREPARE","START"]);
        assert.equal(trace.closeActions,0);
        assert.equal(trace.releaseCalls,0);
        assert.equal(trace.custodyCalls,0);
        await assert.rejects(run.submitConsole({fixture:true}),/F06_CONSOLE_NOT_WAITING/);
    }
    assert.equal(storage.size,0);
    return {scenario,...trace,phase:run.status().phase};
}

async function main(){
    const cases=[];
    for(const mode of ["timely","lateDelayedTimer","lateDeliveredTimer","differentWindow","negativeReview"])
        cases.push(await scenario(newDir,mode));
    const legacy=await scenario(oldDir,"legacyLate");
    fs.writeFileSync(report,JSON.stringify({cases,legacy,canonicalAdmission:false,nativeExecutions:0,
        authorityAndR4AreFixtureDoubles:true},null,2)+"\n",{flag:"wx"});
    console.log(JSON.stringify({scenarios:cases.length,legacyCases:1}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});