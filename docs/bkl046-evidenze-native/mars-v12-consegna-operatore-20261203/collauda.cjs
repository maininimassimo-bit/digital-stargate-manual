'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {prepare,scopeFromToken,unwrap}=require('./consegna.cjs');

const issuer=path.resolve(__dirname,'..','BKL046-MARS-v12-attivazione-unica-20261203','iscrivi.cjs');
const raw=fs.readFileSync(issuer);
assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),
    '0dd14bfcd6ee22ec116e6af9ac2e1347afbb864c5b8ad93ed002ead38e78256f');
const marker='const protect = '+String.fromCharCode(96);
const source=raw.toString('utf8');
assert.equal(source.split(marker).length,2);
const protect=source.split(marker)[1].split(String.fromCharCode(96))[0];
assert(protect.includes('DataProtectionScope]::CurrentUser'));

function run() {
    const {privateKey,publicKey}=crypto.generateKeyPairSync('ed25519');
    const expected=publicKey.export({format:'der',type:'spki'}).toString('base64');
    const foreign=crypto.generateKeyPairSync('ed25519').publicKey.export({format:'der',type:'spki'}).toString('base64');
    const payload=privateKey.export({format:'der',type:'pkcs8'});
    let protectedResult;
    try {
        protectedResult=spawnSync('C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',
            ['-NoProfile','-NonInteractive','-EncodedCommand',Buffer.from(protect,'utf16le').toString('base64')],{
                windowsHide:true,input:payload,timeout:12000,maxBuffer:16384,
                env:{...process.env,PSModulePath:'C:/Windows/System32/WindowsPowerShell/v1.0/Modules'}
            });
        assert(protectedResult.status===0 && protectedResult.stdout.length>0);
        const recovered=unwrap(protectedResult.stdout,expected);
        const challenge=crypto.randomBytes(32);
        assert(crypto.verify(null,challenge,publicKey,crypto.sign(null,challenge,recovered)));
        assert.throws(()=>unwrap(protectedResult.stdout,foreign),/MARS_V12_HANDOFF_OPERATOR/);
        const corrupt=Buffer.from(protectedResult.stdout);
        corrupt[corrupt.length-1]^=1;
        try { assert.throws(()=>unwrap(corrupt,expected),/MARS_V12_HANDOFF_DPAPI/); }
        finally { corrupt.fill(0); }
    } finally {
        payload.fill(0);
        protectedResult?.stdout?.fill(0);
        protectedResult?.stderr?.fill(0);
    }
    assert.throws(()=>prepare('INVALID_RECEIPT'),/MARS_V12_HANDOFF_INSTALL_NOT_PRESENT/);
    const {host}=scopeFromToken();
    return {schema:'BKL046_MARS_V12_DPAPI_HANDOFF_FIXTURE_V1', host, windowsTokenScopeVerified:true,
        sameAccountDpapiRoundtrip:true, recoveredKeySignedChallenge:true, wrongPublicKeyRejected:true,
        corruptCiphertextRejected:true, absentControlRejected:true, testKeysOnly:true,
        enrollmentIssued:false, canonicalAdmissionRequested:false, pixInsightStarted:false};
}

if (require.main===module) console.log(JSON.stringify(run(),null,2));
module.exports={run};

