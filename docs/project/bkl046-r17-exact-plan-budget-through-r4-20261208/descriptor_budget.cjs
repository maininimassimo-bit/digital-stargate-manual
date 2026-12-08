'use strict';

const path=require('node:path');
const {readReviewedSeconds}=require('./budget_plan.cjs');

function fromDescriptor(descriptor,read){
    const pin=descriptor?.plan;
    const matches=descriptor?.rows?.filter(row=>row.path===pin?.path);
    if(!pin||Object.keys(pin).sort().join(',')!=='byteLength,path,sha256'||
       typeof pin.path!=='string'||!path.win32.isAbsolute(pin.path)||
       path.win32.basename(pin.path)!=='OPERATION-PLAN.txt'||
       pin.sha256!==descriptor.scope?.planSha256||!Array.isArray(matches)||matches.length!==1||
       matches[0].sha256!==pin.sha256||matches[0].byteLength!==pin.byteLength||
       !Number.isSafeInteger(pin.byteLength)||pin.byteLength<1||pin.byteLength>65536){
        throw Error('REVIEWED_PLAN_DESCRIPTOR');
    }
    const seconds=readReviewedSeconds(read(pin.path),{expectedSha256:pin.sha256,expectedBytes:pin.byteLength});
    return Object.freeze({pin:Object.freeze({...pin}),seconds});
}

module.exports={fromDescriptor};
