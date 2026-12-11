'use strict';

const cp = require('node:child_process');
const fs = require('node:fs');
const crypto = require('node:crypto');
const {verifyInstalled} = require('./coordinator-binding.cjs');

const root = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const digest = raw => crypto.createHash('sha256').update(raw).digest('hex');
const source = [
    'from hashlib import sha256',
    'import json,os,pathlib,sys,types',
    'path=pathlib.Path(sys.argv[1]); raw=path.read_bytes()',
    'if sha256(raw).hexdigest()!=sys.argv[2]:raise RuntimeError("R4_SOURCE_CHANGED")',
    'm=types.ModuleType("verified_r4");m.__file__=str(path);sys.modules[m.__name__]=m',
    'exec(compile(raw,str(path),"exec"),m.__dict__)',
    'rows=m.inventory(); wts=m.wts(); parent=os.getppid()',
    'if parent!=int(sys.argv[3]) or rows[os.getpid()][1]!=parent:raise RuntimeError("PARENT_CHANGED")',
    'if not any(name=="services.exe" and sid==0 for name,sid in wts.values()):raise RuntimeError("SESSION_ZERO_MISSING")',
    'session=wts[os.getpid()][1]',
    'if session<=0 or wts[parent][1]!=session:raise RuntimeError("DESKTOP_SESSION_CHANGED")',
    'print(json.dumps(dict(parentPid=parent,session=session,session0=sum(sid==0 for _,sid in wts.values()),pixInsight=sum(name=="pixinsight.exe" for name,_ in rows.values()))))'
].join('\n');

function preflight({python,pythonSha256,nodeSha256,window,commonAuthority,subjectSha256}) {
    if(process.env.COMPUTERNAME?.toUpperCase()!=='DSG-SHARED' ||
        digest(fs.readFileSync(process.execPath))!==nodeSha256 ||
        digest(fs.readFileSync(python))!==pythonSha256)
        throw Error('F06_RUN_RUNTIME');
    const exact=verifyInstalled({fs,crypto,commonAuthority,subjectSha256});
    const result=JSON.parse(cp.execFileSync(python,
        ['-I','-S','-B','-c',source,root+'/coordinator.py',exact.coordinatorSha256,String(process.pid)],
        {encoding:'utf8',timeout:15000,maxBuffer:16384,windowsHide:true}));
    if(result.parentPid!==process.pid||result.session!==window.session||
        !Number.isSafeInteger(result.session0)||result.session0<1||result.pixInsight!==0)
        throw Error('F06_RUN_PROCESS_INVENTORY');
    return Object.freeze({session:result.session,session0:result.session0,pixInsight:result.pixInsight});
}

module.exports={preflight};
