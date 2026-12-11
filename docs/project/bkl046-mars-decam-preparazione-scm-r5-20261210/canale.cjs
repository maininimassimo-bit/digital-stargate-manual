'use strict';

const crypto=require('node:crypto');
const PROTOCOL='DSG_DECAM_ORION_PARENT_AUTHORITY_V1';
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const SHA=/^[a-f0-9]{64}$/;
const LIMIT=8192;

function canonical(value){
    if(Array.isArray(value)) return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object') return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function requestSignature(signer,body,milliseconds){
    const controller=new AbortController();
    let timer;
    const timeout=new Promise((_,reject)=>{
        timer=setTimeout(()=>{
            controller.abort();
            reject(Error('DECAM_CHANNEL_SIGNER_DEADLINE'));
        },milliseconds);
    });
    const requested=Promise.resolve().then(()=>signer(Object.freeze({...body}),controller.signal));
    return Promise.race([requested,timeout]).finally(()=>clearTimeout(timer));
}

function makeController({scope,guard,authority,issueStartPacket,issueClosePacket,reviewedUi,descriptorSha256,
                         recordOutcome,signerDeadlineMs=8000,prepareReview=async()=>{}}){
    if(typeof prepareReview!=='function') throw Error('DECAM_CHANNEL_CONFIGURATION');
    const expected=Object.freeze({...scope});
    const profile=JSON.parse(canonical(reviewedUi));
    if(expected.operation!==OPERATION||!SHA.test(descriptorSha256)||profile.slot!==221||
       !Number.isSafeInteger(signerDeadlineMs)||signerDeadlineMs<1||signerDeadlineMs>30000)
        throw Error('DECAM_CHANNEL_CONFIGURATION');
    let seq=0,phase='BOUND',failed=false,pending=false;
    const live=()=>{
        if(guard(expected)!==true) throw Error('DECAM_CHANNEL_PARENT_DRIFT');
    };
    return async function answer(bytes){
        if(failed||pending){failed=true;throw Error('DECAM_CHANNEL_FENCED');}
        pending=true;
        let header;
        try{
            if(!Buffer.isBuffer(bytes)||bytes.length<1||bytes.length>=LIMIT) throw Error('DECAM_CHANNEL_LIMIT');
            const message=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
            if(!Buffer.from(canonical(message)).equals(bytes)||Object.keys(message).sort().join(',')!==
               'body,protocol,reservation,sequence,verb'||message.protocol!==PROTOCOL||
               message.sequence!==seq+1||message.reservation!==expected.reservation)
                throw Error('DECAM_CHANNEL_CORRELATION');
            const {sequence,verb,body}=message;
            seq=sequence;
            header={protocol:PROTOCOL,sequence,verb,requestSha256:crypto.createHash('sha256').update(bytes).digest('hex')};
            live();
            let result;
            if(verb==='REVIEW'&&phase==='BOUND'&&canonical(body)===canonical({descriptorSha256,profile})){
                await prepareReview();
                if(failed) throw Error('DECAM_CHANNEL_FENCED');
                live();
                result=true;
                phase='REVIEWED';
            }else if(verb==='ISSUE_START'&&phase==='REVIEWED'&&body?.reservation===expected.reservation){
                const packet=await requestSignature(issueStartPacket,body,signerDeadlineMs);
                if(failed) throw Error('DECAM_CHANNEL_FENCED');
                live();
                result=authority.start(body,packet);
                phase='START_ISSUED';
            }else if(verb==='CONSUME_START'&&phase==='START_ISSUED'&&body?.request?.reservation===expected.reservation){
                result=authority.consumeStart(body.permit,body.request);
                phase='RUNNING';
            }else if(verb==='ASSERT_RUNNING'&&phase==='RUNNING'&&body===null){
                result=authority.assertRunning(expected.reservation);
            }else if(verb==='ISSUE_CLOSE'&&phase==='RUNNING'&&body?.reservation===expected.reservation){
                const packet=await requestSignature(issueClosePacket,body,signerDeadlineMs);
                if(failed) throw Error('DECAM_CHANNEL_FENCED');
                live();
                result=authority.close(body,packet);
                phase='CLOSE_ISSUED';
            }else if(verb==='CONSUME_CLOSE'&&phase==='CLOSE_ISSUED'&&body?.request?.reservation===expected.reservation){
                result=authority.consumeClose(body.permit,body.request);
                phase='CLOSE_CONSUMED';
            }else if(verb==='OUTCOME'&&phase==='CLOSE_CONSUMED'&&body?.reservation===expected.reservation){
                const releaseGrant=authority.release(body);
                live();
                if(recordOutcome(Object.freeze({...body}),releaseGrant)!==true)
                    throw Error('DECAM_CHANNEL_UNVERIFIED_OUTCOME');
                result=true;
                phase='RECORDED';
            }else throw Error('DECAM_CHANNEL_ORDER_OR_SCOPE');
            live();
            return {...header,result,error:null};
        }catch(error){
            failed=true;
            if(!header) throw error;
            const reason=typeof error?.message==='string'&&/^(?:DECAM_CHANNEL|MARS_AUTH)_[A-Z0-9_]{1,90}$/.test(error.message)?
                error.message:'DECAM_CHANNEL_FAILED';
            return {...header,result:null,error:reason};
        }finally{
            pending=false;
        }
    };
}

module.exports={makeController};
