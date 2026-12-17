"use strict";

const {openAuthority}=require("./autorita.cjs");
const {openPermitIssuer}=require("./emittente.cjs");
const {bindTerminalReader}=require("./lettore.cjs");

function openWithTerminalCustody(authorityOptions, readerOptions) {
    if(Object.hasOwn(authorityOptions,"readTerminal") || typeof readerOptions.assertCurrent!=="function" ||
       typeof readerOptions.readCustodied!=="function")
        throw Error("M20_AUTH_TERMINAL_SOURCE");
    let terminalReader=null;
    const open=authorityOptions.signInsideVault===undefined?openAuthority:openPermitIssuer;
    const authority=open({...authorityOptions,readTerminal(){
        if(terminalReader===null) throw Error("M20_AUTH_TERMINAL_NOT_BOUND");
        return terminalReader();
    }});
    return Object.freeze({authority,bindTranscript(configuration){
        if(terminalReader!==null) throw Error("M20_AUTH_TERMINAL_REBIND");
        const {packetSha256,closeScope,originalProcess,invocation}=configuration;
        terminalReader=bindTerminalReader(readerOptions.readCustodied,
            {packetSha256,closeScope,originalProcess,invocation,assertCurrent:readerOptions.assertCurrent});
        return true;
    }});
}
module.exports={openWithTerminalCustody};
