'use strict';

const {createHash}=require('node:crypto');
const {spawn}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const {createInterface}=require('node:readline');
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const ENTRY=path.join(__dirname,'avvia.py');
const ENTRY_PIN='6416530336f6e174c035694ebeb54c81bffa2f64e52f7b8dd6a8ca9a699cce5d';
const SHA=/^[a-f0-9]{64}$/;

function need(ok,reason){if(!ok)throw Error(reason);}
const digest=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex');

function waitFor(event,signal){
    return new Promise((resolve,reject)=>{
        const failure=()=>reject(Error('DECAM_PARK_OBSERVER_CANCELLED'));
        const timer=setTimeout(()=>reject(Error('DECAM_PARK_OBSERVER_TIMEOUT')),8000);
        signal?.addEventListener('abort',failure,{once:true});
        if(signal?.aborted)failure();
        event.then(resolve,reject);
        function cleanup(){clearTimeout(timer);signal?.removeEventListener('abort',failure);}
        event.then(cleanup,cleanup);
        timer.unref();
    });
}

async function start({parent,scope,claim,signal,expiresAtMs,observerSid,responder},fixture){
    need(digest(ENTRY)===ENTRY_PIN&&digest(PYTHON)===PYTHON_PIN,'DECAM_PARK_OBSERVER_PIN');
    need(parent?.facts?.pid===process.pid&&typeof responder?.scope==='function'&&
         typeof responder.respond==='function'&&Number.isSafeInteger(expiresAtMs),'DECAM_PARK_OBSERVER_CONFIG');
    const argv=fixture?['-c','import runpy,sys; runpy.run_path(sys.argv[1])["run"](True)',ENTRY]:[ENTRY];
    const child=spawn(PYTHON,['-I','-S','-B',...argv],{windowsHide:true,stdio:['pipe','pipe','ignore']});
    const lines=createInterface({input:child.stdout,crlfDelay:Infinity});
    let binding,done=false,closing=false,acknowledged=0;
    const parked=Promise.withResolvers(),ready=Promise.withResolvers();
    // Attach handlers before the process can terminate.
    parked.promise.catch(()=>{});
    ready.promise.catch(()=>{});
    function end(error){
        parked.reject(error);
        ready.reject(error);
        if(!closing&&child.exitCode===null&&child.signalCode===null)child.kill();
    }
    const exited=new Promise(resolve=>{
        child.once('close',(code,signal)=>{
            if(!done&&!closing)end(Error('DECAM_PARK_OBSERVER_EXIT'));
            resolve({code,signal});
        });
        child.on('error',end);
        child.stdin.on('error',end);
    });
    function write(row){
        const raw=JSON.stringify(row)+'\n';
        need(Buffer.byteLength(raw)<=16384&&!closing,'DECAM_PARK_OBSERVER_FRAME');
        child.stdin.write(raw,error=>{if(error)end(error);});
    }
    async function close(){
        closing=true;
        lines.close();
        signal?.removeEventListener('abort',abort);
        if(!done&&child.exitCode===null&&child.signalCode===null)child.kill();
        await exited;
    }
    const abort=()=>end(Error('DECAM_PARK_OBSERVER_CANCELLED'));
    signal?.addEventListener('abort',abort,{once:true});
    const io=(async()=>{
        for await(const line of lines){
            need(Buffer.byteLength(line)<=16384,'DECAM_PARK_OBSERVER_FRAME');
            const row=JSON.parse(line);
            if(row.status==='PARKED'){
                const id=row.identity;
                need(id?.facts?.pid===child.pid&&id.facts.session===parent.facts.session&&id.imageSha256===PYTHON_PIN,
                    'DECAM_PARK_OBSERVER_IDENTITY');
                parked.resolve(Object.freeze({facts:Object.freeze({...id.facts}),imageSha256:id.imageSha256}));
            }else if(row.status==='READY'){
                need(binding&&row.index===acknowledged,'DECAM_PARK_OBSERVER_ORDER');
                acknowledged++;
                if(row.index===0)ready.resolve(true);
            }else if(row.status==='READ_LOCAL_SCOPE'){
                need(acknowledged>0&&!done,'DECAM_PARK_OBSERVER_ORDER');
                write({localScope:await responder.scope()});
            }else if(row.status==='CHALLENGE'){
                need(acknowledged>0&&!done,'DECAM_PARK_OBSERVER_ORDER');
                const proof=await responder.respond(row.challenge);
                need(Buffer.isBuffer(proof)&&0<proof.length&&proof.length<=4096,'DECAM_PARK_OBSERVER_SIGNATURE');
                write({signed:proof.toString('base64')});
            }else if(row.status==='DONE'){
                need(acknowledged===3&&!done,'DECAM_PARK_OBSERVER_ORDER');
                done=true;
            }else throw Error('DECAM_PARK_OBSERVER_PROTOCOL');
        }
    })();
    io.catch(end);
    try{
        write({parent,scope,nonce:claim.sessionNonce,expiresAtMs,observerSid});
        const identity=await waitFor(parked.promise,signal);
        return Object.freeze({identity,close,exited,
            async bindService(service,receipt,bindSignal){
                need(!binding&&!closing&&service?.facts?.pid===receipt?.pid&&
                    (fixture?receipt.scmImagePathSha256===null:SHA.test(receipt.scmImagePathSha256)),
                    'DECAM_PARK_OBSERVER_BIND');
                binding=true;
                try{
                    write({service,scmImagePathSha256:receipt.scmImagePathSha256});
                    await waitFor(ready.promise,bindSignal);
                }catch(error){end(error);throw error;}
            }
        });
    }catch(error){end(error);await close();throw error;}
}

const parkObserver=options=>start(options,false);
const parkFixtureObserver=options=>start(options,true);
module.exports={parkObserver,parkFixtureObserver};
