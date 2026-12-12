'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {observeClose}=require('./osserva.cjs');
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const [python,root,scopeRaw,startRaw,registry,activeSha256,originalSha256,frameImagePin]=process.argv.slice(2);
const scope=JSON.parse(scopeRaw), verifiedStart=JSON.parse(startRaw);
function leaseStillLive(candidate){
    if(candidate!==scope) return false;
    const get=name=>fs.readFileSync(path.join(registry,name));
    const active=get('active.json');
    const original=get(scope.reservation+'-original.json');
    const lexeme=original.toString('utf8').match(/"creationFiletime"\s*:\s*([1-9][0-9]{0,19})(?=\s*[,}])/g);
    const exact=lexeme?.length===1&&lexeme[0].match(/[1-9][0-9]{0,19}$/)[0]===scope.originalParentFiletime;
    return active.equals(get(scope.reservation+'-acquired.json'))&&hash(active)===activeSha256&&
        hash(original)===originalSha256&&JSON.parse(original).pid===scope.originalParentPid&&exact;
}
function verifyOriginal(window){
    const checked=spawnSync(python,['-I','-S','-B',path.join(__dirname,'finestra-prova.py'),JSON.stringify(window)],
                            {stdio:['ignore','ignore','pipe'],windowsHide:true,timeout:4000});
    return checked.status===0;
}
console.log(JSON.stringify(observeClose({root,scope,verifiedStart,verifyOriginal,leaseStillLive,
                                        captureImageSha256:frameImagePin})));
