"use strict";
const fs = require("node:fs");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const {createHash} = require("node:crypto");
const path = require("node:path");
const [geometry, stamps, header, pins, expected, output] = process.argv.slice(2);
const read = file => JSON.parse(fs.readFileSync(file,"utf8"));
const plans = read(geometry), headerByVisit = read(header).visits, ref = read(expected), tables = read(pins);
const samples = new Map(read(stamps).flatMap(v => v.stars.map(s => [[v.field,v.visit,s.id].join("/"),s])));
const hash = data => createHash("sha256").update(data).digest("hex");
const modules = ["fotometria.js","raster.js","codifica-fits.js","custodia.js","ingresso.js"];
const script = new vm.Script(modules.map(file => fs.readFileSync(path.join(__dirname,file),"utf8")).join("\n"));
const statuses = [];
const roles = ["science","mask"];
function run(plan, table, fault) {
    const opened = new Set(), held = new Set();
    let closed = 0, released = 0, live = true;
    const visitKey = plan.field+"/"+plan.visit, orientation = {science:"flipY",mask:"direct"};
    const scope = {operation:"BKL046_NATIVE_PHOTOMETRY_COMPARISON",
                   reservation:process.env.BKL_PHOTO_REPLICA_RESERVATION,
                   request:process.env.BKL_PHOTO_REPLICA_REQUEST,tableSha256:table.tableSha256};
    const token = (role, extra) => plan.visit + "/" + role + (extra ? "/extra" : "");
    const broker = {
        isLive(value) {
            return live && Object.keys(scope).every(key => scope[key] === value[key]);
        },
        holdFits(current,field,visit,role,pin) {
            assert(broker.isLive(current));
            assert.equal(visitKey,field+"/"+visit);
            assert.equal(pin,plan.images[role].sha256);
            held.add(role);
            return {
                path:token(role),sha256:pin,
                valid(value,window) {
                    return broker.isLive(value) && held.has(role) &&
                        (window === null || opened.has(window) && window.role === role)
                        && !(fault === "identity" && role === "mask" && window);
                },
                close() { held.delete(role); released++; },
            };
        },
    };
    function createWindow(role, extra=false) {
        const raster = new Map(), spec = plan.images[role];
        for (const star of plan.stars) {
            const values = samples.get(visitKey+"/"+star.id);
            const [cx,cy] = star[role+"Center"];
            const pixels = role === "science" ? values.pixels : values.mask;
            for (let dy=-4;dy<=4;dy++) for(let dx=-4;dx<=4;dx++) {
                const addr = [cx+dx,role==="science" ? spec.height-1-cy-dy : cy+dy].join("/");
                const value = pixels[(dy+4)*9+dx+4];
                raster.set(addr,role==="mask" ? (value<<16)>>16 : value);
            }
        }
        const window = {role,token:token(role,extra),mainView:{image:{
            width:spec.width,height:spec.height,numberOfChannels:1,
            sample(x,y,c) {
                assert.equal(c,0);
                assert(opened.has(window));
                const value = raster.get(x+"/"+y);
                if (fault === "stale") live = false;
                return fault === "normalized" && role === "science" ? Math.fround(value/65535) : value;
            }
        }},forceClose() {
            assert(opened.delete(window)); closed++;
            return !(fault === "close" && role === "mask");
        }};
        opened.add(window);
        return window;
    }
    const hashAlgorithm = class {
        hash(data) { return {toHex:() => hash(data)}; }
    };
    hashAlgorithm.SHA256 = 256;
    const ctx = vm.createContext({broker,plan,evidence:{scope,orientation,table:table.table,encoding:headerByVisit[visitKey]},
        CryptographicHash:hashAlgorithm,ByteArray:{stringToUTF8:text=>Buffer.from(text,"utf8")},
        ImageWindow:{open(file,id,hints,allowMessages) {
            assert.equal(id,"");
            assert.equal(hints,"no-normalize non-interactive verbosity 0");
            assert.equal(allowMessages,true);
            const role = roles.find(role=>token(role)===file);
            assert(role && held.has(role));
            if (role === "mask" && fault === "open") throw Error("TEST_OPEN");
            return fault === "multiple" && role === "mask" ? [createWindow(role),createWindow(role,true)] :
                   [createWindow(role)];
        }}});
    script.runInContext(ctx);
    try {
        const result = vm.runInContext(
            "runPhotometryVisit(plan,evidence,photometryPjsrRuntime(broker),photometryPjsrDependencies())",ctx);
        return JSON.parse(JSON.stringify(result));
    } finally {
        assert.equal(opened.size,0);
        assert.equal(held.size,0);
        assert.equal(released,2);
        assert.equal(closed,fault === "multiple" ? 3 : fault === "open" ? 1 : 2);
    }
}
const packets=[];
let stars=0,endpoints=0,worst=0;
for (const plan of plans) {
    const table = tables.find(t => t.table.field===plan.field && t.table.visit===plan.visit);
    const result = run(plan,table);
    packets.push(result);
    assert.equal(result.receipt.verifiedStamps,2*plan.stars.length);
    for (const row of result.records) {
        assert.equal(row.status,"ok");
        for (const model of ["empirical","gaussian"]) {
            const error=Math.abs(row.magnitudes[model]-ref[[plan.field,plan.visit,row.id].join("/")][model]);
            assert(error <= 1e-8);
            worst=Math.max(worst,error);
            endpoints++;
        }
        stars++;
    }
}
for (const [fault,reason] of [["open",/TEST_OPEN/],["multiple",/PHOTOMETRY_WINDOW_COUNT/],
    ["identity",/PHOTOMETRY_WINDOW_NOT_BOUND/],["normalized",/STAMP_DIGEST/],["stale",/STAMP_SCOPE_LOST/],
    ["close",/PHOTOMETRY_CLEANUP/]]) {
    assert.throws(() => run(plans[0],tables[0],fault),reason);
    statuses.push(fault);
}
assert.equal(stars,616);
const report={visits:plans.length,stars,endpoints,worst,rejected:statuses,pjsrRuntimeExecuted:false};
fs.writeFileSync(output,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
fs.writeFileSync(process.argv[8],JSON.stringify(packets,null,2)+"\n",{flag:"wx"});
process.stdout.write(JSON.stringify(report)+"\n");
