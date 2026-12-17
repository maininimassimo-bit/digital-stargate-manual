"use strict";

function bindNativeMarsHooks(scope,field,supervisor,artifactIO) {
    if(!["Orion","M20"].includes(field) || scope.field!==field ||
       !supervisor || typeof supervisor.request!=="function" ||
       !artifactIO || typeof artifactIO.readPin!=="function")
        throw Error("ZTF_NATIVE_MARS_HOST");
    const pin=/^[a-f0-9]{64}$/;
    let descriptor=null,base=null,model=null;
    const context=Object.freeze({...scope});
    function need(ok,error) {
        if(!ok) throw Error(error);
    }
    function samePin(first,second) {
        return first && second && first.sha256===second.sha256 && first.byteLength===second.byteLength;
    }
    function ask(action,detail) {
        need(supervisor.assertLive(context)===true,"ZTF_NATIVE_MARS_ADMISSION");
        return supervisor.request(action,context,detail);
    }
    return {
        modelDescriptor(baseline) {
            need(descriptor===null && baseline && pin.test(baseline.sha256),"ZTF_NATIVE_MARS_DESCRIPTOR");
            descriptor=ask("descriptor",{baseline});
            need(descriptor && descriptor.scope.field===field && typeof descriptor.inputXisf==="string" &&
                 typeof descriptor.outputXisf==="string" && /-model\.xisf$/.test(descriptor.outputXisf),
                 "ZTF_NATIVE_MARS_DESCRIPTOR");
            base=Object.freeze({...baseline});
            return descriptor;
        },
        assertAdmittedInput(item,input){
            need(item===descriptor && input===descriptor.inputXisf && ask("source",{baseline:base,path:input})===true,
                 "ZTF_NATIVE_MARS_BASELINE");
        },
        assertAtlasIdentity(item,path){
            return item===descriptor && path===descriptor.atlasPath &&
                ask("atlas",{path,sha256:descriptor.atlasSha256})===true;
        },
        assertConsoleExclusive(item){
            need(item===descriptor && ask("consoleReady",{})===true,"ZTF_NATIVE_MARS_CONSOLE");
        },
        assertFreshOutput(item,output){
            need(item===descriptor && output===descriptor.outputXisf &&
                 ask("outputReady",{path:output})===true,"ZTF_NATIVE_MARS_OUTPUT");
        },
        mark(name){
            const ordinal=ask("mark",{name});
            need(Number.isSafeInteger(ordinal) && ordinal>0,"ZTF_NATIVE_MARS_ORDINAL");
            return ordinal;
        },
        retainConsole(item,data){
            need(item===descriptor && data && Number.isSafeInteger(data.length) && data.length>0 &&
                 data.length<=1024*1024,"ZTF_NATIVE_MARS_CONSOLE");
            const file={sha256:new CryptographicHash(CryptographicHash.SHA256).hash(data).toHex(),byteLength:data.length};
            need(pin.test(file.sha256) && typeof data.toBase64==="function" &&
                ask("consoleBegin",{file})===true,"ZTF_NATIVE_MARS_CONSOLE");
            for(let offset=0;offset<data.length;offset+=8192){
                const size=Math.min(8192,data.length-offset);
                const encoded=data.toBase64(offset,size);
                need(ask("consoleChunk",{offset,base64:encoded})===offset+size,"ZTF_NATIVE_MARS_CONSOLE");
            }
            need(samePin(file,ask("consoleCommit",{})),"ZTF_NATIVE_MARS_CONSOLE");
            return file;

        },
        holdSavedModel(item,path){
            need(item===descriptor && model===null && path===descriptor.outputXisf,"ZTF_NATIVE_MARS_MODEL");
            const file=artifactIO.readPin(path,80*1024*1024);
            need(file && pin.test(file.sha256) && Number.isSafeInteger(file.byteLength) && file.byteLength>0 &&
                 samePin(file,ask("holdModel",{file})),"ZTF_NATIVE_MARS_MODEL");
            model=Object.freeze({file:Object.freeze({...file}),close(){}});
            return model;
        },
        retainModelEvidence(item,hold,observation){
            need(item===descriptor && hold===model && observation.readWithoutNormalization===true,
                 "ZTF_NATIVE_MARS_MODEL");
            return {...observation,file:hold.file};
        },
        publishMgcEvidence(item,observation){
            need(item===descriptor,"ZTF_NATIVE_MARS_DESCRIPTOR");
            return ask("readback",{observation});
        }
    };
}
