'use strict';

const crypto=require('node:crypto');
const hex=/^[0-9a-f]{64}$/;
const operationFormat=/^[0-9a-f]{32}$/;
const uuid=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const roles=['arbPublic','rqPublic','ownerPublic','supervisorPublic'];
const scope='DSG_BKL051_F06_COMPLETE_VM_LAUNCHER';
const actions=['ACQUIRE','PREPARE','START','CLOSE_NATURAL','RELEASE'];
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function canonical(value) {
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value!==null&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function decode(raw) {
    if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>65536)throw Error('F06_AUTHORITY_BYTES');
    const text=raw.toString('utf8');
    const record=JSON.parse(text);
    // Canonical input also rejects duplicate keys, invisible suffixes and
    // invalid UTF-8 before any field or signature is accepted.
    if(!Buffer.from(canonical(record),'utf8').equals(raw))throw Error('F06_AUTHORITY_CANONICAL');
    return record;
}

function fields(record,names) {
    if(!record||typeof record!=='object'||Array.isArray(record)||
       Object.keys(record).sort().join(',')!==[...names].sort().join(','))
        throw Error('F06_AUTHORITY_FIELDS');
}

function key(encoded) {
    const value=crypto.createPublicKey({key:Buffer.from(encoded,'base64'),type:'spki',format:'der'});
    if(value.asymmetricKeyType!=='ed25519'||
       value.export({type:'spki',format:'der'}).toString('base64')!==encoded)
        throw Error('F06_AUTHORITY_PUBLIC_KEY');
    return value;
}

function signed(raw,identity) {
    const packet=decode(raw);
    fields(packet,['body','signature']);
    const sig=Buffer.from(packet.signature,'base64');
    if(sig.length!==64||sig.toString('base64')!==packet.signature||
       !crypto.verify(null,Buffer.from(canonical(packet.body)),identity,sig))
        throw Error('F06_AUTHORITY_SIGNATURE');
    return packet.body;
}

function readTrust(trustRaw,trustSha256) {
    if(!hex.test(trustSha256)) throw Error('F06_AUTHORITY_TRUST_PIN');
    const trust=decode(trustRaw);
    if(sha(trustRaw)!==trustSha256)throw Error('F06_AUTHORITY_TRUST_PIN');
    fields(trust,['protocol',...roles]);
    if(trust.protocol!=='DSG_BKL051_F06_TRUST_V2'||new Set(roles.map(role=>trust[role])).size!==roles.length)
        throw Error('F06_AUTHORITY_TRUST_ROLES');
    for (const role of roles) key(trust[role]);
    return Object.freeze(trust);
}

function readGrant({trustRaw,trustSha256,arbRaw,rqRaw,ownerRaw,
                                subjectSha256,operation,planSha256,approvalSha256}) {
    if(![trustSha256,subjectSha256,planSha256,approvalSha256].every(value=>hex.test(value))||
       !operationFormat.test(operation))
        throw Error('F06_AUTHORITY_CONFIGURATION');
    const trust=readTrust(trustRaw,trustSha256);

    const arb=signed(arbRaw,key(trust.arbPublic));
    const rq=signed(rqRaw,key(trust.rqPublic));
    const reviewFields=['protocol','scope','role','operation','subjectSha256','decision'];
    fields(arb,reviewFields);
    fields(rq,[...reviewFields,'arbSha256']);
    for(const [role,review] of [['ARB',arb],['RQ',rq]]) {
        if(review.protocol!=='DSG_BKL051_F06_REVIEW_V1'||review.scope!==scope||
           review.role!==role||review.decision!=='APPROVED'||review.operation!==operation||
           review.subjectSha256!==subjectSha256)
            throw Error('F06_AUTHORITY_REVIEW_SCOPE:'+role);
    }
    const arbSha256=sha(arbRaw),rqSha256=sha(rqRaw);
    if(rq.arbSha256!==arbSha256)throw Error('F06_AUTHORITY_RQ_ARB_LINK');

    const owner=signed(ownerRaw,key(trust.ownerPublic));
    fields(owner,['protocol','scope','operation','subjectSha256','arbSha256','rqSha256',
                  'planSha256','approvalSha256','actions','notBeforeMs','expiresAtMs','maxStarts']);
    if(owner.protocol!=='DSG_BKL051_F06_OWNER_GRANT_V1'||owner.scope!==scope||
       owner.operation!==operation||owner.subjectSha256!==subjectSha256||
       owner.arbSha256!==arbSha256||owner.rqSha256!==rqSha256||
       owner.planSha256!==planSha256||owner.approvalSha256!==approvalSha256||
       canonical(owner.actions)!==canonical(actions)||owner.maxStarts!==1||
       !Number.isSafeInteger(owner.notBeforeMs)||!Number.isSafeInteger(owner.expiresAtMs)||
       owner.expiresAtMs<=owner.notBeforeMs)
        throw Error('F06_AUTHORITY_OWNER_SCOPE');
    return Object.freeze(owner);
}

function makeAuthorityVerifier(options) {
    const {operation,planSha256,approvalSha256,readLiveReservation}=options;
    if(typeof readLiveReservation!=='function')throw Error('F06_AUTHORITY_CONFIGURATION');
    const owner=readGrant(options);
    let position=0, firstReservation=null;
    return function verifyAuthority(request) {
        fields(request,['action','operation','reservation','planSha256','approvalSha256']);
        if(request.action!==actions[position]||request.operation!==operation||
           request.planSha256!==planSha256||request.approvalSha256!==approvalSha256)
            throw Error('F06_AUTHORITY_ACTION_SCOPE');
        const now=Date.now();
        if(now<owner.notBeforeMs||now>=owner.expiresAtMs)throw Error('F06_AUTHORITY_TIME');
        if(position===0) {
            if(request.reservation!==null)throw Error('F06_AUTHORITY_ACQUIRE_ALREADY_BOUND');
        } else {
            const live=readLiveReservation();
            if(!live||live.operation!==operation||!uuid.test(request.reservation)||
               live.reservation!==request.reservation||
               (firstReservation!==null&&firstReservation!==request.reservation))
                throw Error('F06_AUTHORITY_RESERVATION');
            firstReservation=request.reservation;
        }
        position+=1;
        return Object.freeze({...request,authorized:true,expiresAtMs:owner.expiresAtMs});
    };
}
function makeGuardianReleaseVerifier(options) {
    const {operation,subjectSha256,ownerRaw,readGuardianBinding,readConsumedGrant}=options;
    if(typeof readGuardianBinding!=='function'||typeof readConsumedGrant!=='function')
        throw Error('F06_GUARDIAN_AUTHORITY_CONFIGURATION');
    const owner=readGrant(options);
    const grant=sha(ownerRaw);
    return function verifyRelease(request) {
        fields(request,['operation','reservation','grantSha256']);
        if(request.operation!==operation||!uuid.test(request.reservation)||request.grantSha256!==grant)
            throw Error('F06_GUARDIAN_RELEASE_SCOPE');
        const live=readGuardianBinding();
        fields(live,['operation','reservation','original','coordinatorPid']);
        const original=live.original;
        fields(original,['pid','callerPid','creationFiletime']);
        if(live.operation!==operation||live.reservation!==request.reservation||
           ![live.coordinatorPid,original.pid,original.callerPid].every(pid=>Number.isSafeInteger(pid)&&pid>0)||
           !/^[1-9][0-9]{0,20}$/.test(original.creationFiletime))
            throw Error('F06_GUARDIAN_LIVE_BINDING');
        const consumed=readConsumedGrant(grant);
        fields(consumed,['grant','subjectSha256','operation','reservation','original','coordinatorPid']);
        if(consumed.grant!==grant||consumed.subjectSha256!==subjectSha256||
           consumed.operation!==live.operation||consumed.reservation!==live.reservation||
           consumed.coordinatorPid!==live.coordinatorPid||canonical(consumed.original)!==canonical(original))
            throw Error('F06_GUARDIAN_CONSUMED_GRANT');
        const now=Date.now();
        if(now<owner.notBeforeMs||now>=owner.expiresAtMs)throw Error('F06_AUTHORITY_TIME');
        return owner.expiresAtMs;
    };
}
module.exports={makeAuthorityVerifier,makeGuardianReleaseVerifier,readTrust,signed,key};
