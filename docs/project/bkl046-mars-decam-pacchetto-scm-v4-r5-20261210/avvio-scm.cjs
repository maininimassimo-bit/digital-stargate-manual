'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const location=__dirname;
const installationPin='3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39';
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
                            parkObserver,dispatch,operatorSid}){
    need([parkObserver,dispatch,readLease,live].every(call=>typeof call==='function'),'DECAM_SCM_SESSION_CONFIG');
    const abort=new AbortController();
    let transport,observer,preparation,issue,phase=0,pending=false,fenced=false;
    const lease=()=>{
        need(!abort.signal.aborted&&live()===true,'DECAM_SCM_SESSION_LIVE');
        const row=readLease();
        need(['operation','reservation','session','originalParentPid'].every(key=>row[key]===scope[key])&&
            ['activeSha256','originalSha256','currentSha256','r4ManifestSha256'].every(key=>
                hash.test(row[key])&&row[key]===bound.grant[key]),'DECAM_SCM_SESSION_R4_SCOPE');
    };

    async function prepare(){
        lease();
        transport=await candidate.transport.parkTransport({parent,nonce:claim.sessionNonce});
        lease();
        observer=await parkObserver({parent,scope,claim,signal:abort.signal});
        lease();
        const handoff=candidate.prepare({bound,access,acknowledgement,bridge:transport.bridge,
            observer:observer.identity,acquisition:claim,usage,operatorSid,descriptorSha256:scope.descriptorSha256});
        const receipt=await dispatch({handoff:Buffer.from(handoff.raw),handoffSha256:handoff.sha256,
            installationSha256:installationPin,dispatcherSha256:candidate.dispatcherSha256,
            sessionManifestSha256:candidate.sessionManifestSha256,signal:abort.signal});
        lease();
        need(receipt?.handoffSha256===handoff.sha256&&receipt.dispatcherSha256===candidate.dispatcherSha256&&
            Number.isSafeInteger(receipt.pid)&&receipt.pid>0&&receipt.pid<=0xffffffff&&
            receipt.scmImagePathSha256===imagePathSha256(receipt.jobSha256,handoff.sha256),
            'DECAM_SCM_SESSION_DISPATCH_RECEIPT');
        const service=await transport.bindServer({server:receipt.pid,
            scmImagePathSha256:receipt.scmImagePathSha256},abort.signal);
        lease();
        await observer.bindService(service,receipt,abort.signal);
        lease();
        issue=candidate.transport.bindSessionSigner(transport,chain)({scope,claim,readLease,live});
    }

    async function close(){
        abort.abort();
        preparation?.catch(()=>{});
        await Promise.allSettled([transport?.close?.(),observer?.close?.()]);
    }

    return Object.freeze({
        prepare(){
            need(!preparation&&!fenced,'DECAM_SCM_SESSION_ALREADY_PREPARED');
            preparation=prepare();
            preparation.catch(async()=>{fenced=true;await close();}).catch(()=>{});
        },
        async issue(request,signal){
            if(pending||fenced||!preparation){fenced=true;abort.abort();throw Error('DECAM_SCM_SESSION_FENCED');}
            pending=true;
            const cancelled=()=>abort.abort();
            signal?.addEventListener('abort',cancelled,{once:true});
            try{
                if(signal?.aborted)cancelled();
                lease();
                need(request.action===['START_NATIVE','CLOSE_NATURAL'][phase],'DECAM_SCM_SESSION_ACTION');
                await preparation;
                lease();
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
