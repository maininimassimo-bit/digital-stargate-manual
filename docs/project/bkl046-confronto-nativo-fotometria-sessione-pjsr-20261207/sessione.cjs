"use strict";

const fs=require("node:fs"), vm=require("node:vm"), path=require("node:path"), assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const hash=text=>createHash("sha256").update(text).digest("hex");
const [geometry,timbri,headers,tables,reference]=process.argv.slice(2);
const read=file=>JSON.parse(fs.readFileSync(file,"utf8"));
const plans=read(geometry), header=read(headers).visits, expected=read(reference), pins=read(tables);
const raw=new Map(read(timbri).flatMap(v=>v.stars.map(s=>[[v.field,v.visit,s.id].join("/"),s])));
const modules=["fotometria.js","raster.js","codifica-fits.js","custodia.js","ingresso.js",
               "trasporto_scientifico.js","client.js","risultati.js"];
const pjsr=new vm.Script(modules.map(name=>fs.readFileSync(path.join(__dirname,name),"utf8")).join("\n"));
const chunk=Buffer.alloc(4096);
let unread="";
function reply(){
    while(!unread.includes("\n")){
        const size=fs.readSync(0,chunk,0,chunk.length,null);
        if(!size) throw Error("PROXY_EOF");
        unread+=chunk.subarray(0,size).toString("utf8");
    }
    const split=unread.indexOf("\n"), line=unread.slice(0,split);
    unread=unread.slice(split+1);
    return JSON.parse(line);
}
const send=record=>fs.writeSync(1,JSON.stringify(record)+"\n");
const init=reply(), {runScope,tokenSha256,nonce,stagingRoot,outcome}=init;
const endpoint="\\\\.\\pipe\\BKL046-MARS-PIPE-"+hash("BKL046-ZTF-PHOTOMETRY:Orion:"+nonce).slice(0,32);
let current=null,released=0,openedCount=0,maxDelta=0,numericEndpoints=0;
const windows=new Set(), fileCache=new Map();
const library={openLocalPipe(target){
    assert.equal(target,endpoint);
    return {
        send(line){send({action:"send",line});},
        receiveAcceptance(){send({action:"receive"});return reply().line;},
        close(){send({action:"close"});},
    };
}};
const Hash=class {hash(text){return {toHex:()=>hash(text)};}};
Hash.SHA256=1;
function openRaw(file){
    const plan=current.plan, scienceHash=plan.images.science.sha256, maskHash=plan.images.mask.sha256;
    const digest=hash(fs.readFileSync(file));
    const role=digest===scienceHash?"science":digest===maskHash?"mask":null;
    assert(role);
    const refs=new Map();
    for(const star of plan.stars){
        const [cx,cy]=star[role+"Center"];
        const observed=raw.get([plan.field,plan.visit,star.id].join("/"));
        const values=role==="science"?observed.pixels:observed.mask;
        for(let dy=-4;dy<=4;dy++) for(let dx=-4;dx<=4;dx++){
            const picked=values[(dy+4)*9+dx+4];
            refs.set((cx+dx)+"/"+(cy+dy),role==="mask"?(picked<<16)>>16:picked);
        }
    }
    fileCache.set(role,file);
    const view={mainView:{image:{...plan.images[role],numberOfChannels:1,
        sample(x,y,c){assert.equal(c,0); assert(windows.has(view)); return refs.get(x+"/"+y);}
    }},forceClose(){assert(windows.delete(view));}};
    windows.add(view); openedCount++;
    return [view];
}
const ctx=vm.createContext({runScope,nonce,stagingRoot,library,openRaw,
    checkLive:scope=>JSON.stringify(scope)===JSON.stringify(runScope),
    CryptographicHash:Hash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")},
    pin:{endpoint,tokenSha256}});
pjsr.runInContext(ctx);
vm.runInContext('const transport=bindScientificSupervisorTransport(pin,nonce,"Orion",library,checkLive,"PHOTOMETRY");',ctx);
try{
    for(const plan of plans){
        const key=plan.field+"/"+plan.visit;
        const table=pins.find(x=>x.table.field+"/"+x.table.visit===key);
        current={plan,evidence:{scope:{...runScope,tableSha256:table.tableSha256},table:table.table,
            encoding:header[key],orientation:{science:"direct",mask:"direct"}}};
        ctx.current=current;
        const result=vm.runInContext(
            '(function(){const {plan,evidence}=current; const broker=bindPhotometryPipeBroker(plan,evidence.scope,'+
            'runScope,transport,checkLive,openRaw,stagingRoot);'+
            'const out=runPhotometryVisit(plan,evidence,broker,photometryPjsrDependencies());'+
            'if(!broker.visitReleased()) throw Error("VISIT_RELEASE"); return out;})()',ctx);
        assert.equal(windows.size,0);
        for(const file of fileCache.values()) assert(!fs.existsSync(file));
        fileCache.clear();
        released++;
        for(const row of result.records) for(const mode of ["empirical","gaussian"]){
            const delta=Math.abs(row.magnitudes[mode]-expected[key+"/"+row.id][mode]);
            assert(delta<=1e-8);
            maxDelta=Math.max(maxDelta,delta);
            numericEndpoints++;
        }
        ctx.result=result;
        if(outcome==="altered"){
            // Keep the original receipt and alter the actual wire payload after hashing.
            send({action:"alterNextResultChunk"});
        }
        vm.runInContext("submitPhotometryReadback(transport,runScope,result,photometryPjsrDependencies().hashText)",ctx);
    }
    const finish=vm.runInContext('transport.request("finish",runScope,{})',ctx);
    assert.equal(finish.visits,14);
    send({action:"done",visits:released,numericEndpoints,maxDelta,openedCount});
}catch(error){
    send({action:"failed",reason:String(error.message||error)});
    process.exitCode=9;
}finally{
    vm.runInContext("transport.close()",ctx);
}
