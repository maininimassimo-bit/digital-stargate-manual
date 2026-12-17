'use strict';

const {spawn}=require('node:child_process');
const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const SOURCE_PIN='36640fdefc3c979d9d4d3747ea059a3b1e53d4e67086c19cd24d530aad107b53';
const LIMIT=247808;
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
function only(row,field){return row&&typeof row==='object'&&Object.keys(row).length===1&&Object.hasOwn(row,field);}
function decode(value,limit){
    need(typeof value==='string'&&value.length<=Math.ceil(limit/3)*4,'DECAM_ADMIN_NODE_BLOB');
    const raw=Buffer.from(value,'base64');
    need(raw.length>0&&raw.length<=limit&&raw.toString('base64')===value,'DECAM_ADMIN_NODE_BLOB');
    return raw;
}

async function startBridge({parent,nonce,fixture=false,timeoutMs=62000,signal:sessionSignal}){
    need(typeof fixture==='boolean'&&parent?.pid===process.pid&&parent.session>0&&/^[a-f0-9]{32}$/.test(nonce)&&
        Number.isSafeInteger(timeoutMs)&&timeoutMs>0&&timeoutMs<=62000&&(fixture||timeoutMs===62000),
        'DECAM_ADMIN_NODE_CONFIG');
    need(!sessionSignal?.aborted,'DECAM_ADMIN_NODE_CANCELLED');
    const source=path.join(__dirname,'ponte.py');
    need(hash(fs.readFileSync(PYTHON))===PYTHON_PIN&&hash(fs.readFileSync(source))===SOURCE_PIN,'DECAM_ADMIN_NODE_PIN');
    const child=spawn(PYTHON,['-I','-S','-B',source],{windowsHide:true,stdio:['pipe','pipe','ignore']});
    const reader=new TextDecoder('utf-8',{fatal:true});
    let buffer=Buffer.alloc(0),waiting,failure,phase=0,busy=false;
    const stop=()=>fail(Error('DECAM_ADMIN_NODE_CANCELLED'));
    const exited=new Promise(resolve=>child.once('close',(code,exitSignal)=>{
        sessionSignal?.removeEventListener('abort',stop);
        if(code!==0||exitSignal!==null||phase!==4)fail(Error('DECAM_ADMIN_NODE_CHILD'),false);
        resolve({code,signal:exitSignal});
    }));

    function fail(error,terminate=true){
        failure??=error;
        if(waiting){
            const reject=waiting.reject;
            waiting=undefined;
            reject(failure);
        }
        if(terminate&&child.exitCode===null&&child.signalCode===null)child.kill();
    }
    child.on('error',fail);
    child.stdin.on('error',fail);
    child.stdout.on('error',fail);
    sessionSignal?.addEventListener('abort',stop,{once:true});
    if(sessionSignal?.aborted)stop();
    child.stdout.on('data',chunk=>{
        if(failure)return;
        buffer=Buffer.concat([buffer,chunk]);
        const end=buffer.indexOf(10);
        if(buffer.length>LIMIT||end>=0&&end!==buffer.length-1){
            fail(Error('DECAM_ADMIN_NODE_FRAME'));
            return;
        }
        if(end<0)return;
        if(!waiting){
            fail(Error('DECAM_ADMIN_NODE_UNSOLICITED'));
            return;
        }
        try{
            const row=JSON.parse(reader.decode(buffer.subarray(0,end)));
            buffer=Buffer.alloc(0);
            const next=waiting;
            waiting=undefined;
            next.resolve(row);
        }catch(error){fail(error);}
    });

    function write(row){
        if(failure)throw failure;
        const frame=Buffer.from(JSON.stringify(row)+'\n');
        need(frame.length<=LIMIT,'DECAM_ADMIN_NODE_FRAME');
        child.stdin.write(frame,error=>{if(error)fail(error);});
    }

    async function turn(row,signal,timeout=timeoutMs){
        if(failure)throw failure;
        need(!waiting&&!signal?.aborted,'DECAM_ADMIN_NODE_CANCELLED');
        const cancel=()=>fail(Error('DECAM_ADMIN_NODE_CANCELLED'));
        const timer=setTimeout(()=>fail(Error('DECAM_ADMIN_NODE_DEADLINE')),timeout);
        try{
            return await new Promise((resolve,reject)=>{
                waiting={resolve,reject};
                signal?.addEventListener('abort',cancel,{once:true});
                if(signal?.aborted)cancel();
                else try{write(row);}catch(error){fail(error);}
            });
        }finally{
            clearTimeout(timer);
            signal?.removeEventListener('abort',cancel);
        }
    }

    const processTurn=async(expected,next,run)=>{
        if(failure)throw failure;
        if(busy||phase!==expected){fail(Error('DECAM_ADMIN_NODE_ORDER'));throw failure;}
        busy=true;
        try{
            const result=await run();
            phase=next;
            return result;
        }catch(error){fail(error);throw failure;}
        finally{busy=false;}
    };

    let facts;
    try{
        const row=await turn({parent,nonce,fixture},undefined,5000);
        facts=row.ready;
        need(only(row,'ready')&&facts?.pid===child.pid&&facts.session===parent.session,'DECAM_ADMIN_NODE_READY');
    }catch(error){
        fail(error);
        await exited;
        throw failure;
    }

    async function close(){
        if(phase!==4)fail(Error('DECAM_ADMIN_NODE_CLOSED'));
        child.stdin.end();
        const timer=setTimeout(()=>fail(Error('DECAM_ADMIN_NODE_EXIT')),5000);
        try{
            const result=await exited;
            if(failure||result.code!==0||result.signal!==null)throw failure??Error('DECAM_ADMIN_NODE_EXIT');
        }finally{clearTimeout(timer);}
    }

    return Object.freeze({
        facts:Object.freeze({...facts}),
        bind(server){
            return processTurn(0,1,async()=>{
                const result=await turn({server},sessionSignal,5000);
                need(only(result,'bound')&&result.bound===true,'DECAM_ADMIN_NODE_BIND');
            });
        },
        startDeployment({request,requestSha256,policySha256,imagePathSha256,signal}){
            return processTurn(1,2,async()=>{
                need(Buffer.isBuffer(request)&&hash(request)===requestSha256,'DECAM_ADMIN_NODE_DEPLOYMENT_REQUEST');
                const result=await turn({request:{action:'ISSUE_DEPLOYMENT',request:request.toString('base64'),policySha256}},signal);
                const row=JSON.parse(reader.decode(decode(result.packet,180224)));
                need(only(result,'packet')&&row.action==='ISSUE_DEPLOYMENT_RESULT'&&!signal?.aborted,
                    'DECAM_ADMIN_NODE_DEPLOYMENT_REPLY');
                const response=decode(row.response,132096);
                const receipt=row.receipt;
                need(receipt?.requestSha256===requestSha256&&receipt.policySha256===policySha256&&
                    receipt.imagePathSha256===imagePathSha256&&receipt.responseSha256===hash(response)&&
                    receipt.serviceStopped===true&&receipt.exitCode===0,'DECAM_ADMIN_NODE_DEPLOYMENT_RECEIPT');
                write({verified:true});
                return {...receipt,response};
            });
        },
        async startOperator({job,jobSha256,handoff,handoffSha256,signal}){
            const receipt=await processTurn(2,4,async()=>{
                need(Buffer.isBuffer(job)&&Buffer.isBuffer(handoff)&&hash(job)===jobSha256&&hash(handoff)===handoffSha256,
                    'DECAM_ADMIN_NODE_OPERATOR_REQUEST');
                const result=await turn({request:{action:'START_OPERATOR',jobSha256,handoffSha256}},signal);
                const row=JSON.parse(reader.decode(decode(result.packet,180224)));
                need(only(result,'packet')&&row.action==='START_OPERATOR_RESULT'&&!signal?.aborted&&
                     row.receipt?.jobSha256===jobSha256&&row.receipt.handoffSha256===handoffSha256&&
                     row.receipt.serviceStarted===true,'DECAM_ADMIN_NODE_OPERATOR_REPLY');
                const ack=await turn({verified:true},signal,5000);
                need(only(ack,'completed')&&ack.completed===true,'DECAM_ADMIN_NODE_COMPLETION');
                return row.receipt;
            });
            await close();
            return receipt;
        },
        close,
    });
}
module.exports={startBridge};
