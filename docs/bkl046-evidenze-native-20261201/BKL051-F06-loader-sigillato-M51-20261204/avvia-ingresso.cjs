'use strict';

// This literal is the outer startup entry. Its digest is provisioned
// independently of the files it verifies.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const crypto=require('node:crypto');
const [entry,pin,descriptor,descriptorPin,runPath,runPin]=process.argv.slice(2);
if(process.argv.length!==8||!path.isAbsolute(runPath??'')||!/^[a-f0-9]{64}$/.test(runPin??''))
    throw Error('F06_RUN_DESCRIPTOR_ARGUMENT');
if(!path.isAbsolute(entry)||typeof pin!=='string'||!/^[a-f0-9]{64}$/.test(pin))
    throw Error('F06_OUTER_ENTRY_ARGUMENT');
const info=fs.lstatSync(entry);
if(!info.isFile()||info.nlink!==1||info.size<1||info.size>1048576)
    throw Error('F06_OUTER_ENTRY_FILE');
const raw=fs.readFileSync(entry);
if(raw.length!==info.size||crypto.createHash('sha256').update(raw).digest('hex')!==pin)
    throw Error('F06_OUTER_ENTRY_PIN');
const scoped={exports:{}};
const imports=new Set(['node:fs','node:path','node:vm','node:crypto','node:child_process','node:readline']);
vm.compileFunction(raw.toString('utf8'),['module','exports','require'],{filename:entry})(
    scoped,scoped.exports,id=>{
        if(id==='node:util')return Object.freeze({types:Object.freeze({isProxy:require('node:util').types.isProxy})});
        if(!imports.has(id))throw Error('F06_OUTER_ENTRY_IMPORT');
        return require(id);
    });
const checked=scoped.exports.openReviewedLauncher({descriptorPath:descriptor,descriptorSha256:descriptorPin});
checked.run({path:runPath,sha256:runPin}).then(result=>{
    console.log(JSON.stringify(result));
}).catch(error=>{
    console.error(JSON.stringify({phase:'STOPPED_NO_RETRY',error:String(error)}));
    process.exitCode=1;
});
