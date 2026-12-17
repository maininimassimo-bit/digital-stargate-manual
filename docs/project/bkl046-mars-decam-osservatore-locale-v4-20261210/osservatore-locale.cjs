'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const proofFile=path.resolve(__dirname,'../BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/osservatore.cjs');
const proofPin='7bfc55a6a8b5fcb259c42e6304d3ebf73e46a36ad91b85feb0c92e9f08ddd550';

function need(ok,reason){if(!ok)throw Error(reason);}

function bindLocalObserver({subjectSha256,observerPublicKey,observerKeySha256,readLease,observeWindow,verifyWin32,sign}){
    need([readLease,observeWindow,verifyWin32,sign].every(fn=>typeof fn==='function'),'DECAM_LOCAL_OBSERVER_CONFIG');
    need(createHash('sha256').update(fs.readFileSync(proofFile)).digest('hex')===proofPin,
        'DECAM_LOCAL_OBSERVER_DEPENDENCY');
    const {bindChallengeFactory,respondWindowChallenge}=require(proofFile);
    const factory=bindChallengeFactory({subjectSha256,observerPublicKey,observerKeySha256,readLease});
    function readTicket(){
        const ticket=observeWindow();
        need(ticket&&typeof ticket==='object','DECAM_LOCAL_OBSERVER_WINDOW_MISSING');
        return Object.freeze({...ticket});
    }
    return Object.freeze({
        scope(){return factory(readTicket()).challenge.scope;},
        respond(challenge){
            return respondWindowChallenge(challenge,{subjectSha256,readLease,readExpectedWindow:readTicket,
                verifyWin32,sign});
        },
    });
}
module.exports={bindLocalObserver};
