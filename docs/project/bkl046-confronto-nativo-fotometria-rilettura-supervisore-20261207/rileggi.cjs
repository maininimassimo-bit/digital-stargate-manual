"use strict";

const {createHash,randomUUID} = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const hash = text => createHash("sha256").update(text,"utf8").digest("hex");
function requireValue(ok, reason) { if (!ok) throw Error(reason); }
const hex = /^[0-9a-f]{64}$/;
const modes = ["empirical","gaussian"];

function verifyPhotometryReadback(plans, tables, reference, runScope, outputs, live) {
    requireValue(runScope.operation === "BKL046_NATIVE_PHOTOMETRY_COMPARISON" &&
        /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(runScope.reservation) &&
        /^[0-9a-f]{32}$/.test(runScope.request) && typeof live === "function" &&
        live(runScope) === true, "READBACK_SCOPE");
    requireValue(Array.isArray(outputs) && plans.length === 14 && tables.length === plans.length &&
        outputs.length === plans.length, "READBACK_VISIT_ROSTER");
    const tableByKey = new Map(tables.map(t => [t.table.field+"/"+t.table.visit,t]));
    const seen = new Set(), accepted = [];
    let endpoints = 0, worstMagnitudeDelta = 0;
    for (const [index,plan] of plans.entries()) {
        const {records,receipt} = outputs[index];
        const visitKey = plan.field+"/"+plan.visit;
        const table = tableByKey.get(visitKey);
        requireValue(table && !seen.has(visitKey) && hex.test(table.tableSha256) &&
            hash(JSON.stringify(table.table)) === table.tableSha256, "READBACK_TABLE");
        seen.add(visitKey);
        requireValue(receipt && receipt.field === plan.field && receipt.visit === plan.visit &&
            receipt.reservation === runScope.reservation && receipt.request === runScope.request &&
            receipt.tableSha256 === table.tableSha256 && receipt.verifiedStamps === plan.stars.length*2 &&
            Array.isArray(records) && records.length === plan.stars.length, "READBACK_BINDING");
        const bound = ["BKL046_PHOTOMETRY_READBACK_V1",runScope.operation,runScope.reservation,
                       runScope.request,plan.field,plan.visit,table.tableSha256,records];
        requireValue(hex.test(receipt.resultSha256) &&
            receipt.resultSha256 === hash(JSON.stringify(bound)), "READBACK_DIGEST");
        for (const [rowIndex,row] of records.entries()) {
            requireValue(row.id === plan.stars[rowIndex].id && row.status === "ok", "READBACK_STAR_ROSTER");
            const previous = reference[visitKey+"/"+row.id];
            requireValue(previous,"READBACK_REFERENCE");
            for (const mode of modes) {
                const flux = row.fluxes[mode], magnitude = row.magnitudes[mode];
                requireValue(Number.isFinite(flux) && flux > 0 && Number.isFinite(magnitude) &&
                    Math.abs(plan.zeroPoint - 2.5*Math.log10(flux) - magnitude) <= 1e-10,
                    "READBACK_FLUX_RELATION");
                const delta = Math.abs(magnitude-previous[mode]);
                requireValue(Number.isFinite(delta) && delta <= 1e-8, "READBACK_NUMERIC_REPLAY");
                worstMagnitudeDelta = Math.max(worstMagnitudeDelta,delta);
                endpoints++;
            }
        }
        accepted.push({field:plan.field,visit:plan.visit,receipt,records});
        requireValue(live(runScope) === true,"READBACK_SCOPE_LOST");
    }
    requireValue(endpoints === 1232 && Object.keys(reference).length === 616, "READBACK_COVERAGE");
    return {schema:"BKL046_PHOTOMETRY_PARITY_REPLICA_V1",runScope,endpoints,worstMagnitudeDelta,
            nativeExecutionVerified:false,accepted};
}

function publishReplicaReadback(directory, result) {
    requireValue(result.schema === "BKL046_PHOTOMETRY_PARITY_REPLICA_V1" &&
        result.nativeExecutionVerified === false,"REPLICA_SCOPE");
    const final = path.join(directory, "readback.json");
    const temporary = path.join(directory, ".readback-"+randomUUID()+".pending");
    const raw = Buffer.from(JSON.stringify(result,null,2)+"\n","utf8");
    const fd = fs.openSync(temporary,"wx");
    try {
        try {
            fs.writeFileSync(fd,raw);
            fs.fsyncSync(fd);
        } finally {
            fs.closeSync(fd);
        }
        fs.linkSync(temporary,final);
        const first = fs.statSync(final,{bigint:true});
        const held = fs.statSync(temporary,{bigint:true});
        requireValue(first.dev === held.dev && first.ino === held.ino &&
            fs.readFileSync(final).equals(raw), "REPLICA_READBACK");
        return {name:"readback.json",sha256:hash(raw.toString("utf8")),bytes:raw.length};
    } finally {
        fs.unlinkSync(temporary);
    }
}

module.exports = {verifyPhotometryReadback,publishReplicaReadback};
