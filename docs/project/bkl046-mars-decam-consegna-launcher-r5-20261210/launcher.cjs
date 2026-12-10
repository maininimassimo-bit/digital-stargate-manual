'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const SID=/^S-1-5-21-(?:[0-9]+-){3}[0-9]+$/;
function pinned(relative,expected){
    const file=path.resolve(__dirname,relative);
    if(createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==expected)
        throw Error('DECAM_SCM_SESSION_LAUNCHER_PIN');
    return require(file);
}

async function runWithDeployment(options,{parent,startDeployment,startOperator,policySha256,usage,operatorSid}){
    const {beforeAcquire}=pinned('../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/launcher.cjs',
        '586b1b50f9092926028fb2613ee9162da5e64d5e64985bce0d4ae418823b3971');
    const {source}=pinned('../BKL046-MARS-DECam-Attestazione-Servizio-R5-20261210/collega.cjs',
        '520bf276946665a1e2ee27500106e28fd70bb4df363791e047e81dad36a48c6b');
    const trustObservation=source(options.python)();
    beforeAcquire(options.chain,trustObservation);
    const {installedDispatch}=pinned('./consegna.cjs','586528c24917b36ced9b60e84a877cf7524e1ec31e0d237300c66bfcdac90c0d');
    const dispatch=installedDispatch({chain:options.chain,trustObservation,policySha256,startDeployment,startOperator});
    const {compose,installedCandidate}=pinned('../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/avvio-scm.cjs','634e0e41c7ea88173f8064ef2e56bcf6b1bd683ed6e8a49a8925975dbda7a735');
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
    const {runInstalledWithAccess}=pinned('../BKL046-MARS-DECam-Accesso-Launcher-SCM-R5-20261210/launcher.cjs','6e850cb8fa7d34a87b3da093b9ee0ad1f5dac799c035bff01e124072e14647ca');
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

module.exports={runWithDeployment};
