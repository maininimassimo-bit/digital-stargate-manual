"use strict";

const fs = require("node:fs");
const path = require("node:path");
const input = require("node:readline");
const {createHash} = require("node:crypto");
const {spawn} = require("node:child_process");
const {bindPhotometryStampAuthority} = require("./custodia.js");
const measure = require("./fotometria.js");
const {verifyPhotometryReadback,publishReplicaReadback} = require("./rileggi.cjs");

const [attempt,outcome,geometry,_images,_headers,tableFile,reference,python,root] = process.argv.slice(2);
const read = file => JSON.parse(fs.readFileSync(file,"utf8"));
const readState = leaf => read(path.join(attempt,"state",leaf));
const hash = data => createHash("sha256").update(data).digest("hex");
const requireValue = (ok,code) => {if (!ok) throw Error(code);};

function channel(script,args) {
    const proc=spawn(python,["-I","-S","-B",path.join(__dirname,script),...args],
        {stdio:["pipe","pipe","pipe"],windowsHide:true});
    const lines=input.createInterface({input:proc.stdout,crlfDelay:Infinity});
    const replies=lines[Symbol.asyncIterator]();
    let stderr="", spawnError;
    proc.stderr.setEncoding("utf8").on("data",text=>{stderr=(stderr+text).slice(-4096);});
    proc.on("error",error=>{spawnError=error;});
    proc.stdin.on("error",error=>{spawnError=error;});
    const closed=new Promise(resolve=>proc.once("close",resolve));
    async function wait(promise,limit,code) {
        let timer;
        try {
            return await Promise.race([promise,new Promise((_,reject)=>{
                timer=setTimeout(()=>reject(Error(code)),limit);
            })]);
        } finally {
            clearTimeout(timer);
        }
    }
    return {
        async ask(value) {
            requireValue(!spawnError,"PIPE_START:"+String(spawnError));
            await new Promise((resolve,reject)=>proc.stdin.write(JSON.stringify(value)+"\n",
                error=>error ? reject(error) : resolve()));
            const reply=await wait(replies.next(),12000,"PIPE_REPLY_TIMEOUT");
            requireValue(!reply.done,"PIPE_EXIT:"+stderr);
            const body=JSON.parse(reply.value);
            requireValue(body.status!=="failed","PIPE_REFUSED:"+body.reason);
            return body;
        },
        async stop() {
            proc.stdin.end();
            let exit;
            try {
                exit=await wait(closed,12000,"PIPE_STOP_TIMEOUT");
            } catch (error) {
                proc.kill();
                await wait(closed,5000,"PIPE_KILL_TIMEOUT");
                throw error;
            } finally {
                lines.close();
            }
            requireValue(exit===0,"PIPE_STOP:"+stderr);
        }
    };
}

async function run({reservation,request,creationFiletime,session}) {
    const scope={operation:"BKL046_NATIVE_PHOTOMETRY_COMPARISON",reservation,request};
    const requestScope={reservation,request};
    function live(check) {
        const active=readState("active.json");
        const acquired=readState(reservation+"-acquired.json");
        const raw=fs.readFileSync(path.join(attempt,"state",reservation+"-original.json"),"utf8");
        const original=JSON.parse(raw);
        const creation=raw.match(/"creationFiletime"\s*:\s*(\d+)/);
        return Object.keys(scope).every(key=>check[key]===scope[key]) &&
            JSON.stringify(active)===JSON.stringify(acquired) &&
            active.reservation===reservation && active.operation===scope.operation &&
            active.milestone==="BKL-046" && original.pid===process.pid && creation &&
            creation[1]===creationFiletime;
    }
    requireValue(live(scope),"FITS_R4_SCOPE");
    const scratch=path.join(attempt,"custodia");
    fs.mkdirSync(scratch);
    const broker=channel("broker.py",[root,scratch,String(process.pid),creationFiletime,String(session)]);
    const sampler=channel("leggi-custoditi.py",[root,geometry]);
    const plans=read(geometry), tables=read(tableFile), outputs=[];
    try {
        requireValue((await broker.ask({command:"init",...requestScope})).status==="ready","BROKER_READY");
        for (const plan of plans) {
            requireValue(live(scope),"FITS_R4_CHANGED");
            const visit={field:plan.field,visit:plan.visit};
            const roles=["science","mask"];
            const pins=Object.fromEntries(roles.map(role=>[role,plan.images[role].sha256]));
            const held=await broker.ask({command:"hold",...visit,pins,...requestScope});
            requireValue(held.status==="held" && roles.every(role=>held.files[role].fitsSha256===pins[role]),
                "BROKER_FILE_SCOPE");
            const exchange={exchange:held.exchange,...requestScope};
            requireValue((await broker.ask({command:"validate",...exchange})).status==="valid","BROKER_VALIDITY");
            const readback=await sampler.ask({...visit,files:held.files});
            requireValue(readback.status==="sampled","FIT_SAMPLING");
            const pin=tables.find(row=>row.table.field===plan.field && row.table.visit===plan.visit);
            const authority=bindPhotometryStampAuthority(plan,pin.table,{...scope,tableSha256:pin.tableSha256},
                live,(_,role,item,spec)=>item===held.files[role] && item.fitsSha256===spec.sha256,hash);
            for (const role of roles) authority.checkInput(plan.field,plan.visit,role,held.files[role],plan.images[role]);
            const records=plan.stars.map(star=>{
                const {pixels,mask}=readback.samples[star.id];
                authority.checkStamp(plan.field,plan.visit,star.id,"science",pixels);
                authority.checkStamp(plan.field,plan.visit,star.id,"mask",mask);
                return {id:star.id,...measure(plan,{...star,pixels,mask})};
            });
            requireValue((await broker.ask({command:"validate",...exchange})).status==="valid","BROKER_REVALIDATION");
            const receipt=authority.finish(records);
            requireValue((await broker.ask({command:"release",...exchange})).status==="released" &&
                fs.readdirSync(scratch).length===0,"BROKER_RELEASE");
            outputs.push({records,receipt});
            if (outcome==="altered") {
                outputs[0].records[0].magnitudes.empirical+=1;
                // The altered first visit cannot enter the archive or proceed to the remaining visits.
                requireValue(hash(JSON.stringify(["BKL046_PHOTOMETRY_READBACK_V1",scope.operation,reservation,
                    request,plan.field,plan.visit,pin.tableSha256,records]))===receipt.resultSha256,"READBACK_DIGEST");
            }
        }
        requireValue((await broker.ask({command:"finish",...requestScope})).status==="finished","BROKER_FINISH");
        requireValue((await sampler.ask({command:"finish"})).status==="finished","SAMPLER_FINISH");
    } finally {
        const results=await Promise.allSettled([broker.stop(),sampler.stop()]);
        for (const result of results) if (result.status==="rejected") throw result.reason;
        requireValue(fs.readdirSync(scratch).length===0,"CUSTODY_RESIDUE");
    }
    const verified=verifyPhotometryReadback(plans,tables,read(reference),scope,outputs,live);
    const output=path.join(attempt,"output");
    fs.mkdirSync(output);
    const result=publishReplicaReadback(output,verified);
    requireValue(live(scope),"FITS_R4_SCOPE_LOST");
    process.stdout.write(JSON.stringify({...result,endpoints:verified.endpoints})+"\n");
}

const lines=input.createInterface({input:process.stdin,crlfDelay:Infinity});
lines.once("line",line=>{
    lines.close();
    run(JSON.parse(line)).catch(error=>{
        process.stderr.write(String(error)+"\n");
        process.exitCode=error.message==="READBACK_DIGEST" && outcome==="altered" ? 9 : 1;
    });
});
