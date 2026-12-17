'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const vm = require('node:vm');
const fixture = path.resolve(__dirname, '../BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/collauda.cjs');
const client = path.join(__dirname, 'fixture.py');
for (const [file, pin] of [
    [fixture, 'bb2b621341612c0b1c71389d9c9544adbe751608e2896f5bb15f1382b1acfe7b'],
    [client, 'c2b1d336611c670fbc7a0625451788a0600531ef76fa6b04b8e6dc786d2f389b'],
]) {
    assert.equal(createHash('sha256').update(fs.readFileSync(file)).digest('hex'), pin);
}
let code = fs.readFileSync(fixture, 'utf8').replace(/\r\n/g, '\n');

function replace(from, to) {
    assert.equal(code.split(from).length, 2, 'Pinned observer fixture changed');
    code = code.replace(from, to);
}

replace("    const observed=launch(path.join(__dirname,'fixture.py'),['observer',endpoint,sid]);",
    "    const observed=launch(client,['observer',endpoint,sid]);");
replace("    const signer=launch(path.join(__dirname,'fixture.py'),['service',endpoint,sid]);",
    "    const signer=launch(client,['service',endpoint,sid]);");
replace("        if(mode==='service-filetime'){\n            signer.send",
    `        const trustRaw=Buffer.from(JSON.stringify({observer:key.publicKey.export({type:'spki',format:'der'}).toString('base64')}));
        const subjectRaw=Buffer.from(JSON.stringify({observerKeySha256:publicSha}));
        const approvedSubjectSha=digest(subjectRaw);
        const fixture={lease,ticket,chain:{trustRaw:trustRaw.toString('base64'),trustSha256:digest(trustRaw),
            subjectRaw:subjectRaw.toString('base64'),subjectSha256:approvedSubjectSha}};
        Object.assign(argumentsForPipe,{fixture,enrollment_expires:Date.now()+24000});
        if(mode==='service-filetime'){
            signer.send`);
replace("    const subjectSha256='a'.repeat(64),reservation=crypto.randomUUID();",
    "    const reservation=crypto.randomUUID();");
replace('    const prepare=bindChallengeFactory({subjectSha256,',
    "    const subjectSha256=digest(Buffer.from(JSON.stringify({observerKeySha256:publicSha})));\n" +
    '    const prepare=bindChallengeFactory({subjectSha256,');
replace(`            observed.send({signed:previous.toString('base64')});
            const signed=await signer.next('PROOF');
            const packet=Buffer.from(signed.packet,'base64');
            if(mode==='response-replayed'&&index===1){
                assert.throws(()=>verify(packet),/DECAM_WINDOW_WITNESS_PROOF_SCOPE/);
                signer.send({verified:false});
                assert.match((await signer.next('RETAINED')).reason,/PJSR_BROKER_PIPE_REPLY_UNVERIFIED/);
                await observed.next('RETAINED');
                return {mode,produced,acknowledged};
            }
            assert.equal(verify(packet),true);
            assert.throws(()=>verify(packet),/DECAM_WINDOW_WITNESS_CHALLENGE_CONSUMED/);
            signer.send({verified:true});
            assert.equal((await signer.next('ACKNOWLEDGED')).index,index);`, `            if(mode==='response-forged'&&index===1){
                const row=JSON.parse(previous);
                const sig=Buffer.from(row.signature,'base64');
                sig[0]^=1;
                row.signature=sig.toString('base64');
                previous=Buffer.from(JSON.stringify(row));
            }
            observed.send({signed:previous.toString('base64')});
            if((mode==='response-replayed'||mode==='response-forged')&&index===1){
                assert.match((await signer.next('RETAINED')).reason,/PJSR_BROKER_PIPE_REPLY_UNVERIFIED/);
                await observed.next('RETAINED');
                return {mode,produced,acknowledged};
            }
            const accepted=await signer.next('ACKNOWLEDGED');
            assert.equal(accepted.index,index);
            assert.equal(verify(Buffer.from(accepted.packet,'base64')),true);`);
replace("['valid','service-filetime','response-replayed']", "['valid','service-filetime','response-replayed','response-forged']");
replace('cases.map(row=>row.acknowledged),[3,0,1]', 'cases.map(row=>row.acknowledged),[3,0,1,1]');
replace('actualSignedResponse:true,ephemeralObserverKey:true',
    'actualSignedResponse:true,productionRelayUsed:true,signatureVerifiedBeforeAck:true,scopeReadOnlyAfterPeerRequest:true,ephemeralObserverKey:true');
replace('        observed.send({...argumentsForPipe,enrollment_expires:Date.now()+25000});',
    '        observed.send({...argumentsForPipe,enrollment_expires:Date.now()+25000,observer_mode:mode});');
replace("['valid','service-filetime','response-replayed','response-forged']",
    "['valid','service-filetime','response-replayed','response-forged','scope-drift']");
replace('cases.map(row=>row.acknowledged),[3,0,1,1]', 'cases.map(row=>row.acknowledged),[3,0,1,1,0]');
replace("            const accepted=await signer.next('ACKNOWLEDGED');",
    "            if(mode==='scope-drift'){assert.match((await observed.next('RETAINED')).reason,/DECAM_OBSERVER_SCOPE_DRIFT/);\n" +
    "                await signer.next('RETAINED');return {mode,produced,acknowledged};}\n" +
    "            const accepted=await signer.next('ACKNOWLEDGED');");
replace('    const observed=launch(client,', `    const local=bindLocalObserver({
        subjectSha256,observerPublicKey:key.publicKey,observerKeySha256:publicSha,
        readLease:()=>({...lease}),observeWindow:()=>ticket,
        verifyWin32:row=>spawnSync(python,[...args,probe,JSON.stringify(row)],{timeout:4000}).status===0,
        sign:bytes=>crypto.sign(null,bytes,key.privateKey),
    });
    const observed=launch(client,`);
replace("            const request=await observed.next('CHALLENGE');",
    "            assert.equal((await observed.next('READ_LOCAL_SCOPE')).count,index*2+1);\n" +
    "            observed.send({localScope:local.scope()});\n" +
    "            const request=await observed.next('CHALLENGE');");
replace("                previous=respondWindowChallenge(request.challenge,{\n" +
    "                    subjectSha256,readLease:()=>({...lease}),readExpectedWindow:()=>ticket,\n" +
    "                    verifyWin32:row=>spawnSync(python,[...args,probe,JSON.stringify(row)],{timeout:4000}).status===0,\n" +
    "                    sign:raw=>crypto.sign(null,raw,key.privateKey)\n" +
    "                });", "                previous=local.respond(request.challenge);");
replace("            observed.send({signed:previous.toString('base64')});",
    "            observed.send({signed:previous.toString('base64')});\n" +
    "            assert.equal((await observed.next('READ_LOCAL_SCOPE')).count,index*2+2);\n" +
    "            observed.send({localScope:local.scope()});");
replace('scopeReadOnlyAfterPeerRequest:true,','scopeReadOnlyAfterPeerRequest:true,scopeTransferredFromLocalObserver:true,');
const {bindLocalObserver}=require('./osservatore-locale.cjs');
const run = vm.runInThisContext('(function(require,__dirname,client,bindLocalObserver){' + code + '\n})', { filename: fixture });
run(createRequire(fixture), path.dirname(fixture), client, bindLocalObserver);
