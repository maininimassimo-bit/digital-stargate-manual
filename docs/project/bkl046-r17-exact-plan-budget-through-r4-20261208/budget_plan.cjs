'use strict';

const crypto=require('node:crypto');
const marker='DSG_R4_JOB_BUDGET_V1';
const maxBytes=1048576;

function readReviewedSeconds(raw,{expectedSha256,expectedBytes}){
    if(!Buffer.isBuffer(raw)||!Number.isSafeInteger(expectedBytes)||expectedBytes<1||
       expectedBytes>maxBytes||raw.length!==expectedBytes||typeof expectedSha256!=='string'||
       !/^[a-f0-9]{64}$/.test(expectedSha256)||expectedSha256.length!==64||
       crypto.createHash('sha256').update(raw).digest('hex')!==expectedSha256){
        throw Error('REVIEWED_PLAN_PIN');
    }
    let text;
    try{text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw).replaceAll('\r\n','\n');}
    catch(error){throw Error('REVIEWED_PLAN_TEXT',{cause:error});}
    if(text.startsWith('\uFEFF')||/[\x00-\x08\x0b-\x1f\x7f\u0085\u2028\u2029]/.test(text)){
        throw Error('REVIEWED_PLAN_TEXT');
    }
    const rows=text.split('\n').filter(line=>line.includes(marker));
    if(rows.length!==1)throw Error('REVIEWED_PLAN_BUDGET_ROSTER');
    const value=/^DSG_R4_JOB_BUDGET_V1 seconds=([1-9][0-9]{0,3})$/.exec(rows[0]);
    if(value===null||Number(value[1])>3600)throw Error('REVIEWED_PLAN_BUDGET_VALUE');
    return Number(value[1]);
}

module.exports={readReviewedSeconds};
