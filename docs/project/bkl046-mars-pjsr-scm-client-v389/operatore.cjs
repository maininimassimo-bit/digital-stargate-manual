'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');
const readline=require('node:readline');
const {spawn,execFileSync}=require('node:child_process');

const ROOT=path.dirname(__dirname);
const REGISTRY=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state');
const OUTPUT=path.join('O:/','BKL046-MARS-PJSR-ingresso-nativo-v354','runs');
const PYTHON='C:\\Program Files\\WindowsApps\\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\\dependencies\\python\\python.exe';
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const CONTROL=path.join('C:/','Program Files','DSG-MARS-PJSR-1719-Control');
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const hex32=/^[a-f0-9]{32}$/;
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(ok,reason){if(!ok)throw Error(reason);}
function pinned(relative,pin){
    const file=path.join(ROOT,relative);
    const raw=fs.readFileSync(file);
    need(hash(raw)===pin,'PJSR_OPERATOR_DEPENDENCY');
    return {file,raw};
}
function load(relative,pin){
    const {file,raw}=pinned(relative,pin);
    const local=new Module(file,module);
    local.filename=file;
    local._compile(raw.toString('utf8'),file);
    return local.exports;
}
const {stableFile}=load('BKL046-MARS-roundtrip-operatore-node-v1/canonico.cjs',
    'e63d5604d7d7ab1e14dbd67ee4af3c30fdbbb4295480e904d158e99b43c8ea7e');
const {openAuthority,operation,plan,canonical}=load('BKL046-MARS-PJSR-autorita-terminale-v378/autorita.cjs',
    '433977a098e0e73ac41360d2e5a51652396c3c20698c2faba59d585208676502');
const {bindRemoteClaim}=load('BKL046-MARS-PJSR-trasporto-v387/broker.cjs',
    'cf50052e2a649c404199131063977545afe2bae515c000887d0cc5b21567acad');
const {bindChannel}=load('BKL046-MARS-PJSR-canale-terminale-v379/canale.cjs',
    '9d2f9e32ab7ecb82fcaa28d6a5e2acab34433d570764977b5cf03a37f6d05d5b');
const {bindEvidence,releaseAfterEvidence}=load('BKL046-MARS-PJSR-autorita-terminale-v378/rilascio.cjs',
    '2ce5541870a97afe1b84f4a935ed993eca921b719e34b9bcb0d7ea90751f391d');

const {bindTransport}=load('BKL046-MARS-PJSR-trasporto-v387/trasporto.cjs',
    '566c6d3100c3cbd641599adce1349d9572e96d84fa441884a7f2f127e9329f10');

function start(python,args){
    const child=spawn(python,args,{stdio:['pipe','pipe','pipe'],shell:false});
    child.stdin.on('error',()=>{});
    child.stderr.resume();
    const done=new Promise(resolve=>{
        child.once('error',()=>resolve({code:null,signal:null}));
        child.once('close',(code,signal)=>resolve({code,signal}));
    });
    function send(row){
        const raw=Buffer.from(JSON.stringify(row)+'\n');
        need(!child.stdin.destroyed&&raw.length<=8192,'PJSR_OPERATOR_PACKET');
        child.stdin.write(raw);
    }
    return {child,done,send};
}
async function bounded(promise,ms,reason) {
    let timer;
    try{return await Promise.race([promise,new Promise((_,reject)=>{
        timer=setTimeout(()=>reject(Error(reason)),ms);
    })]);}
    finally{clearTimeout(timer);}
}
function reader(child){
    const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    return async function receive(expected){
        const frame=await bounded(lines.next(),10000,'PJSR_OPERATOR_GUARDIAN_TIMEOUT');
        need(!frame.done&&Buffer.byteLength(frame.value)<=8192,'PJSR_OPERATOR_GUARDIAN_RESPONSE');
        const row=JSON.parse(frame.value);
        need(row.status===expected,'PJSR_OPERATOR_GUARDIAN_RESPONSE');
        return row;
    };
}
function active(state){
    try{return stableFile(path.join(state,'active.json'),8192);}
    catch(error){if(error.code==='ENOENT')return null;throw error;}
}
function records(state,reservation){
    const read=kind=>stableFile(path.join(state,reservation+'-'+kind+'.json'),8192);
    return {acquired:read('acquired'),original:read('original'),active:active(state)};
}
function stableLease(state,reservation,guardianPid,original){
    const row=records(state,reservation);
    need(row.active?.equals(row.acquired),'PJSR_OPERATOR_ACTIVE_RECORD');
    const lease=JSON.parse(row.acquired);
    const bound=JSON.parse(row.original);
    const clocks=[...row.original.toString().matchAll(/"creationFiletime"\s*:\s*([0-9]+)\s*[,}]/g)];
    need(lease.reservation===reservation&&lease.operation===operation&&lease.milestone==='BKL-046'&&
         lease.coordinatorPid===guardianPid&&lease.protocol==='DSG_PI_SERIAL_V1'&&
         bound.pid===original.pid&&bound.callerPid===process.pid&&
         clocks.length===1&&clocks[0][1]===original.creationFiletime,'PJSR_OPERATOR_R4_SCOPE');
    const again=records(state,reservation);
    need(again.active?.equals(row.active)&&again.acquired.equals(row.acquired)&&again.original.equals(row.original),
         'PJSR_OPERATOR_LEASE_DRIFT');
    return {reservation,operation,session:original.session,activeSha256:hash(row.active),originalSha256:hash(row.original)};
}
function observe(python,pid){
    const {file}=pinned('BKL046-MARS-roundtrip-padre-figlio-v1/identita.py',
        '3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca');
    const code=[
        'from pathlib import Path','import sys,json','from hashlib import sha256',
        'path=Path(sys.argv[1])','raw=path.read_bytes()',
        "assert sha256(raw).hexdigest()=='3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca'",
        'ns={}','exec(compile(raw,str(path),"exec"),ns)',
        'with ns["LiveProcess"](int(sys.argv[2])) as p: print(json.dumps(p.observe()))',
    ].join('\n');
    return JSON.parse(execFileSync(python,['-I','-S','-B','-c',code,file,String(pid)],{timeout:5000,maxBuffer:16384}));
}

function bindTerminalRead(folder,reservation,guard) {
    const identity=()=>{
        const stat=fs.lstatSync(folder,{bigint:true});
        need(stat.isDirectory()&&!stat.isSymbolicLink()&&
             path.normalize(folder).toLowerCase()===fs.realpathSync.native(folder).toLowerCase(),
             'PJSR_OPERATOR_TERMINAL_PATH');
        return [stat.dev,stat.ino,stat.birthtimeNs].join(':');
    };
    need(path.isAbsolute(folder)&&path.basename(folder)===reservation,'PJSR_OPERATOR_TERMINAL_SCOPE');
    return wanted=>{
        need(wanted===reservation&&guard()===true,'PJSR_OPERATOR_TERMINAL_SCOPE');
        const before=identity();
        const raw=stableFile(path.join(folder,'terminal-evidence.json'),8192);
        need(identity()===before&&guard()===true,'PJSR_OPERATOR_TERMINAL_DRIFT');
        return raw;
    };
}

async function orchestrate(spec,{authorityConfig,request,nonce,issuePermit}) {
    need(hex32.test(request)&&hex32.test(nonce)&&typeof issuePermit==='function'&&
         typeof spec.confirmCommit==='function','PJSR_OPERATOR_REQUEST');
    need(await spec.confirm()===true&&active(spec.state)===null,'PJSR_OPERATOR_PREFLIGHT_BLOCKED');
    const op=observe(spec.python,process.pid);
    need(op.pid===process.pid&&op.session>0,'PJSR_OPERATOR_SESSION');
    let readLease=()=>active(spec.state)===null?null:{active:true};
    let verifyExit=()=>false,readTerminal=()=>null;
    const authority=openAuthority({...authorityConfig,readLease:()=>readLease(),readTerminal:value=>readTerminal(value),verifyExit:(...args)=>verifyExit(...args)});
    const sign=body=>bounded(Promise.resolve().then(()=>issuePermit(body)),12000,'PJSR_OPERATOR_SIGN_TIMEOUT');
    const acquire={action:'ACQUIRE',operation,reservation:null,request,nonce,descriptorSha256:plan};
    const acquireRaw=await sign(acquire);
    need(spec.confirmCommit()===true&&active(spec.state)===null,'PJSR_OPERATOR_PREFLIGHT_DRIFT');
    await bounded(authorityConfig.claimStore.prepare(acquire,acquireRaw),14000,'PJSR_OPERATOR_BROKER_TIMEOUT');
    need(spec.confirmCommit()===true&&active(spec.state)===null,'PJSR_OPERATOR_PREFLIGHT_DRIFT');
    const acquirePermit=authority.consume(acquire,acquireRaw);
    need(active(spec.state)===null&&Date.now()<acquirePermit.expiresUtcMs,'PJSR_OPERATOR_ACQUIRE_FENCED');
    const guardian=start(spec.python,spec.guardianArgs);
    const receive=reader(guardian.child);
    let parent;
    try {
        const ready=await receive('LEASE_READY');
        const reservation=ready.reservation;
        need(uuid.test(reservation),'PJSR_OPERATOR_RESERVATION');
        parent=start(spec.python,spec.parentArgs);
        const info=observe(spec.python,parent.child.pid);
        need(info.pid===parent.child.pid&&info.session===op.session,'PJSR_OPERATOR_PARENT_ID');
        guardian.send({command:'BIND_ORIGINAL',pid:info.pid,creationFiletime:info.creationFiletime});
        const ack=await receive('ORIGINAL_BOUND');
        need(ack.pid===info.pid&&ack.creationFiletime===info.creationFiletime&&ack.callerPid===op.pid,'PJSR_OPERATOR_ACK');
        readLease=()=>stableLease(spec.state,reservation,guardian.child.pid,info);
        const lease=readLease();
        const guard=()=>guardian.child.exitCode===null&&guardian.child.signalCode===null&&canonical(readLease())===canonical(lease);
        const binding={operation,reservation,session:op.session,request,nonce,descriptorSha256:plan};
        readTerminal=bindTerminalRead(spec.output(reservation),reservation,guard);
        const channel=bindChannel(parent.child,{binding,guard,authority,issuePermit:sign});
        const {operation:opName,session,activeSha256,originalSha256}=lease;
        parent.send({
            operator:op,request,nonce,profile_sha256:authorityConfig.profileSha256,guardian_pid:guardian.child.pid,acknowledge:ack,
            parent_scope:{operation:opName,reservation,session,originalParentPid:info.pid,originalParentFiletime:info.creationFiletime},
            grant:{operation:opName,reservation,milestone:'BKL-046',guardianPid:guardian.child.pid,activeSha256,originalSha256}
        });
        const ended=await bounded(parent.done,140000,'PJSR_OPERATOR_PARENT_TIMEOUT');
        need(ended.code===0&&ended.signal===null,'PJSR_OPERATOR_PARENT_EXIT');
        const candidate=channel.outcome();
        const verifyEvidence=bindEvidence(spec.output(reservation),binding);
        verifyExit=(req,witness)=>canonical(verifyEvidence(candidate,lease))===canonical(req)&&
            candidate.body.exit.pid===witness.pid&&candidate.body.exit.creationFiletime===witness.creationFiletime;
        return await releaseAfterEvidence({parent:parent.child,lease,candidate,readLease,
            verifyEvidence,authority,issuePermit:sign,guardian:{send:guardian.send,receive,done:guardian.done,
                readReleased:()=>stableFile(path.join(spec.state,reservation+'-released.json'),8192),
                readRecords:()=>records(spec.state,reservation)}});
    } finally {
        if(parent)parent.child.stdin.end();
        guardian.child.stdin.end();
        await bounded(guardian.done,10000,'PJSR_OPERATOR_GUARDIAN_STILL_RUNNING');
    }
}

function pythonSnapshot(file,raw,args=[]){
    const wrapper='import base64,sys; p=sys.argv[1]; b=base64.b64decode(sys.argv[2],validate=True); sys.argv=[p,*sys.argv[3:]]; __file__=p; exec(compile(b,p,"exec"))';
    const encoded=raw.toString('base64');
    need(encoded.length<30000,'PJSR_OPERATOR_SNAPSHOT_SIZE');
    return ['-I','-S','-B','-c',wrapper,file,encoded,...args];
}

const runtimeFiles=Object.freeze([
    "BKL046-MARS-DECam-trasporto-Qt-v349/testimone-pjsr.js",
    "BKL046-MARS-PJSR-ARB-v364/original_parent.py",
    "BKL046-MARS-PJSR-ARB-v364/preflight.py",
    "BKL046-MARS-PJSR-ARB-v364/r4_snapshot.py",
    "BKL046-MARS-PJSR-SCM-client-v389/operatore.cjs",
    "BKL046-MARS-PJSR-SCM-client-v389/osserva-servizio.py",
    "BKL046-MARS-PJSR-UIA-runtime-v384/Interop.dll",
    "BKL046-MARS-PJSR-UIA-runtime-v384/leggi-terminale.ps1",
    "BKL046-MARS-PJSR-UIA-runtime-v384/uia_adapter.py",
    "BKL046-MARS-PJSR-autorita-terminale-v378/autorita.cjs",
    "BKL046-MARS-PJSR-autorita-terminale-v378/rilascio.cjs",
    "BKL046-MARS-PJSR-canale-terminale-v379/canale.cjs",
    "BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py",
    "BKL046-MARS-PJSR-fine-script-v365/terminale.py",
    "BKL046-MARS-PJSR-fine-script-v365/testimone-terminale.js",
    "BKL046-MARS-PJSR-identita-finestra-v356/finestra_nativa.py",
    "BKL046-MARS-PJSR-image-runtime-v385/image_runtime.py",
    "BKL046-MARS-PJSR-image-runtime-v385/ingresso.py",
    "BKL046-MARS-PJSR-image-runtime-v385/padre_nativo.py",
    "BKL046-MARS-PJSR-integrato-v386/ingresso-padre.py",
    "BKL046-MARS-PJSR-launcher-terminale-v377/terminale_binding.py",
    "BKL046-MARS-PJSR-padre-nativo-v359/pipe_avvio.py",
    "BKL046-MARS-PJSR-preflight-budget-v382/chiusura_terminale.py",
    "BKL046-MARS-PJSR-terminale-integrato-v376/genera-terminale.py",
    "BKL046-MARS-PJSR-testimone-v351/attesta_testimone.py",
    "BKL046-MARS-PJSR-testimone-v351/piano.json",
    "BKL046-MARS-PJSR-testimone-v351/prepara_avvio.py",
    "BKL046-MARS-PJSR-trasporto-v387/broker.cjs",
    "BKL046-MARS-PJSR-trasporto-v387/client_pipe.py",
    "BKL046-MARS-PJSR-trasporto-v387/trasporto.cjs",
    "BKL046-MARS-PJSR-workload-v372/broker_pipe.py",
    "BKL046-MARS-PJSR-workload-v372/workload.py",
    "BKL046-MARS-roundtrip-operatore-node-v1/canale.cjs",
    "BKL046-MARS-roundtrip-operatore-node-v1/canale.py",
    "BKL046-MARS-roundtrip-operatore-node-v1/canonico.cjs",
    "BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
    "BKL046-Stream34-candidata-local-v11/collect_guardian_binding.py",
    "BKL046-Stream34-candidata-local-v11/guardian_binding.py",
    "BKL046-Stream34-candidata-local-v11/native_stream_host_memory_preflight_h_v1.py",
    "BKL046-Stream34-candidata-local-v11/weighted_native_memory_budget_h_v1.py"
]);
function deploymentManifest(raw,expected){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536&&hash(raw)===expected,
         'PJSR_OPERATOR_DEPLOYMENT_MANIFEST_PIN');
    const manifest=JSON.parse(raw);
    need(raw.equals(Buffer.from(canonical(manifest)))&&
         Object.keys(manifest).sort().join(',')==='files,host,operation,schema'&&
         manifest.schema==='BKL046_MARS_PJSR_LAUNCHER_MANIFEST_V2'&&manifest.operation===operation&&
         manifest.host==='DSG-SHARED'&&Array.isArray(manifest.files)&&manifest.files.length===runtimeFiles.length,
         'PJSR_OPERATOR_DEPLOYMENT_MANIFEST_SCOPE');
    for(let i=0;i<runtimeFiles.length;i++){
        const entry=manifest.files[i];
        need(entry&&Object.keys(entry).sort().join(',')==='path,sha256'&&
             entry.path===runtimeFiles[i]&&typeof entry.sha256==='string'&&/^[a-f0-9]{64}$/.test(entry.sha256),
             'PJSR_OPERATOR_DEPLOYMENT_MANIFEST_ENTRY');
        const file=path.join(ROOT,entry.path);
        need(path.normalize(file).toLowerCase()===fs.realpathSync.native(file).toLowerCase()&&
             hash(stableFile(file,1048576))===entry.sha256,'PJSR_OPERATOR_DEPENDENCY');
    }
    return true;
}
function inspectCanonical(){
    need(process.platform==='win32'&&process.env.COMPUTERNAME?.toUpperCase()==='DSG-SHARED'&&
         hash(fs.readFileSync(PYTHON))===PYTHON_PIN,'PJSR_OPERATOR_RUNTIME');
    const {file,raw}=pinned('BKL046-MARS-PJSR-ARB-v364/preflight.py',
        '79bf69f3c00e7c692481e111e84a24f77c4802e894d08bbb8d25c0273cc4ea0c');
    const code='import json,sys; p=sys.argv[1]; n={"__file__":p}; exec(compile(bytes.fromhex(sys.argv[2]),p,"exec"),n); print(json.dumps(n["inspect"]()))';
    return JSON.parse(execFileSync(PYTHON,['-I','-S','-B','-c',code,file,raw.toString('hex')],
        {timeout:14000,maxBuffer:65536}));
}

async function runCanonical(issuePermit) {
    const preflight=inspectCanonical();
    need(preflight.preflightBlockers.length===0,'PJSR_OPERATOR_PREFLIGHT_BLOCKED');
    // Provisioned by the trusted deployment procedure. No trust facts come from a request or a checkout.
    need(fs.realpathSync.native(CONTROL).toLowerCase()===CONTROL.toLowerCase(),'PJSR_OPERATOR_CONTROL_PATH');
    const read=name=>stableFile(path.join(CONTROL,name),65536);
    const configurationRaw=read('configuration.json');
    const configuration=JSON.parse(configurationRaw);
    const launcherManifest=read('launcher-manifest.json');
    const confirmProfile=()=>hash(read('profile.json'))===configuration.profileSha256;
    need(confirmProfile(),'PJSR_OPERATOR_PROFILE_PIN');
    deploymentManifest(launcherManifest,configuration.launcherSha256);
    const trustRaw=read('trust.json'),subjectRaw=read('subject.json');
    need(typeof configuration.serviceConfigurationSha256==='string'&&
         /^[a-f0-9]{64}$/.test(configuration.serviceConfigurationSha256),'PJSR_OPERATOR_SERVICE_CONFIG_PIN');
    const observer=pinned('BKL046-MARS-PJSR-SCM-client-v389/osserva-servizio.py',
        'd12b2e4db9adddcb0417e16226e89338bf90f4f9b61dfdcca0e5021de13e4650');
    const observeServer=()=>JSON.parse(execFileSync(PYTHON,
        pythonSnapshot(observer.file,observer.raw,[configuration.serviceConfigurationSha256]),
        {timeout:3000,maxBuffer:16384,windowsHide:true}));
    const exchange=bindTransport({python:PYTHON,endpoint:"\\\\.\\pipe\\DSG-MARS-PJSR-1719-Broker",observeServer});
    const claimStore=bindRemoteClaim({exchange,publicDer:read('broker.pub.der'),
        brokerPublicSha256:configuration.brokerPublicSha256,enrollmentSha256:hash(read('enrollment.json')),
        subjectSha256:configuration.subjectSha256});
    const arbRaw=read('arb.json'),rqRaw=read('rq.json'),enrollmentRaw=read('enrollment.json');
    const parent=pinned('BKL046-MARS-PJSR-integrato-v386/ingresso-padre.py',
        '755856efd3f86fa4f6974a5bc05d90ac825cb66b98871472db3bb7142206ec0e');
    const precheck=()=>{
        need(confirmProfile(),'PJSR_OPERATOR_PROFILE_PIN');
        const result=execFileSync(PYTHON,pythonSnapshot(parent.file,parent.raw,['--precheck',configuration.profileSha256]),
                                 {timeout:14000,maxBuffer:16384,windowsHide:true});
        return result.toString('utf8').trim()==='PJSR_PREREQUISITES_OK';
    };
    const guardianFile=preflight.guardianCandidateArgs[4];
    const guardianCode=stableFile(guardianFile,65536);
    need(hash(guardianCode)==='d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335','PJSR_OPERATOR_GUARDIAN_PIN');
    return orchestrate({state:REGISTRY,python:PYTHON,
        guardianArgs:pythonSnapshot(guardianFile,guardianCode,preflight.guardianCandidateArgs.slice(5)),
        parentArgs:pythonSnapshot(parent.file,parent.raw),
        output:reservation=>path.join(OUTPUT,reservation),
        confirm:()=>deploymentManifest(launcherManifest,configuration.launcherSha256)&&precheck()&&
            inspectCanonical().preflightBlockers.length===0&&observeServer().pid>0,
        confirmCommit:()=>read('configuration.json').equals(configurationRaw)&&
            read('launcher-manifest.json').equals(launcherManifest)&&confirmProfile()},{
        authorityConfig:{trustRaw,subjectRaw,arbRaw,rqRaw,enrollmentRaw,
            trustSha256:configuration.trustSha256,subjectSha256:configuration.subjectSha256,
            launcherSha256:configuration.launcherSha256,profileSha256:configuration.profileSha256,claimStore},
        request:configuration.request,nonce:configuration.nonce,issuePermit
    });
}

module.exports={bindTerminalRead,orchestrate,runCanonical,inspectCanonical,deploymentManifest,pythonSnapshot};
