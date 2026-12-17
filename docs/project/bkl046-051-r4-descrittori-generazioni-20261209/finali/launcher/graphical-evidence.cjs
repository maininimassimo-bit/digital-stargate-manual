'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const normal=p=>path.win32.normalize(p).toLowerCase();
const guid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const files={capture:['packet','console','frame','windowBinding','resultReceipt'],
    close:['packet','beforeFrame','action','afterState']};
const fileLimits={packet:65536,console:65536,frame:16777216,windowBinding:65536,
    resultReceipt:1048576,beforeFrame:16777216,action:65536,afterState:65536,request:65536};

function snapshot(value,names){
    const body={};
    for(const key of names){
        const raw=value?.[key];
        if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>fileLimits[key])
            throw Error('F06_GRAPHICAL_EVIDENCE_BYTES:'+key);
        body[key]=Buffer.from(raw);
    }
    return body;
}

function makeGraphicalEvidenceWriter(execution){
    if(!/^O:[\\/]/i.test(execution)||normal(fs.realpathSync(execution))!==normal(execution)||
        !fs.lstatSync(execution).isDirectory())
        throw Error('F06_GRAPHICAL_EVIDENCE_ROOT');
    const root=path.join(execution,'graphical-evidence');
    let sequence=0, captured=null, identity=null;
    const directoryId=name=>{
        const info=fs.lstatSync(name,{bigint:true});
        if(!info.isDirectory())throw Error('F06_GRAPHICAL_EVIDENCE_DIRECTORY');
        return [info.dev,info.ino,info.birthtimeNs].map(String).join(':');
    };
    const originalDirectory=directoryId(execution);
    function write(file,raw){
        fs.writeFileSync(file,raw,{flag:'wx',flush:true});
        if(!fs.readFileSync(file).equals(raw))throw Error('F06_GRAPHICAL_EVIDENCE_READBACK');
    }
    const receipts=new Map();
    function archive(kind,request,evidence,scope){
        if(!guid.test(scope.reservation)||kind!==(sequence===0?'capture':'close')||sequence>1)
            throw Error('F06_GRAPHICAL_EVIDENCE_ORDER');
        sequence++;
        const same=JSON.stringify(scope);
        if(captured!==null&&captured!==same)throw Error('F06_GRAPHICAL_EVIDENCE_BINDING');
        if(directoryId(execution)!==originalDirectory)throw Error('F06_GRAPHICAL_EVIDENCE_ROOT_DRIFT');
        if(kind==='capture'){
            fs.mkdirSync(root);
            identity=directoryId(root);
        }
        if(directoryId(root)!==identity)throw Error('F06_GRAPHICAL_EVIDENCE_DIRECTORY_DRIFT');
        const output=path.join(root,kind);
        fs.mkdirSync(output);
        const dir=directoryId(output);
        const payload=snapshot({...evidence,request},[...files[kind],'request']);
        const manifest={schema:'DSG_BKL051_F06_GRAPHICAL_BYTES_V1',kind,scope,files:{}};
        for(const [key,raw] of Object.entries(payload)){
            const file=key+'.bin';
            write(path.join(output,file),raw);
            manifest.files[key]={file,byteLength:raw.length,sha256:sha(raw)};
        }
        const index=Buffer.from(JSON.stringify(manifest));
        write(path.join(output,'manifest.json'),index);
        if(directoryId(root)!==identity||directoryId(output)!==dir||directoryId(execution)!==originalDirectory)
            throw Error('F06_GRAPHICAL_EVIDENCE_DIRECTORY_DRIFT');
        receipts.set(kind,{output,dir,indexSha256:sha(index),files:manifest.files});
        captured=same;
        return Object.freeze({kind,manifestSha256:sha(index)});
    }
    function verify(kind) {
        const receipt=receipts.get(kind);
        if(!receipt||directoryId(root)!==identity||directoryId(receipt.output)!==receipt.dir||
            directoryId(execution)!==originalDirectory)
            throw Error('F06_GRAPHICAL_EVIDENCE_INCOMPLETE');
        function check(file,expected,size) {
            const info=fs.lstatSync(file);
            if(!info.isFile()||info.nlink!==1||(size!==undefined&&info.size!==size)||
                sha(fs.readFileSync(file))!==expected)
                throw Error('F06_GRAPHICAL_EVIDENCE_CHANGED');
        }
        check(path.join(receipt.output,'manifest.json'),receipt.indexSha256);
        for(const row of Object.values(receipt.files))
            check(path.join(receipt.output,row.file),row.sha256,row.byteLength);
        return true;
    }
    function custodyManifest(){
        const bundles={};
        for(const kind of ['capture','close']){
            verify(kind);
            const receipt=receipts.get(kind);
            const manifest=path.join(receipt.output,'manifest.json');
            bundles[kind]={'manifest.json':{byteLength:fs.statSync(manifest).size,sha256:receipt.indexSha256}};
            for(const row of Object.values(receipt.files))
                bundles[kind][row.file]={byteLength:row.byteLength,sha256:row.sha256};
        }
        return {execution,bundles};
    }
    return Object.freeze({archive,verify,custodyManifest});
}

module.exports={makeGraphicalEvidenceWriter,snapshot,files};
