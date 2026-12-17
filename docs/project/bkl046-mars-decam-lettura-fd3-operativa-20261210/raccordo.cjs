'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {spawnSync}=require('node:child_process');
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const SHA=/^[a-f0-9]{64}$/;
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(value,reason){if(!value)throw Error(reason);}
function canonical(value){
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function bindR4Reader({invoke,request,nonce,reviewedUi,invocations}){
    need(typeof invoke==='function'&&/^[A-Za-z0-9_-]{1,128}$/.test(request)&&/^[a-f0-9]{32}$/.test(nonce)&&
         reviewedUi?.slot===221&&Object.keys(invocations).sort().join(',')==='gradientAndSources,gradientOnly,original',
         'DECAM_FD3_READER_CONFIG');
    let used=false,binding=null,baseline=null;
    function sample(){
        need(binding,'DECAM_FD3_READER_UNBOUND');
        const row=invoke('sample',binding);
        const {scope,grant}=binding;
        const expected={operation:OPERATION,reservation:scope.reservation,session:scope.session,
            originalParentPid:scope.originalParentPid,originalParentFiletime:scope.originalParentFiletime,
            currentSha256:grant.currentSha256,r4ManifestSha256:grant.r4ManifestSha256,
            activeSha256:grant.activeSha256,originalSha256:grant.originalSha256};
        need(canonical(row)===canonical(expected),'DECAM_FD3_READER_SAMPLE');
        const exact=canonical(row);
        need(baseline===null||baseline===exact,'DECAM_FD3_READER_DRIFT');
        baseline=exact;
        return Object.freeze({...row});
    }
    return Object.freeze({
        bind(ack){
            need(!used&&ack?.status==='ORIGINAL_BOUND'&&ack.callerPid===process.pid,'DECAM_FD3_READER_ACK');
            used=true;
            const row=invoke('collect',{ack,request,nonce,reviewed_ui:reviewedUi,invocations});
            const {scope,grant,guardian_pid}=row;
            need(scope.operation===OPERATION&&scope.request===request&&scope.originalParentPid===ack.pid&&
                 scope.originalParentFiletime===ack.creationFiletime&&row.nonce===nonce&&
                 canonical(row.reviewed_ui)===canonical(reviewedUi)&&canonical(row.invocations)===canonical(invocations)&&
                 grant.reservation===scope.reservation&&grant.operation===OPERATION&&grant.guardianPid===guardian_pid&&
                 [grant.activeSha256,grant.originalSha256,grant.currentSha256,grant.r4ManifestSha256].every(pin=>SHA.test(pin)),
                 'DECAM_FD3_READER_BINDING');
            binding=Object.freeze({ack:Object.freeze({...ack}),scope:Object.freeze({...scope}),
                grant:Object.freeze({...grant}),guardian_pid});
            sample();
            return JSON.parse(canonical(row));
        },
        sample
    });
}

function installedReader({python,expectedFiles,...configuration}){
    const root=__dirname;
    const files=['rileggi.py','colleziona.py','barriera.py','osserva.py'];
    function check(pathname,pin){
        need(SHA.test(pin)&&fs.realpathSync.native(pathname).toLowerCase()===pathname.toLowerCase()&&
             hash(fs.readFileSync(pathname))===pin,'DECAM_FD3_READER_PIN');
    }
    check(python,PYTHON_PIN);
    need(Object.keys(expectedFiles).sort().join(',')===files.slice().sort().join(','),'DECAM_FD3_READER_FILES');
    return bindR4Reader({...configuration,invoke(mode,row){
        for(const leaf of files)check(path.join(root,leaf),expectedFiles[leaf]);
        const input=canonical(row);
        need(Buffer.byteLength(input)<=4096,'DECAM_FD3_READER_INPUT');
        const response=spawnSync(python,['-I','-S','-B',path.join(root,'rileggi.py'),mode],
            {input,timeout:5000,maxBuffer:16384,windowsHide:true});
        need(response.status===0&&response.signal===null,'DECAM_FD3_READER_FAILED');
        return JSON.parse(response.stdout);
    }});
}

module.exports={bindR4Reader,installedReader};
