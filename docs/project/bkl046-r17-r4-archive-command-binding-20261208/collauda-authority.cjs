'use strict';

const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const crypto=require('node:crypto');
const {createCoordinatorAuthority}=require('./candidato/coordinator_authority.cjs');

const common='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const divider='O:/dsg-shared-runtime-v3/fixture-archive-contract/';
const archive='O:/dsg-shared-r4-permanent-v3';
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const operation='a'.repeat(32);
const storage=divider+'storage.json';
const identity=['2927947086066889004','562949953800583','1795441506472771900'];
const stop=Error('FIXTURE_SPAWN_INTERCEPTED');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function fixture(mode) {
    const bins=new Map();
    const put=(name,data)=>bins.set(name,Buffer.isBuffer(data)?data:Buffer.from(JSON.stringify(data)));
    const pin=name=>({path:name,sha256:sha(bins.get(name)),byteLength:bins.get(name).length});
    for(const n of ['coordinator.py','original-parent-adapter.cjs']){
        put(common+n,fs.readFileSync(path.join(__dirname,'candidato',n)));
    }
    put(divider+'handoff.cjs',fs.readFileSync(path.join(__dirname,'candidato','handoff.cjs')));
    put(python,Buffer.from('fixture python pin'));
    for(const n of ['ARB-R4.md','RQ-R4.md'])put(common+n,Buffer.from('fictional review'));
    put(common+'MANIFEST-R4.json',['coordinator.py','original-parent-adapter.cjs'].map(n=>({
        Path:common+n,Hash:pin(common+n).sha256
    })));
    put(common+'CURRENT.json',{protocol:'DSG_PI_COMMON_COORDINATION_R4',identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',
        state:'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS',participants:['BKL-046','BKL-049','BKL-051'],
        root:common.slice(0,-1),sharedState:common+'state',manifest:common+'MANIFEST-R4.json',
        manifestSha256:pin(common+'MANIFEST-R4.json').sha256,reviewedGuardianSha256:pin(common+'coordinator.py').sha256,
        newScientificPlanBindingRequired:true,processAdoptionAllowed:false,recoveryOrAutomaticRetryProvided:false,
        reviews:Object.fromEntries(['ARB-R4.md','RQ-R4.md'].map(n=>[n,{...pin(common+n),result:'APPROVED'}]))});

    const ids=[...identity];
    if(mode==='overflow')ids[1]=(2n**128n).toString();
    put(storage,{protocol:'DSG_CAL_API_STORAGE_V1',status:mode==='not_qualified'?'UNQUALIFIED':'QUALIFIED',
        pins:{permanent:{path:mode==='foreign_path'?'O:/other':archive,device:ids[0],
                         ancestry:[['O:/',ids],[archive,ids]]}}});
    const rows=[...bins.keys()].map(pin);
    const contractPin=pin(storage);
    if(mode==='unlisted')rows.splice(rows.findIndex(row=>row.path===storage),1);
    if(mode==='bytes_changed')put(storage,{different:true});
    const policy={common:rows.filter(r=>r.path.startsWith(common)),handoff:pin(divider+'handoff.cjs'),
                  lock:['123','f'.repeat(32)],python:pin(python)};
    const events=[];
    const auth=createCoordinatorAuthority({
        fs:{readFileSync(file){assert(bins.has(file));return bins.get(file);}},crypto,
        cp:{spawn(executable,args,options){events.push({executable,args});throw stop;}}
    },policy);
    return {auth,descriptor:{scope:{operationRef:operation},rows,storageContract:contractPin},events};
}

async function main() {
    const cases={};
    const errors={unlisted:'ARCHIVE_STORAGE_DESCRIPTOR_DIVERGENCE',bytes_changed:'PIN_CHANGED',
                  overflow:'ARCHIVE_STORAGE_ID',foreign_path:'ARCHIVE_STORAGE_ID',not_qualified:'ARCHIVE_STORAGE_ID'};
    for(const mode of ['valid',...Object.keys(errors)]){
        const {auth,descriptor,events}=fixture(mode);
        const capture=()=>assert.fail('Firewalled fixture never creates a child');
        if(mode==='valid'){
            const start=auth.bind(descriptor,operation,capture);
            await assert.rejects(start({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',python,
                milestone:'BKL-051',operation,start:()=>assert.fail('No child allowed')}),error=>error===stop);
            assert.equal(events.length,1);
            assert.equal(events[0].executable,python);
            assert.deepEqual(events[0].args.slice(-3),
                ['--launch-custody-v1','--archive-root-id-v1',identity.slice(0,2).join(':')]);
        }else{
            assert.throws(()=>auth.bind(descriptor,operation,capture),
                          error=>error.message.includes(errors[mode]));
            assert.deepEqual(events,[]);
        }
        cases[mode]={checkedSpawnCalls:events.length,refusedBeforeSpawn:mode!=='valid'};
    }
    console.log(JSON.stringify({schema:'BKL046_R17_ARCHIVE_LAUNCHER_AUTHORITY_REPLICA',cases,
        actualSpawnAllowed:false}));
}

main().catch(error=>{console.error(error);process.exitCode=1;});
