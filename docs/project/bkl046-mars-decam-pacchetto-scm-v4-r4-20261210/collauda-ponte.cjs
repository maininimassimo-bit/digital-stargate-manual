'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const vm = require('node:vm');

const reference = path.resolve(__dirname, '../BKL046-MARS-DECam-Trasporto-Sessione-V4-20261210/collauda.cjs');
const brokerFixture = path.resolve(__dirname, '../BKL046-MARS-DECam-Broker-Operatore-V4-20261210/fixture.py');
const transportPath = path.join(__dirname, 'trasporto.cjs');
const hash = raw => createHash('sha256').update(raw).digest('hex');
for (const [file, pin] of [
    [reference, '0f6191a17c7af6c438875b1ae884f6567fdc1b9d3e2d27cd433aca6e86b7547b'],
    [brokerFixture, '1de17e558c77392dc1da6f17834005380a66d03791f2f4316addb1b1eb3ae6da'],
    [transportPath, '5ee43f5ea03bc613668099cd8db9268f503a4ccd478d2cf6272d0d0b613e3759'],
]) {
    assert.equal(hash(fs.readFileSync(file)), pin);
}
const candidateTransport = require(transportPath);
const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const identity = 'O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py';
assert.equal(hash(fs.readFileSync(identity)), '3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca');
assert.equal(hash(fs.readFileSync(python)), 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
const parentQuery = [
    'import json, os, runpy, sys',
    'from pathlib import Path',
    'identity = runpy.run_path(sys.argv[1])',
    'with identity["LiveProcess"](os.getppid()) as process:',
    '    facts = process.observe()',
    '    print(json.dumps({"facts": facts, "imageSha256": identity["image_digest"](Path(facts["exe"]))}))',
].join('\n');
const own = spawnSync(python, ['-I', '-S', '-B', '-c', parentQuery, identity], { timeout: 5000, windowsHide: true });
assert.equal(own.status, 0, own.stderr.toString());
const parent = JSON.parse(own.stdout);
assert.equal(parent.facts.pid, process.pid);
let code = fs.readFileSync(reference, 'utf8').replace(/\r\n/g, '\n');

function replace(old, updated) {
    assert.equal(code.split(old).length, 2, 'Pinned transport fixture changed');
    code = code.replace(old, updated);
}

replace("const { openTransport, bindSessionSigner } = require('./trasporto.cjs');",
    'const { parkTransport, bindSessionSigner } = candidateTransport;');
replace("path.join(__dirname, 'fixture.py')", 'brokerFixture');
replace('    const server = spawn(python,', '    const transport = await parkTransport({parent, nonce, fixture:true});\n' +
    '    const bridgeBeforeService = transport.bridge;\n    const server = spawn(python,');
replace('    let transport;\n', '');
replace('        transport = await openTransport({ ...identity, nonce, fixture: true });', `        assert.deepEqual(identity.parent,parent);
        assert(BigInt(identity.server.facts.creationFiletime)>BigInt(bridgeBeforeService.facts.creationFiletime));
        assert.deepEqual(await transport.bindServer({server:identity.server}), identity.server);
        assert.equal(transport.pid,bridgeBeforeService.facts.pid);
        await assert.rejects(transport.bindServer({server:identity.server}),/DECAM_TRANSPORT_SERVICE_ALREADY_BOUND/);
        const brokerScope={...scope,slot:program.slot,currentSha256:lease.currentSha256,r4ManifestSha256:lease.r4ManifestSha256};
        server.stdin.write(JSON.stringify({bridgePid:bridgeBeforeService.facts.pid,scope:brokerScope,lease})+'\\n');`);
replace('                assert.deepEqual(await read(), { ack: false });', '                assert.equal((await read()).ack,false);');
replace('        return { mode, acknowledgements };', '        return { mode, acknowledgements, originalBridgeRetained:true };');
replace('    const checks = [];', `    const premature=await parkTransport({parent,nonce:randomBytes(16).toString('hex'),fixture:true});
    await assert.rejects(premature.exchange({request:start,verifyReply:()=>true}),/DECAM_TRANSPORT_PHASE/);
    await premature.close().catch(()=>{});
    const checks = [];`);
replace('        realNamedPipe: true, signerKeys:', '        realNamedPipe:true, bridgeWasBornBeforeServer:true,' +
    ' prematureExchangeRefused:true, secondBindingRefused:true, signerKeys:');

const run = vm.runInThisContext('(function(require,__dirname,candidateTransport,brokerFixture,parent){' +
    code + '\n})', { filename: reference });
run(createRequire(reference), path.dirname(reference), candidateTransport, brokerFixture, parent);
