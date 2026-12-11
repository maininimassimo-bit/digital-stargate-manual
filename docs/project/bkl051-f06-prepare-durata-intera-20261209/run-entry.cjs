'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {preflight} = require('./preflight-runtime.cjs');

const pin = /^[a-f0-9]{64}$/;
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const text = bytes => new TextDecoder('utf-8',{fatal:true}).decode(bytes);
const normalize = p => path.win32.normalize(p).toLowerCase();
const same = (a,b) => ['dev','ino','birthtimeNs','size','mtimeNs'].every(k=>a[k]===b[k]);
const m51Budget = 240;

function read(record,max) {
    if (!record || Object.keys(record).sort().join()!=='path,sha256' ||
        typeof record.path!=='string' || !path.isAbsolute(record.path) ||
        typeof record.sha256!=='string' || !pin.test(record.sha256))
        throw Error('F06_RUN_FILE_PIN');
    const first = fs.lstatSync(record.path,{bigint:true});
    if (!first.isFile() || first.nlink!==1n || first.size<1n || first.size>BigInt(max))
        throw Error('F06_RUN_FILE_TYPE');
    const fd = fs.openSync(record.path,'r');
    try {
        if (!same(first,fs.fstatSync(fd,{bigint:true}))) throw Error('F06_RUN_FILE_CHANGED');
        const bytes = Buffer.alloc(Number(first.size));
        for (let offset=0;offset<bytes.length;) {
            const count = fs.readSync(fd,bytes,offset,bytes.length-offset,null);
            if (!count) throw Error('F06_RUN_FILE_CHANGED');
            offset+=count;
        }
        if (!same(first,fs.fstatSync(fd,{bigint:true})) ||
            !same(first,fs.lstatSync(record.path,{bigint:true})) || sha(bytes)!==record.sha256)
            throw Error('F06_RUN_FILE_CHANGED');
        return bytes;
    } finally {fs.closeSync(fd);}
}

function parseDurationRecord(raw, field, errorCode) {
    const source=text(raw);
    // Keep the numeric spelling checked by Python's exact integer type check.
    const record=JSON.parse(source,(key,value,context)=>{
        if (key===field && (typeof context?.source!=='string' || !/^[1-9][0-9]{0,3}$/.test(context.source)))
            throw Error(errorCode);
        return value;
    });
    // JSON.parse has checked the grammar. Strings are kept whole when scanning
    // property names so escaped keys and nested objects are checked correctly.
    const scopes=[];
    let previous;
    for (const [token] of source.matchAll(/"(?:[^"\\]|\\.)*"|[{}\[\]:]/gs)) {
        if (token==='{') scopes.push(new Set());
        else if (token==='[') scopes.push(null);
        else if (token==='}' || token===']') scopes.pop();
        else if (token===':') {
            const fields=scopes.at(-1);
            const name=JSON.parse(previous);
            if (fields.has(name)) throw Error(errorCode);
            fields.add(name);
        }
        previous=token;
    }
    return record;
}

function loadRun(record,binding,subjectSha256) {
    const descriptor=parseDurationRecord(read(record,65536),'budgetSeconds','F06_RUN_DESCRIPTOR');
    const fields=['approval','arb','bootstrap','bootstrapEntry','budgetSeconds','commonCurrentSha256','commonSubjectSha256','commonTrust','execution','grantLedger',
        'manifest','nativeDiagnostic','nodeSha256','owner','plan','protocol','rq','session','subjectSha256','trust','verifier'];
    if (Object.keys(descriptor).sort().join()!==fields.join() ||
        descriptor.protocol!=='DSG_BKL051_F06_RUN_INGRESS_V1' ||
        descriptor.subjectSha256!==subjectSha256 || !pin.test(descriptor.nodeSha256) ||
        !pin.test(descriptor.commonCurrentSha256) || !pin.test(descriptor.commonSubjectSha256) ||
        descriptor.budgetSeconds!==m51Budget ||
        !Number.isSafeInteger(descriptor.session) || descriptor.session<=0 ||
        ![descriptor.execution,descriptor.grantLedger,descriptor.nativeDiagnostic]
            .every(p=>typeof p==='string' && /^O:[\\/]/i.test(p) && path.isAbsolute(p)) ||
        !fs.lstatSync(descriptor.execution).isDirectory() ||
        normalize(fs.realpathSync(descriptor.execution))!==normalize(descriptor.execution) ||
        !fs.lstatSync(descriptor.grantLedger).isDirectory() ||
        normalize(fs.realpathSync(descriptor.grantLedger))!==normalize(descriptor.grantLedger) ||
        normalize(path.dirname(descriptor.nativeDiagnostic))!==normalize(descriptor.execution) ||
        fs.existsSync(descriptor.nativeDiagnostic))
        throw Error('F06_RUN_DESCRIPTOR');
    for (const [file,expected] of [
        ['bootstrap',binding.bootstrapSourceSha256],
        ['bootstrapEntry',binding.bootstrapEntrySha256],
        ['manifest',binding.bootstrapManifestSha256]
    ]) if (descriptor[file]?.sha256!==expected) throw Error('F06_RUN_BOOTSTRAP_BINDING');
    const budgetError='F06_RUN_PREPARE_BUDGET_BINDING';
    const plan=parseDurationRecord(read(descriptor.plan,1048576),'maxRuntimeSeconds',budgetError);
    const approval=parseDurationRecord(read(descriptor.approval,1048576),'maxRuntimeSeconds',budgetError);
    if (plan?.maxRuntimeSeconds!==descriptor.budgetSeconds ||
        approval?.maxRuntimeSeconds!==descriptor.budgetSeconds ||
        approval?.planSha256!==descriptor.plan.sha256)
        throw Error(budgetError);
    read(descriptor.bootstrap,1048576);
    const manifest=JSON.parse(text(read(descriptor.manifest,1048576)));
    if (manifest.loaderSha256!==binding.loaderSha256 ||
        manifest.sourcesManifestSha256!==binding.sourcesManifestSha256 ||
        manifest.pythonExecutableSha256!==binding.pythonExecutableSha256 ||
        manifest.pythonVersion!==binding.expectedPythonVersion ||
        normalize(manifest.pythonExecutable)!==normalize(binding.pythonExecutable))
        throw Error('F06_RUN_BOOTSTRAP_MANIFEST');
    const commonAuthority=Object.freeze({
        trustRaw:read(descriptor.commonTrust,65536),trustedTrustSha256:descriptor.commonTrust.sha256,
        trustedCurrentSha256:descriptor.commonCurrentSha256,trustedSubjectSha256:descriptor.commonSubjectSha256,
    });
    const authorityBytes={};
    for (const name of ['trust','arb','rq','owner','verifier'])
        authorityBytes[name]=read(descriptor[name],65536);
    return Object.freeze({deployment:Object.freeze({
        python:binding.pythonExecutable,pythonSha256:binding.pythonExecutableSha256,nodeSha256:descriptor.nodeSha256,
        loader:text(read(descriptor.bootstrapEntry,65536)),bootstrapEntrySha256:binding.bootstrapEntrySha256,
        loaderSha256:binding.loaderSha256,bootstrap:descriptor.bootstrap.path,bootstrapSha256:binding.bootstrapSourceSha256,
        manifest:descriptor.manifest.path,manifestSha256:binding.bootstrapManifestSha256,
        prepare:Object.freeze({command:'PREPARE',budgetSeconds:descriptor.budgetSeconds,planPath:descriptor.plan.path,
            planSha256:descriptor.plan.sha256,approvalPath:descriptor.approval.path,approvalSha256:descriptor.approval.sha256}),
        execution:descriptor.execution,grantLedger:descriptor.grantLedger,nativeDiagnostic:descriptor.nativeDiagnostic,
        subjectSha256,commonAuthority,trustSha256:descriptor.trust.sha256,window:Object.freeze({session:descriptor.session})
    }),authorityBytes:Object.freeze(authorityBytes)});
}

const delay = ms => new Promise(resolve=>setTimeout(resolve,ms));
async function drive(operator, notify, execution) {
    let terminal=false;
    operator.start();
    const completed=operator.wait();
    completed.then(()=>{terminal=true;},()=>{terminal=true;});
    while(!terminal && operator.status().session?.console.phase!=='WAITING_OPERATOR')
        await delay(50);
    if(!terminal) {
        const scope=operator.graphicalScope();
        notify({phase:'CAPTURING_FOR_SIGNER',reservation:scope.reservation,execution});
        // Its return is the verified signed packet, never caller review data.
        await operator.submitConsole();
    }
    return completed;
}

async function runReviewed({record,binding,subjectSha256,configure,notify}) {
    const input=loadRun(record,binding,subjectSha256);
    // Verify review receipts and grant before any preflight process is started.
    const operator=configure(input);
    const inventory=preflight(input.deployment);
    notify({phase:'PREFLIGHT_VERIFIED',subjectSha256,...inventory});
    return drive(operator,notify,input.deployment.execution);
}

module.exports={loadRun,drive,runReviewed};
