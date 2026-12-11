'use strict';

const https=require('node:https');
const {expectedComment}=require('./emettitore.cjs');
const {openRequests,sha,encode}=require('./richieste.cjs');

const OWNER='maininimassimo-bit';
const OWNER_ID=304545711;
const REPO=OWNER+'/digital-stargate-manual';
const API='https://api.github.com/repos/'+REPO;
const PR=659;
const PREFIX='https://github.com/'+REPO+'/pull/'+PR+'#issuecomment-';
const LIMIT=32768;
const TIMEOUT=10000;
const UTC=/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/;

function need(ok,reason){
    if(!ok) throw Error(reason);
}

function boundedId(id){
    need(Number.isSafeInteger(id) && id>0,'R18_GITHUB_COMMENT_ID');
    return id;
}

function readPublicComment(id){
    boundedId(id);
    return new Promise((resolve,reject)=>{
        const req=https.get(API+'/issues/comments/'+id,{
            minVersion:'TLSv1.2',rejectUnauthorized:true,
            headers:{'Accept':'application/vnd.github+json','User-Agent':'DSG-R18-R2-Owner-Readback',
                     'X-GitHub-Api-Version':'2022-11-28'},
        },res=>{
            if(!res.socket?.authorized||res.statusCode!==200 ||
                !/^application\/json\b/i.test(String(res.headers['content-type']||''))){
                res.resume();
                reject(Error('R18_GITHUB_RESPONSE'));
                return;
            }
            const chunks=[];
            let size=0;
            res.on('data',chunk=>{
                size+=chunk.length;
                if(size>LIMIT){
                    req.destroy(Error('R18_GITHUB_RESPONSE_SIZE'));
                    return;
                }
                chunks.push(chunk);
            });
            res.once('error',reject);
            res.once('end',()=>{
                if(size>LIMIT) return;
                try{
                    resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')));
                }catch{
                    reject(Error('R18_GITHUB_JSON'));
                }
            });
        });
        const deadline=setTimeout(()=>req.destroy(Error('R18_GITHUB_DEADLINE')),TIMEOUT);
        req.once('close',()=>clearTimeout(deadline));
        req.once('error',reject);
    });
}

function verifyRecord(id,record,policyRaw,attestedPolicySha256){
    boundedId(id);
    openRequests(policyRaw,attestedPolicySha256);
    need(record?.id===id && record.issue_url===API+'/issues/'+PR &&
        record.url===API+'/issues/comments/'+id && record.html_url===PREFIX+id &&
        record.user?.login===OWNER && record.user?.id===OWNER_ID && record.user?.type==='User' &&
        record.author_association==='OWNER','R18_GITHUB_OWNER_SOURCE');
    need(typeof record.created_at==='string' && typeof record.updated_at==='string' &&
        UTC.test(record.created_at) && UTC.test(record.updated_at) &&
        Number.isFinite(Date.parse(record.created_at)) && Number.isFinite(Date.parse(record.updated_at)) &&
        record.created_at<=record.updated_at,'R18_GITHUB_COMMENT_TIME');
    const body=expectedComment(policyRaw);
    need(typeof record.body==='string' && record.body.length<=4096 &&
        record.body.replace(/\r\n/g,'\n').trim()===body,'R18_GITHUB_OWNER_SCOPE');
    const decision={id,url:PREFIX+id,author:OWNER,association:'OWNER',body};
    const revision=sha(encode({...decision,createdUtc:record.created_at,updatedUtc:record.updated_at}));
    return Object.freeze({decision:Object.freeze(decision),revision});
}

function verifySame(before,after){
    need(before.revision===after.revision && before.decision.id===after.decision.id,
        'R18_GITHUB_ATTESTATION_CHANGED');
    return after;
}

async function readOwnerAttestation(id,policy,attestedPolicySha256){
    return verifyRecord(id,await readPublicComment(id),policy,attestedPolicySha256);
}

module.exports={readOwnerAttestation,readPublicComment,verifyRecord,verifySame};