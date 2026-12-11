'use strict';

const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pin=value=>typeof value==='string'&&/^[a-f0-9]{64}$/.test(value);
const normalized=value=>path.win32.normalize(value).toLowerCase();
const fieldNames=['ledger','trustSha256','verifierSha256'];
const moduleName='tools.scientific_transients._calibration_pair_operator_entry';
const driverPath='tools/scientific_transients/_calibration_pair_operator_entry.py';

function readExact(file,expected,size){
    if(!path.isAbsolute(file)||!pin(expected))throw Error('F06_DEPLOYMENT_POLICY_SOURCE');
    const info=fs.lstatSync(file);
    if(!info.isFile()||info.nlink!==1||info.size<=0||info.size>4*1024*1024||
        (size!==undefined&&size!==info.size))throw Error('F06_DEPLOYMENT_POLICY_SOURCE');
    const bytes=fs.readFileSync(file);
    if(bytes.length!==info.size||hash(bytes)!==expected)throw Error('F06_DEPLOYMENT_POLICY_SOURCE');
    return bytes;
}

function readBoundPolicy(boot,{trust,verifier,trustSha256,grantLedger}){
    if(boot.entryModule!==moduleName)throw Error('F06_DEPLOYMENT_POLICY_MODULE');
    const index=JSON.parse(readExact(boot.sourcesManifestPath,boot.sourcesManifestSha256));
    if(typeof index.root!=='string'||!path.isAbsolute(index.root)||!Array.isArray(index.modules))
        throw Error('F06_DEPLOYMENT_POLICY_INDEX');
    const rows=index.modules.filter(row=>row?.name===moduleName);
    if(rows.length!==1||rows[0].path!==driverPath||rows[0].isPackage!==false)
        throw Error('F06_DEPLOYMENT_POLICY_MODULE');
    const source=readExact(path.join(index.root,driverPath),rows[0].sha256,rows[0].byteLength).toString('ascii');
    const declarations=[...source.matchAll(/^LAUNCHER_POLICY_HEX = "([a-f0-9]{2,8192})"$/gm)];
    if(declarations.length!==1||declarations[0][1].length%2!==0)
        throw Error('F06_DEPLOYMENT_POLICY_MISSING');
    const policy=JSON.parse(Buffer.from(declarations[0][1],'hex'));
    if(Object.keys(policy).sort().join()!==fieldNames.join()||
        !pin(policy.trustSha256)||policy.trustSha256==='0'.repeat(64)||
        trustSha256!==policy.trustSha256||hash(trust)!==policy.trustSha256||
        hash(verifier)!==policy.verifierSha256)
        throw Error('F06_DEPLOYMENT_POLICY_TRUST');
    const ledger=policy.ledger;
    if(typeof grantLedger!=='string'||typeof ledger?.path!=='string'||!/^O:[\\/]/i.test(ledger.path)||
        normalized(grantLedger)!==normalized(ledger.path))
        throw Error('F06_DEPLOYMENT_POLICY_LEDGER');
    return Object.freeze({...ledger});
}

function assertLedger(ledger){
    if(normalized(fs.realpathSync(ledger.path))!==normalized(ledger.path))
        throw Error('F06_DEPLOYMENT_POLICY_LEDGER_ALIAS');
    const stat=fs.lstatSync(ledger.path,{bigint:true});
    const actual=[stat.dev,stat.ino,stat.birthtimeNs].map(String).join(':');
    if(!stat.isDirectory()||actual!==ledger.identity)
        throw Error('F06_DEPLOYMENT_POLICY_LEDGER_IDENTITY');
}

module.exports={readBoundPolicy,assertLedger};
