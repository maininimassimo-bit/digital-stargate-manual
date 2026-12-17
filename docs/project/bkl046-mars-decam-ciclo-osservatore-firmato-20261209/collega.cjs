'use strict';

const {bindRemoteWindowVerifier,respondWindowChallenge}=
    require('../BKL046-MARS-DECam-Osservatore-Firmato-20261209/osservatore.cjs');

function makeObservedClose({readWindow,...authority}){
    const verifyWindow=bindRemoteWindowVerifier(authority);
    // The issuer reads the held terminal evidence and verifies the observer's answer to its own challenge.
    return ()=>readWindow(verifyWindow);
}

function makeWindowResponder({readWindow,verifyWin32,...authority}){
    // Read held records on the observer side as well. USER32 attests the resulting ticket separately.
    return challenge=>respondWindowChallenge(challenge,{
        ...authority,readExpectedWindow:()=>readWindow(()=>true),verifyWin32
    });
}

module.exports={makeObservedClose,makeWindowResponder};
