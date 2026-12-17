'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {compose,installedCandidate}=require('./avvio-scm.cjs');

function pinned(relative,expected){
    const file=path.resolve(__dirname,relative);
    if(createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==expected)
        throw Error('DECAM_SCM_SESSION_LAUNCHER_PIN');
    return require(file);
}

async function runWithScm(options,{parent,parkObserver,dispatch,usage,operatorSid}){
    const candidate=installedCandidate();
    const {runSession}=pinned('../BKL046-MARS-DECam-Sessione-V4-Integrata-20261210/sessione.cjs','5c7b5475e421a1e5bf5b28932b65e170be34135cfb91818fed1979a8efc252e6');
    const {runInstalledWithAccess}=pinned('../BKL046-MARS-DECam-Accesso-Launcher-SCM-V4-20261210/launcher.cjs','f0b37e054e7e5503ac41dc1fd2edd19411cc8631f2e4b21dd069ca151f9b7fef');
    if(!parent||parent.facts?.pid!==process.pid||typeof parkObserver!=='function'||typeof dispatch!=='function')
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
            makeSigner({scope,claim,readLease,live}){
                if(scm||!binding)throw Error('DECAM_SCM_SESSION_ORIGINAL_REQUIRED');
                scm=compose(candidate,{...binding,chain:options.chain,parent,parkObserver,dispatch,usage,operatorSid,
                    scope,claim,readLease,live});
                scm.prepare();
                return scm.issue;
            }
        });
    }finally{
        await scm?.close();
    }
}

module.exports={runWithScm};
