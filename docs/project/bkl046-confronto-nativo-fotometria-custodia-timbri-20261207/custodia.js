"use strict";

function photometryStampPreimage(plan, id, role, values) {
    if (!["science","mask"].includes(role) || !Array.isArray(values) || values.length !== 81 ||
        values.some(v => !Number.isFinite(v) ||
                        (role === "mask" && (!Number.isInteger(v) || v < 0 || v > 65535)))) {
        throw Error("STAMP_VALUES");
    }
    const spec = plan.images[role];
    if (!spec || !/^[0-9a-f]{64}$/.test(spec.sha256)) throw Error("STAMP_SOURCE");
    return JSON.stringify(["BKL046_PHOTOMETRY_STAMP_V1",plan.field,plan.visit,id,role,spec.sha256,values]);
}

function bindPhotometryStampAuthority(plan, table, scope, live, inputCustody, hashText) {
    const need = (condition, code) => { if (!condition) throw Error(code); };
    const hex = /^[0-9a-f]{64}$/;
    const token = /^[0-9a-f]{32}$/;
    const uuid = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
    need(scope && scope.operation === "BKL046_NATIVE_PHOTOMETRY_COMPARISON" &&
         uuid.test(scope.reservation) && token.test(scope.request) && hex.test(scope.tableSha256) &&
         typeof live === "function" && typeof inputCustody === "function" &&
         typeof hashText === "function" && live(scope) === true, "STAMP_SCOPE");
    need(table && table.field === plan.field && table.visit === plan.visit &&
         table.schema === "BKL046_PHOTOMETRY_STAMP_PINS_V1" &&
         hashText(JSON.stringify(table)) === scope.tableSha256, "STAMP_TABLE_PIN");
    scope = Object.freeze({...scope});
    const roles = ["science", "mask"];
    const expected = plan.stars.flatMap(star => roles.map(role => [star.id,role]));
    need(Array.isArray(table.entries) && table.entries.length === expected.length &&
         expected.every(([id,role], i) => {
             const entry = table.entries[i];
             return Array.isArray(entry) && entry.length === 3 && entry[0] === id &&
                    entry[1] === role && hex.test(entry[2]);
         }), "STAMP_TABLE_ROSTER");
    const entries = table.entries.map(entry => Object.freeze(entry.slice()));
    const inputs = new Set();
    let cursor = 0, finished = false, faulted = false;
    function protect(operation) {
        try {
            need(!finished && !faulted && live(scope) === true, "STAMP_SCOPE_LOST");
            const result = operation();
            need(live(scope) === true, "STAMP_SCOPE_LOST");
            return result;
        } catch (error) {
            faulted = true;
            throw error;
        }
    }
    function checkVisit(field, visit) {
        need(field === plan.field && visit === plan.visit, "STAMP_VISIT");
    }
    return {
        checkInput(field, visit, role, window, spec) {
            return protect(() => {
                checkVisit(field, visit);
                need(roles.includes(role) && !inputs.has(role) && cursor === 0 &&
                     spec === plan.images[role] && inputCustody(scope, role, window, spec) === true,
                     "STAMP_INPUT_CUSTODY");
                inputs.add(role);
                return true;
            });
        },
        checkStamp(field, visit, id, role, values) {
            return protect(() => {
                checkVisit(field, visit);
                const entry = entries[cursor];
                need(inputs.size === roles.length && entry && entry[0] === id && entry[1] === role,
                     "STAMP_ORDER");
                need(hashText(photometryStampPreimage(plan,id,role,values)) === entry[2], "STAMP_DIGEST");
                cursor++;
                return true;
            });
        },
        finish(records) {
            return protect(() => {
                need(cursor === expected.length && Array.isArray(records) &&
                     records.length === plan.stars.length &&
                     records.every((row,i) => row.id === plan.stars[i].id && row.status === "ok" &&
                         row.fluxes && row.magnitudes &&
                         ["empirical","gaussian"].every(m => Number.isFinite(row.fluxes[m]) &&
                             row.fluxes[m] > 0 && Number.isFinite(row.magnitudes[m]))),
                     "STAMP_READBACK_INCOMPLETE");
                const resultSha256 = hashText(JSON.stringify(["BKL046_PHOTOMETRY_READBACK_V1",
                    scope.operation, scope.reservation, scope.request, plan.field, plan.visit,
                    scope.tableSha256, records]));
                need(hex.test(resultSha256), "STAMP_RECEIPT_HASH");
                finished = true;
                return {field:plan.field,visit:plan.visit,reservation:scope.reservation,request:scope.request,
                        tableSha256:scope.tableSha256,verifiedStamps:cursor,resultSha256};
            });
        }
    };
}

if (typeof module !== "undefined") module.exports = {photometryStampPreimage, bindPhotometryStampAuthority};
