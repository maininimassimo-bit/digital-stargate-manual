'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');

const authorityPath=path.join(path.dirname(__dirname),'BKL046-MARS-PJSR-autorita-terminale-v378','autorita.cjs');
const source=fs.readFileSync(authorityPath);
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
if(hash(source)!=='433977a098e0e73ac41360d2e5a51652396c3c20698c2faba59d585208676502')
    throw Error('PJSR_BROKER_AUTHORITY_PIN');
const bundled=new Module(authorityPath,module);
bundled.filename=authorityPath;
bundled._compile(source.toString('utf8'),authorityPath);
const {openAuthority,operation,canonical}=bundled.exports;
const bytes=value=>Buffer.from(canonical(value));
const hex32=/^[a-f0-9]{32}$/;
const hex64=/^[a-f0-9]{64}$/;
const markerIdentity=/^\d+:\d+:\d+$/;
const keys=['operation','sessionNonce','enrollmentSha256','operatorGrantSha256','subjectSha256'];
const schema='BKL046_MARS_PJSR_CLAIM_RECEIPT_V2';

function need(ok,error){if(!ok)throw Error(error);}
function fields(value,names,reason){
    need(value!==null&&typeof value==='object'&&!Array.isArray(value)&&
         Object.keys(value).sort().join(',')===[...names].sort().join(','),reason);
}
function proofScope(row){
    fields(row,keys,'PJSR_BROKER_CLAIM_FIELDS');
    need(row.operation===operation&&hex32.test(row.sessionNonce)&&
         keys.slice(2).every(name=>hex64.test(row[name])),'PJSR_BROKER_CLAIM_SCOPE');
    return {...row};
}
function decode(raw){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=4096,'PJSR_BROKER_ENVELOPE');
    const object=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(bytes(object).equals(raw),'PJSR_BROKER_NONCANONICAL');
    return object;
}
function brokerPublic(key){
    return key.export({type:'spki',format:'der'});
}

function makeBroker({authorityConfig,readLease,consumeMarker,privateKey,brokerPublicSha256}){
    need(privateKey?.type==='private'&&privateKey.asymmetricKeyType==='ed25519'&&
         typeof readLease==='function'&&typeof consumeMarker==='function','PJSR_BROKER_CONFIGURATION');
    const publicDer=brokerPublic(crypto.createPublicKey(privateKey));
    need(hash(publicDer)===brokerPublicSha256,'PJSR_BROKER_KEY_PIN');
    const trust=JSON.parse(authorityConfig.trustRaw);
    need(['arb','rq','deployment','operator'].every(role=>trust[role]!==publicDer.toString('base64')),
         'PJSR_BROKER_ROLE_COLLISION');
    return function consumeAcquire({request,permitRaw,challenge}){
        need(request?.action==='ACQUIRE'&&typeof challenge==='string'&&hex32.test(challenge),
             'PJSR_BROKER_REQUEST');
        let used=null;
        const state=openAuthority({...authorityConfig,readLease,readTerminal:()=>null,verifyExit:()=>false,claimStore:{
            claim(scope){
                const bound=proofScope(scope);
                const marker=consumeMarker(bound.sessionNonce);
                need(marker?.sessionNonce===bound.sessionNonce&&markerIdentity.test(marker.markerIdentity),
                     'PJSR_BROKER_MARKER');
                used={...bound,markerIdentity:marker.markerIdentity};
                return {recordSha256:hash(bytes(used)),sessionNonce:bound.sessionNonce};
            }
        }});
        const permit=state.consume(request,permitRaw);
        const issuedAtMs=Date.now();
        const expiresAtMs=Math.min(permit.expiresUtcMs,issuedAtMs+15000);
        need(used!==null&&issuedAtMs<expiresAtMs,'PJSR_BROKER_RECEIPT_EXPIRED');
        const body={schema,action:'ACQUIRE_CONSUMED',...used,challenge,issuedAtMs,expiresAtMs};
        const signature=crypto.sign(null,bytes(body),privateKey).toString('base64');
        return bytes({body,signature});
    };
}

function claimFromReceipt({receiptRaw,publicDer,brokerPublicSha256,challenge}){
    need(Buffer.isBuffer(publicDer)&&hash(publicDer)===brokerPublicSha256&&
         typeof challenge==='string'&&hex32.test(challenge),'PJSR_BROKER_RECEIPT_CONFIGURATION');
    const key=crypto.createPublicKey({key:publicDer,type:'spki',format:'der'});
    need(key.asymmetricKeyType==='ed25519'&&brokerPublic(key).equals(publicDer),'PJSR_BROKER_RECEIPT_KEY');
    const envelope=decode(Buffer.from(receiptRaw));
    fields(envelope,['body','signature'],'PJSR_BROKER_RECEIPT_FIELDS');
    const {body,signature}=envelope;
    fields(body,['schema','action',...keys,'markerIdentity','challenge','issuedAtMs','expiresAtMs'],
           'PJSR_BROKER_RECEIPT_FIELDS');
    need(typeof signature==='string','PJSR_BROKER_RECEIPT_SIGNATURE');
    const sig=Buffer.from(signature,'base64');
    need(sig.length===64&&sig.toString('base64')===signature&&crypto.verify(null,bytes(body),key,sig),
         'PJSR_BROKER_RECEIPT_SIGNATURE');
    need(body.schema===schema&&body.action==='ACQUIRE_CONSUMED'&&body.challenge===challenge&&
         typeof body.markerIdentity==='string'&&markerIdentity.test(body.markerIdentity),'PJSR_BROKER_RECEIPT_SCOPE');
    let consumed=false;
    const recordSha256=hash(bytes(body));
    function inspect(scope){
        const expected=proofScope(scope);
        need(keys.every(name=>expected[name]===body[name]),'PJSR_BROKER_RECEIPT_SCOPE');
        const now=Date.now();
        need(Number.isSafeInteger(body.issuedAtMs)&&Number.isSafeInteger(body.expiresAtMs)&&
             0<body.issuedAtMs&&body.issuedAtMs<=now&&now<body.expiresAtMs&&body.expiresAtMs-body.issuedAtMs<=15000,
             'PJSR_BROKER_RECEIPT_EXPIRED');
        return Object.freeze({sessionNonce:expected.sessionNonce,recordSha256});
    }
    return Object.freeze({inspect,claim(scope){
        need(!consumed,'PJSR_BROKER_RECEIPT_ALREADY_USED');
        consumed=true;
        return inspect(scope);
    }});
}

function bindRemoteClaim({exchange,publicDer,brokerPublicSha256,enrollmentSha256,subjectSha256}) {
    need(typeof exchange==='function'&&Buffer.isBuffer(publicDer)&&hash(publicDer)===brokerPublicSha256&&
         hex64.test(enrollmentSha256)&&hex64.test(subjectSha256),
         'PJSR_BROKER_CLIENT_CONFIGURATION');
    const key=Buffer.from(publicDer);
    let begun=false,receipt=null;
    return Object.freeze({
        async prepare(request,permitRaw){
            need(!begun&&request?.action==='ACQUIRE'&&Buffer.isBuffer(permitRaw),'PJSR_BROKER_CLIENT_FENCED');
            begun=true;
            const challenge=crypto.randomBytes(16).toString('hex');
            const packet=bytes({challenge,operatorPid:process.pid,permit:permitRaw.toString('base64'),request});
            let candidate=null;
            await exchange(packet,receiptRaw=>{
                need(candidate===null&&Buffer.isBuffer(receiptRaw),'PJSR_BROKER_CLIENT_NO_RECEIPT');
                candidate=claimFromReceipt({receiptRaw,publicDer:key,brokerPublicSha256,challenge});
                candidate.inspect({operation:request.operation,sessionNonce:request.nonce,enrollmentSha256,
                    operatorGrantSha256:hash(permitRaw),subjectSha256});
                return true;
            });
            need(candidate!==null,'PJSR_BROKER_CLIENT_NO_RECEIPT');
            receipt=candidate;
        },
        claim(scope){
            need(receipt!==null,'PJSR_BROKER_CLIENT_UNCONFIRMED');
            return receipt.claim(scope);
        }
    });
}

module.exports={makeBroker,claimFromReceipt,bindRemoteClaim};
