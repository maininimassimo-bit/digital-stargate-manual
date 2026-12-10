'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const location=path.resolve(__dirname,'../BKL046-MARS-DECam-Pacchetto-SCM-R5-Scadenze-20261210');
const installationPin='3a48755453cb0d939bd313646219ebfd9e3f2ca9897c018693824fb448a904ce';
const sha=raw=>createHash('sha256').update(raw).digest('hex');
const hash=/^[a-f0-9]{64}$/;
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const entry='C:/ProgramData/DSG-DECam-V4/operativo-r5/dispatcher.py';

function need(ok,reason){if(!ok)throw Error(reason);}

function installedCandidate(){
    const inventory=fs.readFileSync(path.join(location,'manifest-installazione.json'));
    need(sha(inventory)===installationPin,'DECAM_SCM_SESSION_INSTALLATION_PIN');
    const files=new Map(JSON.parse(inventory).files.map(row=>[row.file,row.sha256]));
    for(const [name,expected] of files)
        need(sha(fs.readFileSync(path.join(location,name)))===expected,'DECAM_SCM_SESSION_INSTALLATION_FILE');
    const bridge=path.resolve(__dirname,'../BKL046-MARS-DECam-Launcher-SCM-V4-20261210/avvio-scm.cjs');
    need(sha(fs.readFileSync(bridge))==='94b6fe72715e596b39ff51d5f901084b4f9a1bdec8220c9d61824890e4fc507e','DECAM_SCM_SESSION_BRIDGE_PIN');
    const {prepare,transport,sessionManifestSha256}=require(bridge).installedCandidate();
    return {prepare,transport,
        dispatcherSha256:files.get('dispatcher.py'),sessionManifestSha256};
}

function imagePathSha256(job,handoff){
    need(hash.test(job)&&hash.test(handoff),'DECAM_SCM_SESSION_JOB_SCOPE');
    const windows=value=>value.replaceAll('/','\\');
    return sha(Buffer.from('"' + windows(python) + '" -I -S -B "' + windows(entry) + '" ' + job + ' ' + handoff));
}

// Dependencies deliver an authenticated one-shot SCM result and an already qualified observer.
function compose(candidate,{chain,parent,bound,access,acknowledgement,usage,scope,claim,readLease,live,
                            parkObserver,dispatch,operatorSid,preparationTimeoutMs=70000}){
    need([parkObserver,dispatch,readLease,live].every(call=>typeof call==='function'),'DECAM_SCM_SESSION_CONFIG');
    const abort=new AbortController();
    need(Number.isSafeInteger(preparationTimeoutMs)&&preparationTimeoutMs>0&&preparationTimeoutMs<=70000,
        'DECAM_CHANNEL_SCM_PREPARATION_CONFIG');
    let transport,observer,preparation,issue,timer,deadline,phase=0,pending=false,fenced=false,readyToSign=false;
    const closed=new WeakSet();
    const lease=()=>{
        need(!abort.signal.aborted&&live()===true,'DECAM_SCM_SESSION_LIVE');
        const row=readLease();
        need(['operation','reservation','session','originalParentPid'].every(key=>row[key]===scope[key])&&
            ['activeSha256','originalSha256','currentSha256','r4ManifestSha256'].every(key=>
                hash.test(row[key])&&row[key]===bound.grant[key]),'DECAM_SCM_SESSION_R4_SCOPE');
    };

    const preparing=()=>{
        need(performance.now()<deadline&&!fenced,'DECAM_CHANNEL_SCM_PREPARATION_DEADLINE');
        lease();
    };

    async function initialize(){
        preparing();
        transport=await candidate.transport.parkTransport({parent,nonce:claim.sessionNonce});
        preparing();
        observer=await parkObserver({parent,scope,claim,signal:abort.signal});
        preparing();
        const handoff=candidate.prepare({bound,access,acknowledgement,bridge:transport.bridge,
            observer:observer.identity,acquisition:claim,usage,operatorSid,descriptorSha256:scope.descriptorSha256});
        const receipt=await dispatch({handoff:Buffer.from(handoff.raw),handoffSha256:handoff.sha256,
            installationSha256:installationPin,dispatcherSha256:candidate.dispatcherSha256,
            sessionManifestSha256:candidate.sessionManifestSha256,signal:abort.signal});
        preparing();
        need(receipt?.handoffSha256===handoff.sha256&&receipt.dispatcherSha256===candidate.dispatcherSha256&&
            Number.isSafeInteger(receipt.pid)&&receipt.pid>0&&receipt.pid<=0xffffffff&&
            receipt.scmImagePathSha256===imagePathSha256(receipt.jobSha256,handoff.sha256),
            'DECAM_SCM_SESSION_DISPATCH_RECEIPT');
        const service=await transport.bindServer({server:receipt.pid,
            scmImagePathSha256:receipt.scmImagePathSha256},abort.signal);
        preparing();
        await observer.bindService(service,receipt,abort.signal);
        preparing();
        issue=candidate.transport.bindSessionSigner(transport,chain)({scope,claim,readLease,live});
        readyToSign=true;
    }

    async function close(){
        abort.abort();
        const tasks=[];
        for(const resource of [transport,observer]){
            if(!resource||closed.has(resource))continue;
            closed.add(resource);
            tasks.push(Promise.resolve().then(()=>resource.close?.()));
        }
        await Promise.allSettled(tasks);
    }

    return Object.freeze({
        prepare(){
            need(!preparation&&!fenced,'DECAM_SCM_SESSION_ALREADY_PREPARED');
            deadline=performance.now()+preparationTimeoutMs;
            const expiry=new Promise((_,reject)=>{timer=setTimeout(()=>{
                reject(Error('DECAM_CHANNEL_SCM_PREPARATION_DEADLINE'));
            },preparationTimeoutMs);});
            const task=initialize();
            task.catch(async()=>{fenced=true;await close();}).catch(()=>{});
            preparation=Promise.race([task,expiry]).finally(()=>clearTimeout(timer));
            preparation.catch(async()=>{fenced=true;await close();}).catch(()=>{});
        },
        async ready(){
            need(preparation,'DECAM_CHANNEL_SCM_PREPARATION_MISSING');
            await preparation;
            lease();
            need(readyToSign&&!fenced,'DECAM_CHANNEL_SCM_PREPARATION_UNVERIFIED');
        },
        async issue(request,signal){
            if(pending||fenced||!readyToSign){fenced=true;abort.abort();throw Error('DECAM_SCM_SESSION_FENCED');}
            pending=true;
            const cancelled=()=>abort.abort();
            signal?.addEventListener('abort',cancelled,{once:true});
            try{
                if(signal?.aborted)cancelled();
                lease();
                need(request.action===['START_NATIVE','CLOSE_NATURAL'][phase],'DECAM_SCM_SESSION_ACTION');
                const packet=await issue(request,abort.signal);
                lease();
                phase++;
                return packet;
            }catch(error){
                fenced=true;
                abort.abort();
                throw error;
            }finally{
                pending=false;
                signal?.removeEventListener('abort',cancelled);
            }
        },
        close,
    });
}

const makeScmSession=options=>compose(installedCandidate(),options);
module.exports={makeScmSession,imagePathSha256,compose,installedCandidate};
