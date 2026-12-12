'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {observePrepared}=require('./osserva.cjs');
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const [root,scopeRaw,binding,registry,activeSha256,originalSha256]=process.argv.slice(2);
const scope=JSON.parse(scopeRaw);
function leaseStillLive(candidate){
    if(candidate!==scope) return false;
    const get=name=>fs.readFileSync(path.join(registry,name));
    const active=get('active.json');
    const orig=get(scope.reservation+'-original.json');
    const row=JSON.parse(orig);
    return active.equals(get(scope.reservation+'-acquired.json'))&&hash(active)===activeSha256&&
        hash(orig)===originalSha256&&row.pid===scope.originalParentPid;
}
console.log(JSON.stringify(observePrepared({root,scope,expectedBindingSha256:binding,leaseStillLive})));
