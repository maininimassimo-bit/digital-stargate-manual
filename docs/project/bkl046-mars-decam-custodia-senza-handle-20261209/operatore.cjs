'use strict';
const {createHash}=require('node:crypto');
const {spawn}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const {compileFunction}=require('node:vm');

const ROOT='K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const PROTOCOL='BKL046_DECAM_ORION_R4_FD3_HANDOFF_V1';
const IDENTITY='DSG_PARENT_IDENTITY_FD3_V2';
const PIN=/^[0-9a-f]{64}$/;
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const MATERIAL={
    'CURRENT.json':'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
    'MANIFEST-R4.json':'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    'coordinator.py':'d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335',
    'original-parent-adapter.cjs':'2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2',
    'ARB-R4.md':'2b606209643ceba56301bdbab9b6c259108a4eaa7d746355b59a6e936a148917',
    'RQ-R4.md':'d22a9eae87e9ed19284b2dc867c5b5012b428f2457c71478c3c94da5ea818abb',
};

function need(value,code){if(!value)throw Error(code);}
function sha(raw){return createHash('sha256').update(raw).digest('hex');}
function canonical(value){
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}';
    return JSON.stringify(value);
}
function pinned(file,want){
    const raw=fs.readFileSync(file);
    need(sha(raw)===want,'DECAM_FD3_INSTALLED_PIN');
    return raw;
}

function inspectInstalled(python){
    need(path.isAbsolute(python),'DECAM_FD3_PYTHON_PATH');
    pinned(python,PYTHON_PIN);
    const files=Object.fromEntries(Object.entries(MATERIAL).map(([leaf,pin])=>[leaf,pinned(path.join(ROOT,leaf),pin)]));
    const current=JSON.parse(files['CURRENT.json']);
    const norm=value=>path.normalize(value).toLowerCase();
    need(current.identityProtocol===IDENTITY&&current.state==='COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS'&&
        current.manifestSha256===MATERIAL['MANIFEST-R4.json']&&norm(current.root)===norm(ROOT)&&
        norm(current.sharedState)===norm(path.join(ROOT,'state')),'DECAM_FD3_INSTALLED_CURRENT');
    return files['original-parent-adapter.cjs'];
}

function loadAdapter(raw,spawnGuardian){
    need(Buffer.isBuffer(raw)&&sha(raw)===MATERIAL['original-parent-adapter.cjs'],'DECAM_FD3_ADAPTER_PIN');
    const scoped={exports:{}};
    compileFunction(raw.toString('utf8'),['module','require'],{filename:path.join(ROOT,'original-parent-adapter.cjs')})(
        scoped,name=>{
            if(name==='node:child_process')return {spawn:spawnGuardian};
            if(name==='node:path')return path;
            throw Error('DECAM_FD3_ADAPTER_IMPORT');
        });
    return scoped.exports.startOriginal;
}

function whenClosed(child){
    return new Promise((resolve,reject)=>{
        child.once('error',reject);
        child.once('close',(code,signal)=>resolve({code,signal}));
    });
}

async function runBound({startOriginal,python,subjectSha256,authorizeAcquire,spawnParent,collectBound,attachBound}){
    need(PIN.test(subjectSha256)&&[startOriginal,authorizeAcquire,spawnParent,collectBound,attachBound]
        .every(value=>typeof value==='function'),'DECAM_FD3_OPERATOR_CONFIG');
    // This callback belongs to the reviewed authority and consumes the signed enrollment.
    const claim=await authorizeAcquire();
    need(claim?.action==='ACQUIRE'&&PIN.test(claim.claimSha256)&&/^[a-f0-9]{32}$/.test(claim.sessionNonce),
        'DECAM_FD3_ACQUIRE_AUTHORITY');
    let child,streams,done,handedOff=false;
    try {
        const lease=await startOriginal({
            identityProtocol:IDENTITY,python,milestone:'BKL-046',operation:OPERATION,
            start(){
                need(!child,'DECAM_FD3_OPERATOR_ALREADY_STARTED');
                child=spawnParent();
                streams=[child.stdin,child.stdout,child.stderr,child.stdio?.[3]];
                need(streams.every(Boolean)&&new Set(streams).size===4,'DECAM_FD3_ORIGINAL_STREAMS');
                done=whenClosed(child);
                done.catch(()=>{});
                return child;
            }
        });
        const identity=lease.identity;
        const intact=()=>child===lease.child&&child.stdin===streams[0]&&child.stdout===streams[1]&&
            child.stderr===streams[2]&&child.stdio[3]===streams[3]&&child.pid===identity.pid;
        need(intact()&&identity.status==='ORIGINAL_BOUND'&&identity.callerPid===process.pid&&
            /^[1-9][0-9]{0,19}$/.test(identity.creationFiletime),'DECAM_FD3_ORIGINAL_LEASE');
        const collected=await collectBound(identity);
        need(intact()&&collected.scope.operation===OPERATION&&collected.scope.originalParentPid===child.pid&&
             collected.scope.originalParentFiletime===identity.creationFiletime&&
             collected.grant.reservation===collected.scope.reservation&&
             collected.guardian_pid===collected.grant.guardianPid,'DECAM_FD3_COLLECTED_LEASE');
        const envelope={...collected,ack:identity,protocol:PROTOCOL,subjectSha256};
        const frame=canonical(envelope)+'\n';
        need(Buffer.byteLength(frame)<=4096&&!child.stdin.destroyed&&!child.stdin.writableEnded&&
             child.exitCode===null,'DECAM_FD3_CONTINUATION_FRAME');
        const award=attachBound(child,collected,claim);
        need(typeof award==='function','DECAM_FD3_RELEASE_EVIDENCE_EXPORT');
        await new Promise((resolve,reject)=>child.stdin.write(frame,error=>error?reject(error):resolve()));
        handedOff=true;
        const exit=await done;
        need(intact()&&exit.code===0&&exit.signal===null,'DECAM_FD3_PARENT_EXIT_RETAINED');
        const grant=await award();
        need(intact()&&grant?.action==='RELEASE'&&
             grant.reservation===collected.scope.reservation&&grant.claimSha256===claim.claimSha256,
             'DECAM_FD3_RELEASE_REFUSED');
        const released=await lease.release();
        need(released.status==='LEASE_RELEASED','DECAM_FD3_RELEASE_RECEIPT');
        return {released:true,parentExitCode:exit.code,reservation:grant.reservation};
    }catch(error){
        if(!handedOff&&child?.stdin&&!child.stdin.destroyed&&!child.stdin.writableEnded) child.stdin.end();
        // After handoff, leave the original child and reservation to the custody protocol.
        throw error;
    }
}

function runInstalled(options){
    const adapter=loadAdapter(inspectInstalled(options.python),spawn);
    return runBound({...options,startOriginal:adapter});
}

module.exports={MATERIAL,OPERATION,PROTOCOL,canonical,inspectInstalled,loadAdapter,runBound,runInstalled,sha};
