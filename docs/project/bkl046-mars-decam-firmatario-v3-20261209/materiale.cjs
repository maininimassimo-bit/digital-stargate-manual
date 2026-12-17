'use strict';
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const PI='C:\\Program Files\\PixInsight\\bin\\PixInsight.exe';
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(value,code){if(!value)throw Error(code);}
function canonical(value){
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}
function pin(row){return [row.dev,row.ino,row.birthtimeNs,row.size,row.mtimeNs].map(String).join(':');}
function samePath(a,b){return path.normalize(a).toLowerCase()===path.normalize(b).toLowerCase();}

function observePreparedStart({root,scope,program,leaseLive}){
    need(/^O:[\\/]/i.test(root)&&/^[0-9a-f]{8}-[0-9a-f]{4}-4[a-f0-9]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(scope.reservation)
         &&scope.operation===OPERATION&&leaseLive()===true,'DECAM_PREPARED_SCOPE');
    const directory=path.join(root,scope.reservation);
    const files={
        manifest:'launch-binding.json',entry:'decam-orion-startup.js',fragment:'decam-fragment.xspd'
    };
    function directoryPin(){
        const info=fs.lstatSync(directory,{bigint:true});
        need(info.isDirectory()&&!info.isSymbolicLink()&&samePath(fs.realpathSync.native(directory),directory),
             'DECAM_PREPARED_DIRECTORY');
        return pin(info);
    }
    const baseline=directoryPin();
    function read(leaf,limit){
        const file=path.join(directory,leaf);
        const before=fs.lstatSync(file,{bigint:true});
        need(before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&0n<before.size&&before.size<=BigInt(limit),
             'DECAM_PREPARED_FILE');
        const fd=fs.openSync(file,'r');
        try {
            const raw=fs.readFileSync(fd);
            need(pin(fs.fstatSync(fd,{bigint:true}))===pin(before)&&
                 pin(fs.lstatSync(file,{bigint:true}))===pin(before)&&BigInt(raw.length)===before.size,
                 'DECAM_PREPARED_DRIFT');
            return raw;
        }finally{fs.closeSync(fd);}
    }
    const manifestRaw=read(files.manifest,65536),entry=read(files.entry,1024*1024),fragment=read(files.fragment,1024*1024);
    const manifest=JSON.parse(manifestRaw);
    need(manifestRaw.equals(Buffer.from(canonical(manifest)))&&samePath(manifest.cwd,directory)&&
         canonical(manifest.argv)===canonical([PI,'--new=221','--automation-mode','--no-startup-check-updates',
             '--startup-script='+path.join(directory,files.entry)])&&
         manifest.librarySha256===program.librarySha256&&manifest.planSha256===program.descriptorSha256&&
         manifest.reviewSha256===program.evidenceSha256&&manifest.installedRuntimeSha256===program.pixInsightSha256&&
         manifest.profileContractSha256===program.profileContractSha256&&manifest.timeBudgetSha256===program.timeBudgetSha256,
         'DECAM_PREPARED_MANIFEST');
    const expectedScratch=path.join('\\\\172.30.246.1\\DSG-K-Work$\\BKL046-archivi-scientifici\\decam-scratch',scope.reservation);
    need(canonical(manifest.tempEnvironment)===canonical({TEMP:expectedScratch,TMP:expectedScratch})&&
         manifest.profileFragment.sha256===program.profileFragmentSha256&&manifest.profileFragment.byteLength===fragment.length&&
         sha(fragment)===program.profileFragmentSha256&&samePath(manifest.profileFragment.path,path.join(directory,files.fragment)),
         'DECAM_PREPARED_FRAGMENT');
    const prefix=Buffer.from('#engine v8\n');
    const call=Buffer.from('\nrunDecamDifferentialEntry(');
    const tail=Buffer.from(');\n');
    const entryPoint=entry.lastIndexOf(call);
    need(entry.subarray(0,prefix.length).equals(prefix)&&entryPoint>prefix.length&&
         entry.subarray(-tail.length).equals(tail)&&sha(entry.subarray(prefix.length,entryPoint))===program.librarySha256,
         'DECAM_PREPARED_LIBRARY');
    const frozen=JSON.parse(entry.subarray(entryPoint+call.length,-tail.length));
    const core={operation:OPERATION,request:scope.request,reservation:scope.reservation,session:scope.session};
    need(frozen.plan.descriptorSha256===program.descriptorSha256&&frozen.plan.nonce===scope.nonce&&
         canonical(frozen.plan.scope)===canonical(core)&&canonical(frozen.authority)===canonical(manifest.authority)&&
         manifest.authority.parentPid===scope.originalParentPid&&manifest.authority.currentSha256===program.currentSha256&&
         manifest.authority.activeSha256===scope.activeSha256&&manifest.authority.originalSha256===scope.originalSha256,
         'DECAM_PREPARED_BOUND_ENTRY');
    need(directoryPin()===baseline&&leaseLive()===true&&read(files.manifest,65536).equals(manifestRaw)&&
         read(files.entry,1024*1024).equals(entry)&&read(files.fragment,1024*1024).equals(fragment),
         'DECAM_PREPARED_FINAL_FENCE');
    return Object.freeze({reservation:scope.reservation,originalParentPid:scope.originalParentPid,
        entrySha256:sha(entry),bindingSha256:sha(manifestRaw),librarySha256:program.librarySha256,
        profileFragmentSha256:program.profileFragmentSha256,profileContractSha256:program.profileContractSha256,
        timeBudgetSha256:program.timeBudgetSha256});
}

module.exports={observePreparedStart};
