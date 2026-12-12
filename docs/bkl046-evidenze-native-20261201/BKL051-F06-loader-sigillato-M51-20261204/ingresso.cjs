'use strict';

const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const pin=value=>typeof value==='string'&&/^[a-f0-9]{64}$/.test(value);
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const normalize=name=>path.win32.normalize(name).toLowerCase();
const imports=new Set(['node:fs','node:path','node:vm','node:crypto','node:child_process','node:readline']);
const keys=['bootstrapBinding','directory','launcherManifestSha256','loaderSha256','protocol','subjectSha256'];
const canonical=obj=>'{'+Object.keys(obj).sort().map(key=>JSON.stringify(key)+':'+(
    typeof obj[key]==='string'?JSON.stringify(obj[key]):canonical(obj[key]))).join(',')+'}';

function pinned(file,digest,limit,code){
    if(!path.isAbsolute(file)||!pin(digest))throw Error(code);
    const before=fs.lstatSync(file,{bigint:true});
    if(!before.isFile()||before.nlink!==1n||before.size<1n||before.size>BigInt(limit))
        throw Error(code);
    const raw=fs.readFileSync(file);
    const after=fs.lstatSync(file,{bigint:true});
    if(!['dev','ino','birthtimeNs','size','mtimeNs'].every(k=>before[k]===after[k])||
        BigInt(raw.length)!==before.size||sha(raw)!==digest)
        throw Error(code);
    return raw;
}

function openReviewedLauncher({descriptorPath,descriptorSha256}){
    const raw=pinned(descriptorPath,descriptorSha256,65536,'F06_INGRESS_DESCRIPTOR_PIN');
    const config=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    if(Object.keys(config).sort().join()!==keys.join()||!Buffer.from(canonical(config)).equals(raw)||
        config.protocol!=='DSG_BKL051_F06_LAUNCHER_INGRESS_V1'||
        ![config.launcherManifestSha256,config.loaderSha256,config.subjectSha256].every(pin)||
        typeof config.directory!=='string'||!/^O:[\\/]/i.test(config.directory)||
        !fs.lstatSync(config.directory).isDirectory()||
        normalize(fs.realpathSync(config.directory))!==normalize(config.directory))
        throw Error('F06_INGRESS_DESCRIPTOR_SCOPE');
    const index=pinned(path.join(config.directory,'launcher-manifest.json'),config.launcherManifestSha256,
        65536,'F06_INGRESS_MANIFEST_PIN');
    if(JSON.parse(index)['pinned-loader.cjs']!==config.loaderSha256)
        throw Error('F06_INGRESS_LOADER_AGREEMENT');
    const loader=path.join(config.directory,'pinned-loader.cjs');
    const code=pinned(loader,config.loaderSha256,1048576,'F06_INGRESS_LOADER_PIN');
    const module={exports:{}};
    vm.compileFunction(new TextDecoder('utf-8',{fatal:true}).decode(code),
        ['module','exports','require'],{filename:loader})(module,module.exports,id=>{
        if(id==='node:util')return Object.freeze({types:Object.freeze({isProxy:require('node:util').types.isProxy})});
        if(!imports.has(id))throw Error('F06_INGRESS_IMPORT');
        return require(id);
    });
    const checked=module.exports.verifyPackage({
        directory:config.directory,manifestSha256:config.launcherManifestSha256,
        bootstrapBinding:config.bootstrapBinding,expectedSubjectSha256:config.subjectSha256
    });
    if(checked.subjectSha256!==config.subjectSha256)throw Error('F06_INGRESS_SUBJECT');
    return checked;
}

module.exports={openReviewedLauncher};
