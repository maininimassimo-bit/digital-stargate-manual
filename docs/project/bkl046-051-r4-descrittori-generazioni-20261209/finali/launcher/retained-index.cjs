'use strict';

const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const isPin=value=>typeof value==='string'&&/^[a-f0-9]{64}$/.test(value);
const normalized=value=>path.win32.normalize(value).toLowerCase();
const same=(a,b)=>['dev','ino','birthtimeNs','size','mtimeNs'].every(k=>a[k]===b[k]);

function readPinned(name,expected,limit){
    if (!isPin(expected)) throw Error('F06_RETAINED_READ_DIGEST');
    const before=fs.lstatSync(name,{bigint:true});
    if(!before.isFile()||before.nlink!==1n||before.size<1n||before.size>BigInt(limit))
        throw Error('F06_RETAINED_READ_FILE');
    const fd=fs.openSync(name,'r');
    try{
        const opened=fs.fstatSync(fd,{bigint:true});
        if(!same(before,opened))throw Error('F06_RETAINED_READ_IDENTITY');
        const raw=Buffer.alloc(Number(before.size));
        let offset=0;
        while(offset<raw.length){
            const got=fs.readSync(fd,raw,offset,raw.length-offset,null);
            if(!got)throw Error('F06_RETAINED_READ_LENGTH');
            offset+=got;
        }
        if(!same(before,fs.fstatSync(fd,{bigint:true}))||!same(before,fs.lstatSync(name,{bigint:true}))||
            sha(raw)!==expected)throw Error('F06_RETAINED_READ_PIN');
        return raw;
    }finally{fs.closeSync(fd);}
}

function makeRetainedReader({planPath,planSha256,operation}){
    if(!path.isAbsolute(planPath)||!isPin(planSha256)||
        typeof operation!=='string'||!/^[a-f0-9]{32}$/.test(operation))
        throw Error('F06_RETAINED_READ_CONFIGURATION');
    let directoryIdentity;
    return function read(expected){
        const plan=JSON.parse(readPinned(planPath,planSha256,1048576));
        const root=plan.root;
        if(plan.operationRef!==operation||typeof root!=='string'||!/^O:[\\/]/i.test(root)||
            plan.f06Storage?.outputPin?.path!==root)
            throw Error('F06_RETAINED_READ_PLAN');
        const dir=path.join(root,'native-retained',operation);
        if(normalized(fs.realpathSync(dir))!==normalized(dir))throw Error('F06_RETAINED_READ_ALIAS');
        const directory=fs.lstatSync(dir,{bigint:true});
        if(!directory.isDirectory())throw Error('F06_RETAINED_READ_DIRECTORY');
        const id=[directory.dev,directory.ino,directory.birthtimeNs].map(String).join(':');
        if(directoryIdentity!==undefined&&directoryIdentity!==id)throw Error('F06_RETAINED_READ_DIRECTORY_DRIFT');
        const raw=readPinned(path.join(dir,'retained-copy-index.json'),expected,65536);
        const index=JSON.parse(raw);
        if(index.protocol!=='DSG_DARK_RETAINED_COPY_INDEX_V1'||index.operationRef!==operation||
            index.planSha256!==planSha256||!Number.isSafeInteger(index.filesCopied)||
            index.filesCopied<1||index.filesCopied>8192||!Array.isArray(index.pages)||
            index.pages.length!==Math.ceil(index.filesCopied/128)||
            index.pages.some((page,i)=>page?.name!=='copy-page-'+String(i).padStart(4,'0')+'.json'||
                !isPin(page.sha256)||!Number.isSafeInteger(page.byteLength)||page.byteLength<=0)||
            index.fileSelectionAuthenticated!==false||index.processClosureAuthorized!==false||
            index.scientificAcceptance!==false)
            throw Error('F06_RETAINED_READ_INDEX_SCOPE');
        directoryIdentity=id;
        return raw;
    };
}

module.exports={makeRetainedReader};
