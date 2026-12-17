'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const vm=require('node:vm');

const source=fs.readFileSync(0,'utf8');
const root=process.argv[2];
const epoch=1796718600000;
const token=Buffer.from(Array.from({length:32},(_,i)=>i));
const permit='native-effects-permit.bin';
const receipt='probe-receipt.json';
const cancel='cancel.json';
const ALLOWED=new Set([permit,receipt,cancel]);

function trial(mode) {
    const tape=[];
    const disk=new Map();
    if(mode!=='missing-permit') disk.set(permit,mode==='altered-permit'?Buffer.alloc(32,99):token);
    let elapsed=0, cancelled=mode==='cancelled-before-permit';
    function leaf(spelling) {
        assert.equal(typeof spelling,'string');
        const name=spelling.slice(root.length+1);
        assert.equal(spelling,root+'/'+name);
        assert(ALLOWED.has(name),'unexpected explicit IO target '+name);
        return name;
    }
    class ModelFile {
        static exists(spelling) {
            const name=leaf(spelling);
            tape.push(['exists',name]);
            return name===cancel?cancelled:disk.has(name);
        }
        static writeTextFile(spelling,value) {
            const name=leaf(spelling);
            assert.equal(name,receipt);
            assert(!disk.has(name));
            disk.set(name,Buffer.from(value,'utf8'));
            tape.push(['write',name]);
            if(mode==='cancelled-after-write') cancelled=true;
        }
        openForReading(spelling) {
            const name=leaf(spelling);
            assert(name===permit||name===receipt);
            assert(disk.has(name));
            this.name=name;
            tape.push(['open',name]);
        }
        get size() {return disk.get(this.name).length;}
        read(type,count) {
            assert.equal(type,15);
            tape.push(['read',this.name]);
            return disk.get(this.name).subarray(0,count);
        }
        close(){
            tape.push(['close',this.name]);
            if(this.name===receipt && mode==='cancelled-after-close') cancelled=true;
        }
    }
    class ByteArray {
        constructor(raw) { return Buffer.from(raw); }
        static stringToUTF8(text){return Buffer.from(text,'utf8');}
    }
    const logs=[];
    let error=null;
    try {
        vm.runInNewContext(source,{
            Date:class extends Date {static now(){return epoch+elapsed;}},
            ElapsedTime:class {constructor(){this.start=elapsed;} get value(){return (elapsed-this.start)/1000;}},
            System:{msleep:n=>{elapsed+=n;}},
            File:ModelFile,ByteArray,
            CryptographicHash:class {
                constructor(bits){assert.equal(bits,256);}
                hash(data){return {toHex:()=>crypto.createHash('sha256').update(data).digest('hex')};}
            },
            CoreApplication:{versionMajor:1,versionMinor:9,versionRelease:6,versionBuild:1719},
            console:{writeln:text=>logs.push(text)}
        },{timeout:3000});
    } catch (failure) {error=failure.message;}
    const material=disk.has(receipt)?JSON.parse(disk.get(receipt)):null;
    const diagnosticLog=logs.find(row=>row.startsWith('DSG_CAL_API_PROBE_DIAGNOSTIC_ABORT '));
    const diagnostic=diagnosticLog?JSON.parse(diagnosticLog.slice('DSG_CAL_API_PROBE_DIAGNOSTIC_ABORT '.length)):null;
    const terminals=logs.filter(row=>row.startsWith('DSG_CAL_API_PROBE_TERMINAL '));
    const writes=tape.filter(row=>row[0]==='write');
    const readback=tape.filter(row=>row[0]==='read'&&row[1]===receipt).length;
    assert.equal(writes.length,material?1:0);
    if(material){
        assert.equal(material.state,'PROBE_PASSED');
        assert.equal(material.scientificValidation,'NOT_VALIDATED');
        assert.equal(material.nativeAdmissionGranted,false);
        assert.equal(material.realAstronomicalPixelsRead,false);
        assert.equal(material.hashCallbacks,5);
    }
    if(mode==='normal'){
        assert.equal(error,null);
        assert.deepEqual(terminals,['DSG_CAL_API_PROBE_TERMINAL PROBE_PASSED']);
        assert.equal(readback,1);
        assert.equal(diagnostic,null);
    }else{
        assert(error);
        assert.equal(terminals.length,0);
        const expected={'cancelled-after-write':'UNCERTAIN','cancelled-after-close':'COMPLETED'}[mode]||'NOT_STARTED';
        assert.equal(diagnostic.ownedIO.state,expected);
        assert.equal(readback,mode==='cancelled-after-close'?1:0);
    }
    const actions={};
    for (const [action,name] of tape) {
        actions[name]??={};
        actions[name][action]=(actions[name][action]||0)+1;
    }
    return {receiptState:material?.state||null,diagnosticIO:diagnostic?.ownedIO.state||null,
        diagnosticRaw:diagnosticLog?.slice('DSG_CAL_API_PROBE_DIAGNOSTIC_ABORT '.length)||null,
        ordinaryTerminalObserved:terminals.length===1,writeAttempts:writes.length,explicitFileActions:actions,
        error};
}

const cases={};
for(const name of ['normal','missing-permit','altered-permit','cancelled-before-permit',
                   'cancelled-after-write','cancelled-after-close']) cases[name]=trial(name);
console.log(JSON.stringify({schema:'BKL046_R17_EXACT_PROBE_IO_MODEL_V1',cases,filesystemModel:true}));
