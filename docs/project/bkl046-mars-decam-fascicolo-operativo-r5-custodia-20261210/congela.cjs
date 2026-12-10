'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {COMPONENTS}=require('./verifica-rilascio.cjs');
const {encode,measurement}=require('../BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/verifica.cjs');
const root=path.dirname(__dirname);
const files=Object.entries(COMPONENTS).sort().map(([id,relative])=>{
    const raw=fs.readFileSync(path.join(root,relative));
    return {id,path:relative,sha256:createHash('sha256').update(raw).digest('hex'),size:raw.length};
});
const manifest=encode({schema:'BKL046_DECAM_SCM_COMPOSITION_V1',
    operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',host:'DSG-SHARED',files});
const measured=measurement({root,manifestRaw:manifest,requiredIds:Object.keys(COMPONENTS)});
const output=path.join(__dirname,'manifest-rilascio.json');
if(fs.existsSync(output)){
    if(!manifest.equals(fs.readFileSync(output)))throw Error('DECAM_RELEASE_MANIFEST_DRIFT');
}else fs.writeFileSync(output,manifest,{flag:'wx'});
console.log(JSON.stringify({manifestSha256:measured.manifestSha256,measuredFiles:files.length}));
