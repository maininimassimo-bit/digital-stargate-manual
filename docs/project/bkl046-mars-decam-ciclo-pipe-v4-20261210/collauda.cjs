'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const supervisor = path.resolve(__dirname, '../BKL046-MARS-DECam-Sessione-V4-Integrata-20261210/collauda.cjs');
const bridgeRoot = path.resolve(__dirname, '../BKL046-MARS-DECam-Trasporto-Sessione-V4-20261210');
const bridgeSource = path.join(bridgeRoot, 'trasporto.cjs');
const fixture = path.join(bridgeRoot, 'fixture.py');
const launcher = path.resolve(__dirname, '../BKL046-MARS-DECam-Bootstrap-Padre-V4-20261210/launcher-sorgenti.zip');
const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const pins = new Map([
    [supervisor, '4dbeeddf13ba1fce12b42e6007fc30ac7d7bfbe34a9287c3ed437eba247519f5'],
    [bridgeSource, 'f0a9514acd1b48c197b133434dec9723d1c2adff2d69e211d763e00f3d2c7e21'],
    [fixture, 'c656b68ce05b3c31aee3337c2a6d846f92d0576d61501bcfa0ee8e0007b6e2bf'],
    [launcher, '401dc29b035b549fd7375cf75ee5c617f3b031255b3c3e27ff3bdd8c1049d721'],
    [python, 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'],
]);

for (const [file, pin] of pins) {
    assert.equal(createHash('sha256').update(readFileSync(file)).digest('hex'), pin);
}
assert.equal(path.resolve(process.argv[2]), launcher);
assert.equal(process.argv[3].toLowerCase(), python.toLowerCase());
const transportLibrary = require(bridgeSource);
let source = readFileSync(supervisor, 'utf8').replace(/\r\n/g, '\n');

function inject(edge, replacement) {
    assert.equal(source.split(edge).length, 2, 'Pinned fixture interface differs');
    source = source.replace(edge, replacement);
}

inject('    const deadline=setTimeout(()=>children.forEach(({child})=>child.kill()),165000);',
    '    let transport;\n' +
    '    const pipeAcknowledgements=[];\n' +
    '    const deadline=setTimeout(()=>children.forEach(({child})=>child.kill()),165000);');
inject('    try {\n        const outcome=runSession({', `    try {
        const broker=launch([pipeFixture, 'healthy', f.sessionNonce, sid]);
        const brokerLines=createInterface({input:broker.child.stdout,crlfDelay:Infinity});
        const brokerFrames=brokerLines[Symbol.asyncIterator]();
        async function brokerRead(){
            const row=await brokerFrames.next();
            assert(!row.done);
            return JSON.parse(row.value);
        }
        const identity=await brokerRead();
        assert.equal(identity.server.facts.pid,broker.child.pid);
        transport=await transportLibrary.openTransport({...identity,nonce:f.sessionNonce,fixture:true});
        const outcome=runSession({`);
inject('                return makeReviewedIssuer({chain:f.inputs,root:workspace,readClaim,readReservation:readLease,',
    '                const issueInReplica=makeReviewedIssuer({chain:f.inputs,root:workspace,readClaim,readReservation:readLease,');
inject('                    signCustodied(payload){signCount++;return sign(payload);}\n                });\n            },',
    `                    signCustodied(payload){signCount++;return sign(payload);}
                });
                const issueViaPipe=transportLibrary.bindSessionSigner(transport,f.inputs)({scope,claim,readLease,live});
                return async (request,signal)=>{
                    const signed=await issueInReplica(request,signal);
                    assert(Buffer.isBuffer(signed));
                    assert.deepEqual(await brokerRead(),{ready:request.action});
                    send(broker.child,{bridgePid:transport.pid,request,packet:signed.toString('base64')});
                    const packet=await issueViaPipe(request,signal);
                    assert(packet.equals(signed));
                    assert.deepEqual(await brokerRead(),{ack:true,peerMatched:true});
                    pipeAcknowledgements.push(request.action);
                    return packet;
                };
            },`);
inject('        return {mode,signCount,challengeCount,exitObserved,releaseCalls,released,releaseAfterParentExit:released,...result};',
    `        assert.deepEqual(pipeAcknowledgements,released?['START_NATIVE','CLOSE_NATURAL']:['START_NATIVE']);
        if(released) assert.equal((await broker.done)[0],0);
        brokerLines.close();
        return {mode,signCount,challengeCount,exitObserved,releaseCalls,released,
            releaseAfterParentExit:released,pipeAcknowledgements,...result};`);
inject('        clearTimeout(deadline);\n        for(const {child,done} of children.reverse()){',
    '        clearTimeout(deadline);\n' +
    '        if(transport) await transport.close().catch(()=>{});\n' +
    '        for(const {child,done} of children.reverse()){');
inject('        console.log(JSON.stringify({cases,installedFd3AdapterWrapper:true,actualDpapiCurrentUser:true,',
    '        console.log(JSON.stringify({cases,realPermitNamedPipe:true,installedFd3AdapterWrapper:true,actualDpapiCurrentUser:true,');

const wrapper = vm.runInThisContext(
    '(function(require,__dirname,transportLibrary,pipeFixture){' + source + '\n})',
    { filename: supervisor },
);
wrapper(createRequire(supervisor), path.dirname(supervisor), transportLibrary, fixture);
