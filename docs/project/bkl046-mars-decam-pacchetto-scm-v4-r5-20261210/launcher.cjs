'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const {spawnSync}=require('node:child_process');
const path=require('node:path');
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const SID=/^S-1-5-21-(?:[0-9]+-){3}[0-9]+$/;
const pin=raw=>createHash('sha256').update(raw).digest('hex');
const OBSERVATION_SCHEMA='BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1';

function beforeAcquire(chain,trust){
    if(process.env.COMPUTERNAME?.toUpperCase()!=='DSG-SHARED'||trust?.schema!==OBSERVATION_SCHEMA||
        trust.status!=='ATTESTED'||trust.trustSha256!==TRUST||trust.selfProofsVerified!==5||
        trust.localAndPublishedTrustMatch!==true||trust.repositoryId!==1299488083||trust.pullId!==5592595238||
        trust.ownerComment?.authorId!==304545711||!Number.isSafeInteger(trust.ownerComment.id)||trust.ownerComment.id<=0||
        chain?.trustSha256!==TRUST||!Buffer.isBuffer(chain.trustRaw)||pin(chain.trustRaw)!==TRUST)
        throw Error('DECAM_LAUNCHER_OBSERVER_ATTESTATION');
}

function pinned(relative,expected){
    const file=path.resolve(__dirname,relative);
    if(createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==expected)
        throw Error('DECAM_SCM_SESSION_LAUNCHER_PIN');
    return require(file);
}

function observeTrust(python,gh){
    const verifier=path.resolve(__dirname,'../BKL046-MARS-DECam-Attestazione-V4-20261210/attestazione.py');
    const verification=path.resolve(__dirname,'../BKL046-MARS-DECam-Identita-V4-20261210/verifica.cjs');
    if(!path.isAbsolute(python)||!path.isAbsolute(gh)||
        pin(fs.readFileSync(gh))!=='77437defc10c5cf35ca0d25d626d58a5210de8ad10bf270c02df4630754bcd69'||
        pin(fs.readFileSync(python))!=='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'||
        pin(fs.readFileSync(verifier))!=='98e3e5b3da1779696ac43812592807623107ddd6f1784eee2d845825df675c52'||pin(fs.readFileSync(verification))!=='e907f9f751b3afd90854234105fbd119e87f3124f78b16d17c61cd711015bfd7')
        throw Error('DECAM_LAUNCHER_OBSERVER_ATTESTATION_SOURCE');
    const result=spawnSync(python,['-I','-S','-B',verifier,gh],{
        encoding:'utf8',timeout:35000,maxBuffer:16384,windowsHide:true,stdio:['ignore','pipe','pipe']
    });
    if(result.error||result.status!==0)throw Error('DECAM_LAUNCHER_OBSERVER_ATTESTATION_SOURCE');
    return JSON.parse(result.stdout);
}

async function runWithScmObserver(options,{parent,dispatch,usage,operatorSid,gh}){
    const trustObservation=observeTrust(options.python,gh);
    beforeAcquire(options.chain,trustObservation);
    const {compose,installedCandidate}=pinned('./avvio-scm.cjs','634e0e41c7ea88173f8064ef2e56bcf6b1bd683ed6e8a49a8925975dbda7a735');
    const {verifyChain}=pinned('../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs','2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
    const {bindObservedProof}=pinned('../BKL046-MARS-DECam-Osservatore-DPAPI-V4-20261210/custodia-osservatore.cjs','524c446bbf365d923370b538c14fb64747167e29edbe16045135977bef94fa65');
    const {parkObserver}=pinned('../BKL046-MARS-DECam-Osservatore-Preavvio-SCM-V4-20261210/osservatore.cjs','b3c7a518733a2c0af00794fb0523496d0d56201c74c616ae3e95421215531848');
    const {reader}=pinned('../BKL046-MARS-DECam-Launcher-Osservatore-V4-20261210/manifesto.cjs','10a33c32ca215e82eecdb53ecd7b99c2d695c30cb7ab36da3547c4f5cf6fbf39');
    const actualObserver=reader(path.dirname(__dirname));
    const reviewed=verifyChain(options.chain);
    if(reviewed.program.observerManifestSha256!==actualObserver)
        throw Error('DECAM_LAUNCHER_OBSERVER_REVIEW_SCOPE');
    const now=Date.now();
    const expiresAtMs=reviewed.owner.expiresAtMs;
    if(!SID.test(operatorSid)||typeof options.verifyWin32!=='function'||
        !(reviewed.enrollment.notBeforeMs<=now&&reviewed.owner.notBeforeMs<=now&&now<expiresAtMs&&
          expiresAtMs<=reviewed.enrollment.expiresAtMs&&expiresAtMs<=now+86400000))
        throw Error('DECAM_LAUNCHER_OBSERVER_WINDOW');
    const candidate=installedCandidate();
    const {runSession}=pinned('../BKL046-MARS-DECam-Sessione-V4-Integrata-20261210/sessione.cjs','5c7b5475e421a1e5bf5b28932b65e170be34135cfb91818fed1979a8efc252e6');
    const {runInstalledWithAccess}=pinned('../BKL046-MARS-DECam-Accesso-Launcher-SCM-V4-20261210/launcher.cjs','f0b37e054e7e5503ac41dc1fd2edd19411cc8631f2e4b21dd069ca151f9b7fef');
    if(!parent||parent.facts?.pid!==process.pid||typeof dispatch!=='function')
        throw Error('DECAM_SCM_SESSION_LAUNCHER_CONFIG');
    let originalAck,binding,scm;
    try{
        return await runSession({...options,signerDeadlineMs:30000,
            runOperator(operator){
                return runInstalledWithAccess({...operator,
                    collectBound(ack){
                        originalAck=ack;
                        return operator.collectBound(ack);
                    },
                    attachBound(child,bound,claim,access){
                        binding={bound,access,acknowledgement:originalAck};
                        return operator.attachBound(child,bound,claim);
                    }
                });
            },
            makeSigner({scope,claim,readLease,readWindow,live}){
                if(scm||!binding)throw Error('DECAM_SCM_SESSION_ORIGINAL_REQUIRED');
                const responder=bindObservedProof({chain:options.chain,trustObservation,python:options.python,live,
                    observerPublicKey:reviewed.keys.observer,observerKeySha256:reviewed.program.observerKeySha256,
                    readLease,observeWindow:()=>readWindow(options.verifyWin32),verifyWin32:options.verifyWin32});
                const startObserver=args=>parkObserver({...args,observerSid:operatorSid,expiresAtMs,responder});
                scm=compose(candidate,{...binding,chain:options.chain,parent,parkObserver:startObserver,
                    dispatch,usage,operatorSid,
                    scope,claim,readLease,live});
                scm.prepare();
                return scm.issue;
            }
        });
    }finally{
        await scm?.close();
    }
}

module.exports={runWithScmObserver,beforeAcquire,observeTrust};
