'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {observeClose}=require('./osserva.cjs');
const data=JSON.parse(fs.readFileSync(0,'utf8'));
const {root,scope,start,registry,current,original,image,python}=data;
const helper=path.join(__dirname,'..','BKL046-MARS-DECam-chiusura-custodita-20261203','finestra-prova.py');
const pin=raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(pin(fs.readFileSync(helper)),'4b9b7a63b911c54d14f673bfb28849bd1aeebbb393984d2c3e2f3d71a0dbeca2');
function live(){
    return pin(fs.readFileSync(path.join(registry,'active.json')))===current&&
           pin(fs.readFileSync(path.join(registry,scope.reservation+'-original.json')))===original&&
           !fs.existsSync(path.join(registry,scope.reservation+'-released.json'));
}
function verifyOriginal(ticket){
    return spawnSync(python,['-I','-S','-B',helper,JSON.stringify(ticket)],{timeout:5000}).status===0;
}
const result=observeClose({root,scope,verifiedStart:start,verifyOriginal,leaseStillLive:live,captureImageSha256:image});
console.log(JSON.stringify(result));
