'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {compileFunction}=require('node:vm');
const {verifyChain}=require('./autorita.cjs');
const {makeIssuer}=require('./firmatario.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const COMPONENTS=Object.freeze({
    broker:'BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/broker_pipe.py',
    channel:'BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/canale.py',
    proof:'BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/osservatore.cjs',
    win32:'BKL046-MARS-DECam-chiusura-custodita-20261203/finestra-prova.py'
});

function readObserverFiles(root){
    let proof;
    const manifest=Object.fromEntries(Object.entries(COMPONENTS).map(([role,leaf])=>{
        const file=path.resolve(root,leaf);
        const info=fs.lstatSync(file);
        if(!info.isFile()||info.isSymbolicLink()||fs.realpathSync.native(file).toLowerCase()!==file.toLowerCase())
            throw Error('DECAM_REVIEWED_OBSERVER_FILE');
        const raw=fs.readFileSync(file);
        if(raw.length!==info.size)throw Error('DECAM_REVIEWED_OBSERVER_SIZE');
        if(role==='proof') proof=raw;
        return [role,{path:leaf,byteLength:raw.length,sha256:sha(raw)}];
    }));
    return {manifest:Buffer.from(JSON.stringify(manifest)),proof};
}

function inspectObserverFiles(root){
    return readObserverFiles(root).manifest;
}

function reviewedChain(chain,root){
    const {manifest,proof}=readObserverFiles(root);
    const installedObserverManifestSha256=sha(manifest);
    const inputs={...chain,installedObserverManifestSha256};
    const verified=verifyChain(inputs);
    const module={exports:{}};
    compileFunction(proof.toString('utf8'),['module','require'],{filename:COMPONENTS.proof})(module,name=>{
        if(name==='node:crypto') return crypto;
        throw Error('DECAM_REVIEWED_OBSERVER_IMPORT');
    });
    return {inputs,verified,proofApi:module.exports};
}

function makeReviewedIssuer({chain,root,exchange,readWindow,readLease,...signer}){
    const {inputs,verified,proofApi}=reviewedChain(chain,root);
    const verifyWindow=proofApi.bindRemoteWindowVerifier({
        subjectSha256:verified.subjectSha256,observerPublicKey:verified.keys.observer,
        observerKeySha256:verified.program.observerKeySha256,readLease,exchange
    });
    return makeIssuer({...signer,chain:inputs,readCloseTarget:()=>{
        if(sha(inspectObserverFiles(root))!==verified.program.observerManifestSha256)
            throw Error('DECAM_REVIEWED_OBSERVER_DRIFT');
        return readWindow(verifyWindow);
    }});
}

function makeWindowResponder({chain,root,readWindow,verifyWin32,readLease,sign}){
    const {verified,proofApi}=reviewedChain(chain,root);
    return challenge=>proofApi.respondWindowChallenge(challenge,{
        subjectSha256:verified.subjectSha256,readLease,sign,readExpectedWindow:()=>readWindow(()=>true),verifyWin32
    });
}

module.exports={inspectObserverFiles,makeReviewedIssuer,makeWindowResponder};
