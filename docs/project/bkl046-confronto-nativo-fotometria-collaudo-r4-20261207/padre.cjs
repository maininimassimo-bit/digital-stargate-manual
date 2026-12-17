"use strict";
const fs = require("node:fs");
const path = require("node:path");
const input = require("node:readline");
const {spawnSync} = require("node:child_process");
const {verifyPhotometryReadback,publishReplicaReadback} = require("./rileggi.cjs");
const [attempt,outcome,geometry,images,headers,tableFile,reference] = process.argv.slice(2);
const read = file => JSON.parse(fs.readFileSync(file,"utf8"));
const readState = leaf => read(path.join(attempt,"state",leaf));
const lines = input.createInterface({input:process.stdin,crlfDelay:Infinity});
lines.once("line", line => {
    lines.close();
    try {
        const {reservation,request,creationFiletime} = JSON.parse(line);
        const scope = {operation:"BKL046_NATIVE_PHOTOMETRY_COMPARISON",reservation,request};
        function isLive(check) {
            const active = readState("active.json");
            const acquired = readState(reservation+"-acquired.json");
            const original = readState(reservation+"-original.json");
            // Parse the decimal FILETIME from disk without rounding it to a JS Number.
            const raw = fs.readFileSync(path.join(attempt,"state",reservation+"-original.json"),"utf8");
            const time = raw.match(/"creationFiletime"\s*:\s*(\d+)/);
            return Object.keys(scope).every(key => check[key] === scope[key]) &&
                JSON.stringify(active) === JSON.stringify(acquired) &&
                active.reservation === reservation && active.operation === scope.operation &&
                active.milestone === "BKL-046" && original.pid === process.pid &&
                time && time[1] === creationFiletime;
        }
        if (!isLive(scope)) throw Error("REPLICA_R4_BINDING");
        const fixture = spawnSync(process.execPath,[path.join(__dirname,"testimone.cjs"),geometry,images,headers,
            tableFile,reference,path.join(attempt,"fixture.json"),path.join(attempt,"visits.json")],{
            env:{...process.env,BKL_PHOTO_REPLICA_RESERVATION:reservation,BKL_PHOTO_REPLICA_REQUEST:request},
            encoding:"utf8",timeout:20000
        });
        if (fixture.status !== 0) throw Error("REPLICA_WITNESS:"+fixture.stderr);
        const visits = read(path.join(attempt,"visits.json"));
        if (outcome === "altered") visits[0].records[0].magnitudes.empirical += 1;
        const verified = verifyPhotometryReadback(read(geometry),read(tableFile),read(reference),scope,visits,isLive);
        const output = path.join(attempt,"output");
        fs.mkdirSync(output);
        const result = publishReplicaReadback(output,verified);
        if (!isLive(scope)) throw Error("REPLICA_R4_SCOPE_LOST");
        process.stdout.write(JSON.stringify({...result,endpoints:verified.endpoints})+"\n");
    } catch (error) {
        process.stderr.write(String(error)+"\n");
        process.exitCode = error.message === "READBACK_DIGEST" && outcome === "altered" ? 9 : 1;
    }
});
