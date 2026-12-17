"use strict";
const fs=require("node:fs"), vm=require("node:vm"), path=require("node:path"), assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const hash=text=>createHash("sha256").update(text).digest("hex");
const [geometry,timbri,headers,tables,reference,result]=process.argv.slice(2);
const read=file=>JSON.parse(fs.readFileSync(file,"utf8"));
const plans=read(geometry), header=read(headers).visits, expected=read(reference), pins=read(tables);
const raw=new Map(read(timbri).flatMap(v=>v.stars.map(s=>[[v.field,v.visit,s.id].join("/"),s])));
const modules=["fotometria.js","raster.js","codifica-fits.js","custodia.js","ingresso.js",
               "trasporto_scientifico.js","client.js"];
const pjsr=new vm.Script(modules.map(name=>fs.readFileSync(path.join(__dirname,name),"utf8")).join("\n"));
const execute=new vm.Script(
    'const channel=bindScientificSupervisorTransport(pin,nonce,transportField,library,checkLive,"PHOTOMETRY");'+
    'try {'+
    ' const broker=bindPhotometryPipeBroker(plan,evidence.scope,runScope,channel,checkLive,openRaw,stagingRoot);'+
    ' const output=runPhotometryVisit(plan,evidence,broker,photometryPjsrDependencies());'+
    ' if(!broker.visitReleased()) throw Error("TEST_RELEASE"); output;'+
    '} finally { channel.close(); }');
const stagingRoot="O:\\lab";
const prototype={operation:"BKL046_NATIVE_PHOTOMETRY_COMPARISON",
    reservation:"00000000-0000-4000-8000-000000000001",
    request:"0123456789abcdef0123456789abcdef"};
const roles=["science","mask"], token="a".repeat(64), nonce="1".repeat(32), exchange="e".repeat(32);
const file=role=>stagingRoot+"\\held-"+(role==="science"?"1":"2").repeat(32)+".fits";
const Hash=class {hash(text){return {toHex:()=>hash(text)};}};
Hash.SHA256=1;
function run(plan, fault) {
    const key=plan.field+"/"+plan.visit;
    const p=pins.find(x=>x.table.field+"/"+x.table.visit===key);
    const runScope={...prototype};
    const evidence={scope:{...runScope,tableSha256:p.tableSha256},table:p.table,
        encoding:header[key],orientation:{science:"direct",mask:"direct"}};
    const transportField=plan.field==="orion"?"Orion":"M20";
    const endpoint="\\\\.\\pipe\\BKL046-MARS-PIPE-"+hash("BKL046-ZTF-PHOTOMETRY:"+transportField+":"+nonce).slice(0,32);
    let prefix=null, payload="", seq=0, held=false, released=false, live=true, closed=false;
    const windows=new Set(), actions=[];
    const expectedFiles=Object.fromEntries(roles.map(role=>[role,{path:file(role),fitsSha256:plan.images[role].sha256}]));
    const library={openLocalPipe(got){
        assert.equal(got,endpoint);
        return {
            send(line){ if(prefix===null) prefix=JSON.parse(line); else payload+=line; },
            receiveAcceptance(){
                assert.equal(prefix.schema,"BKL046_ZTF_PHOTOMETRY_REQUEST_V1");
                assert.equal(prefix.seq,++seq);
                assert.equal(prefix.byteLength,payload.length);
                assert.equal(prefix.sha256,hash(payload));
                const {action,scope,detail}=JSON.parse(payload);
                assert.deepEqual(scope,runScope);
                actions.push(action);
                let body;
                if(action==="hold"){
                    assert(!held);
                    assert.deepEqual(detail,{field:plan.field,visit:plan.visit,
                        pins:Object.fromEntries(roles.map(r=>[r,plan.images[r].sha256]))});
                    held=true;
                    const files=structuredClone(expectedFiles);
                    if(fault==="path") files.mask.path="O:\\outside\\held-"+"3".repeat(32)+".fits";
                    body={status:"held",exchange,files};
                }else{
                    assert(held);
                    assert.deepEqual(detail,{field:plan.field,visit:plan.visit,exchange});
                    if(action==="release"){
                        assert.equal(windows.size,0);
                        held=false;
                        released=true;
                    }
                    body={status:action==="validate"?"valid":"released",exchange};
                    if(fault==="exchange" && action==="validate") body.exchange="0".repeat(32);
                }
                const reply=JSON.stringify({schema:"BKL046_ZTF_PHOTOMETRY_REPLY_V1",seq,
                    token:fault==="token"?"f".repeat(64):token,requestSha256:prefix.sha256,result:body});
                prefix=null;
                payload="";
                return reply;
            },
            close(){held=false;closed=true;},
        };
    }};
    function openRaw(fileName){
        assert(held);
        const role=roles.find(role=>file(role)===fileName);
        assert(role);
        if(fault==="open" && role==="mask") throw Error("TEST_OPEN");
        const values=new Map();
        for(const star of plan.stars){
            const [x,y]=star[role+"Center"];
            const source=raw.get(key+"/"+star.id);
            const pixels=role==="science"?source.pixels:source.mask;
            for(let dy=-4;dy<=4;dy++) for(let dx=-4;dx<=4;dx++){
                const v=pixels[(dy+4)*9+dx+4];
                values.set((x+dx)+"/"+(y+dy),role==="mask"?(v<<16)>>16:v);
            }
        }
        const view={mainView:{image:{...plan.images[role],numberOfChannels:1,sample(x,y,c){
            assert.equal(c,0);
            assert(held && windows.has(view));
            const value=values.get(x+"/"+y);
            if(fault==="stale") live=false;
            return fault==="normalize" && role==="science"? Math.fround(value/65535):value;
        }}},forceClose(){assert(windows.delete(view));}};
        windows.add(view);
        return [view];
    }
    const ctx=vm.createContext({plan,evidence,runScope,library,transportField,nonce,stagingRoot,openRaw,
        pin:{endpoint,tokenSha256:hash(token)},checkLive:()=>live,
        CryptographicHash:Hash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
    pjsr.runInContext(ctx);
    try {
        const response=execute.runInContext(ctx);
        assert(released);
        assert.deepEqual(actions,["hold","validate","validate","release"]);
        return response;
    }finally{
        assert(closed && !held);
        assert.equal(windows.size,0);
    }
}
let count=0,maxDelta=0;
for(const plan of plans){
    const out=run(plan);
    for(const row of out.records) for(const mode of ["empirical","gaussian"]){
        const delta=Math.abs(row.magnitudes[mode]-expected[[plan.field,plan.visit,row.id].join("/")][mode]);
        assert(delta<=1e-8);
        maxDelta=Math.max(maxDelta,delta);
        count++;
    }
}
for(const [fault,error] of [["path",/PHOTO_HOLD_PATH/],["token",/ZTF_PHOTOMETRY_TRANSPORT_REPLY/],
    ["exchange",/PHOTO_BROKER_REPLY/],["open",/TEST_OPEN/],["normalize",/STAMP_DIGEST/],["stale",/PHOTOMETRY_CLEANUP/]]){
    assert.throws(()=>run(plans[0],fault),error);
}
assert.equal(count,1232);
const report={visits:plans.length,numericEndpoints:count,maxDelta,rejected:6,nativeRuntimeUsed:false};
fs.writeFileSync(result,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
process.stdout.write(JSON.stringify(report)+"\n");
