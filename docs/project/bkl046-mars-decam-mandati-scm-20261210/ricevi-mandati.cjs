'use strict';

const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const {makeSignerClient}=require('./cliente.cjs');

const input=createInterface({input:process.stdin,crlfDelay:Infinity});
const lines=input[Symbol.asyncIterator]();
const send=value=>process.stdout.write(JSON.stringify(value)+'\n');

async function receive(){
    const row=await lines.next();
    assert(!row.done&&Buffer.byteLength(row.value)<16384);
    return JSON.parse(row.value);
}

async function main(){
    const {chain,claim,scope,start,close,lease:initial}=await receive();
    for (const field of ['trustRaw','subjectRaw','arbRaw','rqRaw','enrollmentRaw','ownerRaw'])
        chain[field]=Buffer.from(chain[field],'base64');
    let lease=initial;
    const issue=makeSignerClient({chain,scope,claim,live:()=>true,readLease:()=>lease,
        async exchange({request,verifyReply}){
            send({request});
            const reply=await receive();
            lease=reply.lease;
            const verified=verifyReply(Buffer.from(reply.packet,'base64'));
            send({verified});
            if(!verified) return false;
            const ack=await receive();
            assert.deepEqual(Object.keys(ack).sort(),['acknowledged','lease']);
            lease=ack.lease;
            return ack.acknowledged===true;
        }});
    for(const request of [start,close]){
        const packet=await issue(request);
        send({packetSha256:createHash('sha256').update(packet).digest('hex')});
    }
}

main().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>input.close());
