'use strict';
const {sendAuthorityToOriginal}=require('./handoff.cjs');

const fields=['operation','reservation','guardianPid','activeSha256','originalSha256'];
function same(a,b){
    return fields.every(key=>a[key]===b[key]);
}

function makeOriginalAuthorityChannel({operation,readGrant,authorityBytes}) {
    if(!/^[a-f0-9]{32}$/.test(operation)||typeof readGrant!=='function')
        throw Error('F06_BOUND_AUTHORITY_CONFIG');
    const material={};
    for(const key of ['trust','arb','rq','owner','verifier']){
        const value=authorityBytes?.[key];
        if(!Buffer.isBuffer(value)||value.length===0||value.length>65536)
            throw Error('F06_BOUND_AUTHORITY_BYTES:'+key);
        material[key]=Buffer.from(value);
    }
    let consumed=false, grant=null, original=null;
    function snapshot(context,lease) {
        const child=lease?.child;
        if(!child || context.child!==child || context.transport?.child!==child ||
           lease.identity?.status!=='ORIGINAL_BOUND'||lease.identity.pid!==child.pid||
           lease.identity.callerPid!==process.pid)
            throw Error('F06_BOUND_AUTHORITY_ORIGINAL');
        const live=readGrant(context,lease);
        if(live?.operation!==operation||live.reservation!==context.coordinationRecord?.reservation||
           !Number.isSafeInteger(live.guardianPid)||live.guardianPid<=0||
           ![live.activeSha256,live.originalSha256].every(x=>/^[a-f0-9]{64}$/.test(x)))
            throw Error('F06_BOUND_AUTHORITY_SCOPE');
        return Object.freeze(Object.fromEntries(fields.map(key=>[key,live[key]])));
    }
    function assertBound(context,lease){
        if(!grant||lease!==original||!same(grant,snapshot(context,lease)))
            throw Error('F06_BOUND_AUTHORITY_DRIFT');
        return grant;
    }
    async function deliver(context,lease){
        if(consumed)throw Error('F06_BOUND_AUTHORITY_ALREADY_USED');
        consumed=true;
        const before=snapshot(context,lease);
        await sendAuthorityToOriginal(lease,before,material);
        if(!same(before,snapshot(context,lease)))throw Error('F06_BOUND_AUTHORITY_DRIFT_DURING_DELIVERY');
        original=lease;
        grant=before;
        return assertBound(context,lease);
    }
    return Object.freeze({deliver,assertBound});
}

module.exports={makeOriginalAuthorityChannel};

