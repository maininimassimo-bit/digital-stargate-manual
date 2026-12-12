'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const Module=require('node:module');
const {execFileSync}=require('node:child_process');
const {orchestrate,deploymentManifest}=require('./operatore.cjs');
const {makeBroker,bindRemoteClaim}=require('../BKL046-MARS-PJSR-claim-broker-v383/broker.cjs');

const root=path.dirname(__dirname);
const authorityTests=path.join(root,'BKL046-MARS-PJSR-autorita-terminale-v378','collauda.cjs');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const source=fs.readFileSync(authorityTests);
assert.equal(hash(source),'0e404e681338e80fe63954e80e18f16be162595bb1aa3fdf2cc3f1aed0a6430e');
const loader=new Module(authorityTests,module);
loader.filename=authorityTests;
const fixtureCode=source.toString('utf8').split('const tests=[];')[0]
    .split(/\r?\n/).filter(line=>!line.startsWith('const installed=')&&!line.startsWith('const before=')).join('\n');
loader._compile(fixtureCode+'\nmodule.exports={setup};',authorityTests);
const {setup}=loader.exports;

const python=process.argv[2];
const ledger=path.join(root,'BKL046-MARS-PJSR-custodia-v367','claim_ledger.py');
assert.equal(hash(fs.readFileSync(ledger)),'e63e335d1cc9eb81472ff29bed74ad21530330af1d7eef80648bf51c6aaffe77');

function marker(file,nonce){
    const code='import json,sys,runpy; from pathlib import Path; m=runpy.run_path(sys.argv[1]); '
        +'p=Path(sys.argv[2]); print(json.dumps(m["bind_ledger"](p,m["identity"](p,is_dir=True))(sys.argv[3])))';
    return JSON.parse(execFileSync(python,['-I','-S','-B','-c',code,ledger,file,nonce],{timeout:5000}));
}

async function scenario(mode) {
    const temp=fs.mkdtempSync(path.join(__dirname,'tmp-'));
    const state=path.join(temp,'r4-fixture-state');
    const markerPath=path.join(temp,'markers');
    fs.mkdirSync(markerPath);
    const signing=setup();
    const pair=crypto.generateKeyPairSync('ed25519');
    const publicDer=pair.publicKey.export({type:'spki',format:'der'});
    const brokerPublicSha256=hash(publicDer);
    const broker=makeBroker({authorityConfig:signing.config,readLease:()=>null,
        consumeMarker:nonce=>marker(markerPath,nonce),privateKey:pair.privateKey,brokerPublicSha256});
    let sends=0,confirmations=0,commitChecks=0;
    const claimStore=bindRemoteClaim({publicDer,brokerPublicSha256,async exchange(raw){
        sends++;
        const row=JSON.parse(raw);
        assert.equal(row.operatorPid,process.pid);
        const receipt=broker({request:row.request,permitRaw:Buffer.from(row.permit,'base64'),challenge:row.challenge});
        if(mode==='lostBrokerResponse')throw Error('TEST_BROKER_RESPONSE_LOST');
        return receipt;
    }});
    const options={authorityConfig:{...signing.config,claimStore},request:signing.start.request,nonce:signing.start.nonce};
    const actions=[];
    options.issuePermit=async proposal=>{
        actions.push(proposal.action);
        if(mode==='leaseDrift'&&proposal.action==='CLOSE_NATURAL')fs.appendFileSync(path.join(state,'active.json'),' ');
        const expire=mode==='invalidAcquire'&&proposal.action==='ACQUIRE';
        return signing.sign(proposal,expire?{expiresAtMs:Date.now()-1}:{});
    };
    const settings={state,python,
        guardianArgs:['-I','-S','-B',path.join(__dirname,'r4-fixture.py'),state,mode],
        parentArgs:['-I','-S','-B',path.join(__dirname,'ingresso-fixture.py'),temp,mode],
        output:reservation=>path.join(temp,reservation),
        async confirm(){
            confirmations++;
            if(sends!==0) throw Error('TEST_HEAVY_PREFLIGHT_AFTER_BROKER');
            if(mode==='slowPreflight') await new Promise(resolve=>setTimeout(resolve,1300));
            return true;
        },
        confirmCommit(){
            commitChecks++;
            return !(mode==='profileDrift'&&sends>0);
        }};
    let confirmation=null;
    try {
        if(mode==='valid'||mode==='slowPreflight'){
            confirmation=await orchestrate(settings,options);
            assert.equal(confirmation.releaseSha256,hash(fs.readFileSync(path.join(state,confirmation.reservation+'-released.json'))));
        } else {
            const reasons={modifiedAfterChannel:/PJSR_RELEASE_EXIT_READBACK/,modifiedTerminal:/PJSR_RELEASE_TERMINAL_READBACK/,
                invalidAcquire:/PJSR_AUTH_ACTION_EXPIRED/,lostBrokerResponse:/TEST_BROKER_RESPONSE_LOST/,
                lostReleaseResponse:/PJSR_OPERATOR_GUARDIAN_RESPONSE/,leaseDrift:/PJSR_OPERATOR_PARENT_EXIT/,
                profileDrift:/PJSR_OPERATOR_PREFLIGHT_DRIFT/};
            await assert.rejects(orchestrate(settings,options),reasons[mode]);
        }
        assert.equal(sends,1);
        assert.equal(confirmations,1);
        assert.equal(fs.readdirSync(markerPath).length,mode==='invalidAcquire'?0:1);
        const hadGuardian=!['invalidAcquire','lostBrokerResponse','profileDrift'].includes(mode);
        assert.equal(fs.existsSync(state),hadGuardian);
        const released=hadGuardian&&fs.readdirSync(state).some(name=>name.endsWith('-released.json'));
        assert.equal(released,['valid','slowPreflight','lostReleaseResponse'].includes(mode));
        assert.equal(fs.existsSync(path.join(state,'active.json')),hadGuardian&&!released);
        assert.deepEqual(actions,hadGuardian?
            ['ACQUIRE','START_NATIVE','CLOSE_NATURAL',...(released?['RELEASE']:[])]:['ACQUIRE']);
        return {mode,actions,fixtureReleased:released,releaseConfirmed:confirmation!==null,
                brokerCalls:sends,confirmations,commitChecks,retained:hadGuardian&&!released};
    } finally {fs.rmSync(temp,{force:true,recursive:true});}
}

(async()=>{
    const manifestRaw=fs.readFileSync(path.join(__dirname,'launcher-manifest.json'));
    assert.equal(deploymentManifest(manifestRaw,hash(manifestRaw)),true);
    const cases=[];
    for(const mode of ['valid','modifiedAfterChannel','modifiedTerminal','invalidAcquire',
                       'leaseDrift','lostBrokerResponse','lostReleaseResponse','slowPreflight','profileDrift'])cases.push(await scenario(mode));
    const report={cases,actualR4LogicWithIsolatedState:true,actualInheritedChannel:true,realNtfsMarkers:true,
                  simulatedInterprocessBrokerTransport:true,simulatedPjsrProduct:true,
                  usesIsolatedRegistryOnly:true,pixInsightStarted:false,canonicalAdmissionRequested:false};
    const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');
    fs.writeFileSync(process.argv[3],raw,{flag:'wx',flush:true});
    console.log(hash(raw));
})().catch(err=>{process.stderr.write(String(err.stack));process.exitCode=1;});