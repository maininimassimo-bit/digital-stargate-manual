'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const expected='97efa967b9f5a3a5a09dea197e9e21590a5f3f50bb1045200f4d076da89c43de';
const pin=raw=>createHash('sha256').update(raw).digest('hex');

function reader(root){
    const manifest=fs.readFileSync(path.join(__dirname,'manifest-osservatore.json'));
    if(pin(manifest)!==expected)throw Error('DECAM_LAUNCHER_OBSERVER_MANIFEST_PIN');
    const {schema,files}=JSON.parse(manifest);
    if(schema!=='BKL046_DECAM_OBSERVER_DEPLOYMENT_MANIFEST_V1'||!Array.isArray(files)||files.length!==10)
        throw Error('DECAM_LAUNCHER_OBSERVER_MANIFEST');
    for(const entry of files){
        const full=path.resolve(root,entry.path);
        const info=fs.lstatSync(full);
        if(!info.isFile()||info.isSymbolicLink()||info.size!==entry.length||
           fs.realpathSync.native(full).toLowerCase()!==full.toLowerCase()||pin(fs.readFileSync(full))!==entry.sha256)
            throw Error('DECAM_LAUNCHER_OBSERVER_MODULE');
    }
    return expected;
}

module.exports={reader};
