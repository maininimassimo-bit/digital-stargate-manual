"use strict";
const {observeReadinessWitness}=require("./witness_ready.cjs");
const {withReadinessWitness}=require("./witness_process.cjs");
const {packageWitness}=require("./witness_package.cjs");
const {createObserver}=require("./bkl051-sky-observer.cjs");
const {makeStateReader}=require("./bkl051-sky-state-review.cjs");
const {createTerminalObserver}=require("./console.cjs");
const {serveReady}=require("./readiness_wire.cjs");
const {serve}=require("./console_wire.cjs");
const {terminalControlFor}=require("./provider_enrollment.cjs");
const {bindOriginalInspection}=require("./original_window.cjs");
const {makeRunObserver}=require("./run_observer.cjs");

async function serveInteractive({sky,enrollment,peerPrivate,inspectOriginal,reviewActualFrame,readReceipt}){
    const terminalControlLabel=terminalControlFor(enrollment);
    const witness=packageWitness(enrollment);
    const inspectBoundOriginal=bindOriginalInspection(inspectOriginal,enrollment.witnessSession);
    const observer=createObserver({sky,inspectOriginal:inspectBoundOriginal,
        readProbeState:makeStateReader(reviewActualFrame,{terminalControlLabel})});
    const readOriginal=createTerminalObserver({observe:observer.observe,inspectOriginal:inspectBoundOriginal,readReceipt});
    await serveReady(enrollment,peerPrivate,()=>withReadinessWitness(witness,inspect=>observeReadinessWitness(sky,inspect)),enrollment.expiresMs);
    await serve(enrollment,peerPrivate,readOriginal,enrollment.expiresMs);
}
async function serveProtectedInteractive({sky,enrollment,peerPrivate,reviewActualFrame}){
    const observed=makeRunObserver(enrollment);
    return serveInteractive({sky,enrollment,peerPrivate,reviewActualFrame,...observed});
}
module.exports={serveInteractive,serveProtectedInteractive};
