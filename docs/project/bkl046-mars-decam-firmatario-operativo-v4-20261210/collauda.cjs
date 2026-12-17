'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const vm = require('node:vm');

const predecessor = path.resolve(__dirname, '../BKL046-MARS-DECam-Ciclo-Pipe-V4-20261210/collauda.cjs');
const vault = path.resolve(__dirname, '../BKL046-MARS-DECam-Custodia-Operatore-V4-20261210/custodia-operatore.cjs');
const issuer = require('./firmatario.cjs');
const pins = new Map([
    [predecessor, 'ef118b0d9fb14ca2ec243b229ce2f14bcbeca5a22541d21f39b4bf29b3a746ef'],
    [vault, '8d50d88fce98db29ca1d40cec0c7a8ba2ed3f5cb1c9f02844713fd757d29804f'],
]);
for (const [file, pin] of pins) {
    assert.equal(createHash('sha256').update(readFileSync(file)).digest('hex'), pin);
}
assert.throws(() => issuer.bindOperatingIssuer({ trustObservation: { status: 'PENDING_OWNER_ATTESTATION' },
    checkService: () => { throw Error('A pending attestation went past its gate'); } }),
/DECAM_OPERATING_ISSUER_ATTESTATION/);
assert.throws(() => issuer.bindOperatingIssuer({ trustObservation: { status: 'ATTESTED' }, checkService: () => true }),
    /DECAM_OPERATING_ISSUER_SERVICE/);

let source = readFileSync(predecessor, 'utf8').replace(/\r\n/g, '\n');
function inject(edge, replacement) {
    assert.equal(source.split(edge).length, 2, 'Pinned cycle fixture boundary differs');
    source = source.replace(edge, replacement);
}
inject("'    const pipeAcknowledgements=[];\\n' +",
    "'    const pipeAcknowledgements=[];let vaultOpens=0,vaultReads=0;\\n' +");
inject('const issueInReplica=makeReviewedIssuer({chain:', 'const issueInReplica=issuerTools.bindReviewedCustody({chain:');
inject('    `                    signCustodied(payload){signCount++;return sign(payload);}',
    `    \`                    checkService:()=>true,
                    openCustody(){
                        vaultOpens++;
                        const identity={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation,host,
                            role:'operator',sid,spki:trust.operator,spkiSha256:operatorPublicKeySha256};
                        const publicBody={...identity,commissionedAtUtc:new Date().toISOString()};
                        const publicRaw=raw({...publicBody,proof:crypto.sign(null,raw(publicBody),
                            keys.operator.privateKey).toString('base64')});
                        const zeroRecord={...identity,blob:sealed.toString('base64'),blobSha256:h(sealed)};
                        const gated=vaultTools.bindOperatorVault({publicRaw,sid,operatorKey:keys.operator.publicKey,
                            bindKeyCustody,python,enrollmentNonce:f.sessionNonce,
                            operatorGrantSha256:h(f.inputs.ownerRaw),readVault(){
                                vaultReads++;
                                return raw(zeroRecord);
                            }});
                        return payload=>{signCount++;return gated(payload);};
                    }`);
inject('releaseAfterParentExit:released,pipeAcknowledgements,...result};',
    'releaseAfterParentExit:released,pipeAcknowledgements,vaultOpens,vaultReads,...result};');
inject('        assert.deepEqual(pipeAcknowledgements,released?', `        assert.equal(vaultOpens,1);
        assert.equal(vaultReads,released?3:2);
        assert.deepEqual(pipeAcknowledgements,released?`);
inject('function(require,__dirname,transportLibrary,pipeFixture){',
    'function(require,__dirname,transportLibrary,pipeFixture,issuerTools,vaultTools){');
inject('transportLibrary, fixture);', 'transportLibrary, fixture, issuerTools, vaultTools);');
vm.runInThisContext('(function(require,__dirname,issuerTools,vaultTools){' + source + '\n})')(
    createRequire(predecessor), path.dirname(predecessor), issuer, require(vault),
);
