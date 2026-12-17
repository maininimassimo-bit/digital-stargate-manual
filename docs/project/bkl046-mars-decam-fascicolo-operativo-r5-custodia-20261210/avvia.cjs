'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {createHash,randomBytes}=require('node:crypto');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {createInterface}=require('node:readline');
const ROOT=path.dirname(__dirname);
const OUT='O:/BKL046-MARS-DECam-operazioni-v4';
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const NODE='C:/Program Files/DSG-MARS-v12-Signer/node.exe';
const COORD='K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const PARENT='BKL046-MARS-DECam-Bootstrap-Padre-V4-R2-20261210';
const READER='BKL046-MARS-DECam-Lettura-FD3-Operativa-20261210';
const COMPOSITION='BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210';
const PY_ARGS=['-I','-S','-B'];
const USER='S-1-5-21-3375017807-3726148932-4092082785-1002';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const CHAIN_FIELDS=['trustRaw','subjectRaw','arbRaw','rqRaw','enrollmentRaw','ownerRaw'];
const COMPOSITION_FIELDS=['manifestRaw','subjectRaw','arbRaw','rqRaw','enrollmentBindingRaw'];
const COMP_PIN='e5071e460397f82f7910b331d837b5aaae555db2bee861bc632f6b090a9693a8';
const INSTALL_ARCHIVE='c9077ec300fc83bc28b53231de4af04f8aaa337eee6fc98bc0441bec2cffe81e';
const FILES={
    'rileggi.py':'120864680329950d8c20b1b24b33ebb2561d27f64956fba7871e424c7e519bca',
    'colleziona.py':'8b2fc8e380ac767bcc053fa8a0f4f6cc6bc4259f6b48a86cafa224f8668b459b',
    'barriera.py':'effa508f83107bd102da7b4afe1401bf8e6dec168a14149e44b1681217bc1f2e',
    'osserva.py':'73c57441526331ea413358d5b2e90857f690405caabd395cefa39af2d72397d0',
};
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
function exact(row,fields){return row&&typeof row==='object'&&!Array.isArray(row)&&
    Object.keys(row).length===fields.length&&fields.every(key=>Object.hasOwn(row,key));}
function samePath(a,b){return path.normalize(a).toLowerCase()===path.normalize(b).toLowerCase();}

function pinned(file,pin){
    const name=path.normalize(file);
    const info=fs.lstatSync(name);
    need(info.isFile()&&!info.isSymbolicLink()&&info.nlink===1&&samePath(fs.realpathSync.native(name),name),
         'DECAM_OPERATOR_ENTRY_FILE');
    const actual=hash(fs.readFileSync(name));
    need(actual===pin,'DECAM_OPERATOR_ENTRY_PIN');
    return name;
}
function member(name,pin){return pinned(path.join(ROOT,name),pin);}
function b64(text,max){
    need(typeof text==='string'&&text.length<=Math.ceil(max/3)*4,'DECAM_OPERATOR_ENTRY_PACKET');
    const bytes=Buffer.from(text,'base64');
    need(bytes.length>0&&bytes.length<=max&&bytes.toString('base64')===text,'DECAM_OPERATOR_ENTRY_PACKET');
    return bytes;
}
function material(raw){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=393216,'DECAM_OPERATOR_ENTRY_LENGTH');
    const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(exact(row,['science','composition','release'])&&exact(row.science,CHAIN_FIELDS)&&
         exact(row.composition,COMPOSITION_FIELDS)&&exact(row.release,COMPOSITION_FIELDS),'DECAM_OPERATOR_ENTRY_SCHEMA');
    const chain=Object.fromEntries(CHAIN_FIELDS.map(key=>[key,b64(row.science[key],32768)]));
    const composition=Object.fromEntries(COMPOSITION_FIELDS.map(key=>[key,b64(row.composition[key],
        key==='manifestRaw'?65536:16384)]));
    need(hash(chain.trustRaw)===TRUST,'DECAM_OPERATOR_ENTRY_TRUST');
    need(hash(composition.manifestRaw)===COMP_PIN,'DECAM_OPERATOR_ENTRY_COMPOSITION');
    const release=Object.fromEntries(COMPOSITION_FIELDS.map(key=>[key,b64(row.release[key],
        key==='manifestRaw'?65536:16384)]));
    return {chain:{...chain,trustSha256:TRUST,subjectSha256:hash(chain.subjectRaw)},composition,release};
}

function installedPins(){
    const measured={
        installedLauncherSha256:[PARENT+'/manifest-candidato.json','3b84a09a9a67dff97636934824b3b867f30a547b6fdd03e02e6688b075c63d8e'],
        installedPixInsightSha256:['C:/Program Files/PixInsight/bin/PixInsight.exe','76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943'],
        installedR4ManifestSha256:[COORD+'/MANIFEST-R4.json','61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150'],
        installedCurrentSha256:[COORD+'/CURRENT.json','da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd'],
        installedEvidenceSha256:['BKL046-MARS-DECam-Fascicolo-Differenziale-20261209/finali/soggetto.json','9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c'],
        installedLibrarySha256:['BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209/finali/libreria.js','bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0'],
        installedProfileFragmentSha256:['BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203/decam-fragment.xspd','82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499'],
        installedProfileContractSha256:['BKL046-MARS-DECam-Custodia-Profilo-Differenziale-20261209/contratto-profilo.json','fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986'],
        installedTimeBudgetSha256:['BKL046-MARS-DECam-Scadenze-Native-20261209/budget.json','998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f'],
    };
    const pins=Object.fromEntries(Object.entries(measured).map(([field,[name,pin]])=>{
        pinned(path.isAbsolute(name)?name:path.join(ROOT,name),pin);
        return [field,pin];
    }));
    const observer=require(member('BKL046-MARS-DECam-Launcher-Osservatore-V4-20261210/manifesto.cjs',
        '10a33c32ca215e82eecdb53ecd7b99c2d695c30cb7ab36da3547c4f5cf6fbf39'));
    return {...pins,installedObserverManifestSha256:observer.reader(ROOT)};
}

function storage(expected,root=OUT){
    const {bindClaimStore,directoryIdentity}=require(member('BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs',
        '5f486fcec61c644089384f4b21b0b1171e6ae9e5ee6da77bb889a203d670241a'));
    const names=['launcher-enrolled-r5','operator-actions-r5'];
    const [enrolled,actions]=names.map(name=>path.join(root,name));
    function sameIdentity(first,second){
        const [device,inode,birth]=first.split(':');
        const [otherDevice,otherInode,otherBirth]=second.split(':');
        const x=BigInt(device),y=BigInt(otherDevice);
        const lo=x<y?x:y,hi=x<y?y:x;
        return (lo===hi||lo===(hi&0xffffffffn))&&inode===otherInode&&birth===otherBirth;
    }
    need(exact(expected,names)&&names.every(name=>{
        const row=expected[name];
        if(!exact(row,['node','python'])||!Object.values(row).every(value=>
            typeof value==='string'&&/^\d+:\d+:\d+$/.test(value)))return false;
        return sameIdentity(row.node,row.python);
    }),'DECAM_OPERATOR_ENTRY_CUSTODY_RECEIPT');
    for(const dir of [enrolled,actions]){
        need(fs.existsSync(dir)&&samePath(fs.realpathSync.native(dir),dir),'DECAM_OPERATOR_ENTRY_CUSTODY');
    }
    const enrolledId=directoryIdentity(enrolled),actionsId=directoryIdentity(actions);
    need(sameIdentity(enrolledId,expected[names[0]].node)&&sameIdentity(actionsId,expected[names[1]].node)&&
         enrolledId!==actionsId&&enrolledId.split(':')[0]===actionsId.split(':')[0],
         'DECAM_OPERATOR_ENTRY_CUSTODY');
    return {claimStore:bindClaimStore(enrolled,enrolledId),usage:{enrolled,actions,
        enrolled_id:expected[names[0]].python.split(':'),actions_id:expected[names[1]].python.split(':')}};
}

function checkedPhase(ticket,row,status){
    need(row?.status===status&&['pid','hwnd','session','creationFiletime'].every(key=>row[key]===ticket[key]),
         'DECAM_OPERATOR_ENTRY_WINDOW_IDENTITY');
    if(status==='EXIT'){
        need(row.originalHandleVerified===true&&row.windowGone===true&&row.exitCode===0&&
             /^[0-9]+$/.test(row.exitFiletime)&&BigInt(row.exitFiletime)>BigInt(row.creationFiletime),
             'DECAM_OPERATOR_ENTRY_WINDOW_EXIT');
    }
    return row;
}

function nativeAdapters(chain,subjectFile){
    const reader=require(member(READER+'/raccordo.cjs','9827fc45b3a3150220b0d9612d8e9bf8d49a0698cc92e5f2c94d59df4e6735c3'));
    const {attach}=require(pinned('O:/BKL046-MARS-roundtrip-ingresso-FITS-v2/canale.cjs',
        '8e096e0b80f9036657efc24199461fd454fc2959abd439919e5fbaeddc21c412'));
    const {observeClose}=require(member('BKL046-MARS-DECam-Terminale-Differenziale-20261209/osserva.cjs',
        'c8e952a3313affabb0fdcf5db05f41e2cf60efcc4eab9c6d89824aff86f21fba'));
    const probe=member('BKL046-MARS-DECam-chiusura-custodita-20261203/finestra-prova.py',
        '4b9b7a63b911c54d14f673bfb28849bd1aeebbb393984d2c3e2f3d71a0dbeca2');
    const bootstrap=member(PARENT+'/bootstrap.py','891b52a77d6a87f144d7b9e4469c2d036e3d64fd6d1f6831183883081261acb6');
    member(PARENT+'/pacchetto.py','6506aef8e72bece0db4fa8ed6e3af74bac35a94fddc600690b896acf23ce247e');
    const exit=member('BKL046-MARS-DECam-Chiusura-Firmata-R4-20261209/uscita.py',
        '7eb3d088441d7136bf8771ddfa1a9845a5b5976b2ae397454319378d646a62d9');
    const random=()=>randomBytes(16).toString('hex');
    const watchers=new Set();
    return {options:{
        chain,reader:reader.installedReader({python:path.normalize(PYTHON),expectedFiles:FILES,
            request:'r5-decam-'+random(),nonce:random(),reviewedUi:{slot:221},
            invocations:Object.fromEntries(['original','gradientOnly','gradientAndSources'].map(key=>[key,random()]))}),
        spawnParent(){
            pinned(subjectFile,chain.subjectSha256);
            const child=spawn(PYTHON,[...PY_ARGS,bootstrap,'run',subjectFile,chain.subjectSha256],
                {windowsHide:true,stdio:['pipe','pipe','pipe','pipe']});
            child.stderr.resume();
            return child;
        },
        attachWire:attach,
        observeWindow({scope,verifiedStart,verifyOriginal,live}){
            return observeClose({root:OUT,scope,verifiedStart:{...scope,bindingSha256:verifiedStart.bindingSha256,
                startPermitConsumed:true},verifyOriginal,leaseStillLive:live,captureImageSha256:chain.installedPixInsightSha256});
        },
        verifyWin32:ticket=>spawnSync(PYTHON,[...PY_ARGS,probe,JSON.stringify(ticket)],
            {timeout:5000,windowsHide:true,stdio:'ignore'}).status===0,
        async armExit(ticket){
            const watch=spawn(PYTHON,[...PY_ARGS,exit],{windowsHide:true,stdio:['pipe','pipe','ignore']});
            watchers.add(watch);
            const closed=once(watch,'close');
            closed.catch(()=>{});
            watch.stdin.on('error',()=>{});
            const lines=createInterface({input:watch.stdout,crlfDelay:Infinity});
            const rows=lines[Symbol.asyncIterator]();
            watch.stdin.end(JSON.stringify(ticket)+'\n');
            async function take(status){
                const row=await rows.next();
                need(!row.done&&Buffer.byteLength(row.value)<=4096,'DECAM_OPERATOR_ENTRY_EXIT_FRAME');
                return checkedPhase(ticket,JSON.parse(row.value),status);
            }
            await take('HELD');
            return async()=>{
                const terminal=await take('EXIT');
                const [code,signal]=await closed;
                need(code===0&&signal===null,'DECAM_OPERATOR_ENTRY_EXIT_WITNESS');
                watchers.delete(watch);
                lines.close();
                return terminal;
            };
        },
    },close(){for(const watch of watchers)if(watch.exitCode===null&&watch.signalCode===null)watch.kill();}};
}

async function main(raw,signal){
    pinned(NODE,'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484');
    need(samePath(process.execPath,NODE)&&process.env.COMPUTERNAME?.toUpperCase()==='DSG-SHARED',
         'DECAM_OPERATOR_ENTRY_CONTEXT');
    const {chain,composition,release}=material(raw);
    Object.assign(chain,installedPins());
    const session=require(member(COMPOSITION+'/sessione-completa.cjs',
        '514b602833e4cd1f64b79234f918faf0b62b8fec50b401bf12a85764b47f05fe'));
    const {userSid}=session.localIdentity(path.normalize(PYTHON));
    need(userSid===USER&&!signal?.aborted,'DECAM_OPERATOR_ENTRY_CONTEXT');
    const journal=path.join('C:/ProgramData/DSG-DECam-V4','installation-composition-r5','06-installed-inactive.json');
    need(fs.existsSync(journal),'DECAM_OPERATOR_ENTRY_INSTALLATION');
    const journalInfo=fs.lstatSync(journal);
    need(journalInfo.isFile()&&!journalInfo.isSymbolicLink()&&journalInfo.nlink===1&&
        journalInfo.size>0&&journalInfo.size<=4096&&samePath(fs.realpathSync.native(journal),journal),
        'DECAM_OPERATOR_ENTRY_INSTALLATION');
    const installed=JSON.parse(fs.readFileSync(journal,'utf8'));
    need(installed.archiveSha256===INSTALL_ARCHIVE&&installed.servicesStarted===false&&
         installed.readback?.policyLinkedToIssuanceIdentity===true,'DECAM_OPERATOR_ENTRY_INSTALLATION');
    const verifier=require(pinned(path.join(__dirname,'verifica-rilascio.cjs'),
        '3177156a5310650f08caa6f4ce2045b82522df715fac90201ca2fbcfc88b0780'));
    const approved=verifier.verifyRelease({chain,composition,release});
    need(approved.manifestSha256===installed.approval?.manifestSha256&&
        approved.compositionSubjectSha256===installed.approval?.compositionSubjectSha256&&
        approved.recheck()&&!signal?.aborted,'DECAM_OPERATOR_ENTRY_RELEASE_SCOPE');
    const {claimStore,usage}=storage(installed.readback.custodyIdentities);
    const directory=fs.mkdtempSync(path.join(OUT,'launcher-subject-'));
    const subjectFile=path.join(directory,'subject.json');
    let adapter;
    try{
        fs.writeFileSync(subjectFile,chain.subjectRaw,{flag:'wx'});
        adapter=nativeAdapters(chain,subjectFile);
        const run=session.productionRunner(composition);
        return await run({...adapter.options,chain:{...chain,claimStore}},{usage,operatorSid:userSid,signal});
    }finally{
        adapter?.close();
        if(fs.existsSync(subjectFile))fs.unlinkSync(subjectFile);
        fs.rmdirSync(directory);
    }
}

function input(){
    const data=Buffer.alloc(393217);
    let offset=0;
    while(offset<data.length){
        const count=fs.readSync(0,data,offset,data.length-offset,null);
        if(!count)break;
        offset+=count;
    }
    return data.subarray(0,offset);
}

if(require.main===module){
    const runtime=new AbortController();
    process.once('SIGINT',()=>runtime.abort());
    main(input(),runtime.signal).then(result=>console.log(JSON.stringify(result))).catch(error=>{
        console.error(/^DECAM_[A-Z0-9_]+$/.test(error.message)?error.message:'DECAM_OPERATOR_ENTRY_FAILED');
        process.exitCode=13;
    });
}
module.exports={material,installedPins,checkedPhase,storage,nativeAdapters,main};
