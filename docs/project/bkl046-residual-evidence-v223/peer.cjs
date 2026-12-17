"use strict";
const {createObserver}=require("./bkl051-sky-observer.cjs");
const {makeStateReader}=require("./bkl051-sky-state-review.cjs");
const {createTerminalObserver}=require("./console.cjs");
const {serveReady}=require("./readiness_wire.cjs");
const {serve}=require("./console_wire.cjs");

async function serveInteractive({sky,enrollment,peerPrivate,inspectOriginal,reviewActualFrame,readReceipt}){
    const observer=createObserver({sky,inspectOriginal,readProbeState:makeStateReader(reviewActualFrame)});
    const readOriginal=createTerminalObserver({observe:observer.observe,inspectOriginal,readReceipt});
    await serveReady(enrollment,peerPrivate,async()=>Array.isArray(await sky.list_windows()),enrollment.expiresMs);
    await serve(enrollment,peerPrivate,readOriginal,enrollment.expiresMs);
}
module.exports={serveInteractive};
