"use strict";

function openBkl046NativePipe(endpoint) {
    if (typeof endpoint!=="string" || !/^\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}(?![\s\S])/.test(endpoint))
        throw Error("ZTF_NATIVE_PIPE_ENDPOINT");
    const file=new File;
    let closed=false;
    function close(){
        if(!closed){
            closed=true;
            if(file.isOpen)file.close();
        }
    }
    function read(count){
        const bytes=file.read(DataType_ByteArray,count);
        const text=bytes.toString();
        if(bytes.length!==count || text.length!==count || /[^ \x21-\x7e]/.test(text))
            throw Error("ZTF_NATIVE_PIPE_ASCII");
        return text;
    }
    try{
        file.openForReadWrite(endpoint);
    }catch(error){
        close();
        throw error;
    }
    return Object.freeze({
        send(text){
            if(closed || typeof text!=="string" || !/^[\x20-\x7e]{1,2048}(?![\s\S])/.test(text))
                throw Error("ZTF_NATIVE_PIPE_FRAME");
            file.write(ByteArray.stringToUTF8(text),DataType_ByteArray);
        },
        receiveAcceptance(){
            if(closed)throw Error("ZTF_NATIVE_PIPE_CLOSED");
            const label=read(4);
            const bytes=parseInt(label,16);
            if(!/^[a-f0-9]{4}$/.test(label) || bytes<1 || bytes>2048)
                throw Error("ZTF_NATIVE_PIPE_LENGTH");
            return read(bytes);
        },
        close,
    });
}

function makeBkl046ZtfNativeHost(root,library,config) {
    const operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";
    const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
    const hex=/^[a-f0-9]{64}$/;
    const scopeKeys=["operation","request","reservation","session","subjectSha256"];
    const {reservation,slot}=config.nativeProfile;
    const leaves=new Set(["ztf-fragment.xspd","filters-before.xspd","filters-after.xspd"]
        .map(name=>root+"/"+name));
    const roles=["baseline","gaia","model","treatment"];
    let admittedScope=null, plan=null, publication=null, acceptedStart=null, attested=false;
    function need(ok,reason){if(!ok)throw Error(reason);}
    function matches(scope){
        return !!scope && admittedScope!==null && scopeKeys.every(key=>scope[key]===admittedScope[key]);
    }
    function pin(item){
        return item && typeof item.objectId==="string" && item.objectId.length>0 &&
            hex.test(item.sha256) && Number.isSafeInteger(item.byteLength) && item.byteLength>0;
    }
    function pinEqual(a,b){
        return pin(a) && pin(b) && a.objectId===b.objectId && a.sha256===b.sha256 && a.byteLength===b.byteLength;
    }
    function checkedLeaf(path){
        need(leaves.has(path),"ZTF_NATIVE_XSPD_PATH");
        return path;
    }
    function readSize(size){
        need(Number.isSafeInteger(size) && size>0 && size<=1048576,"ZTF_NATIVE_XSPD_SIZE");
        return size;
    }
    need(typeof root==="string" && root.startsWith("O:/") && root.endsWith("/"+reservation) &&
        uuid.test(reservation) && typeof FilterManager==="function","ZTF_NATIVE_HOST_CONFIG");
    const nativeLibrary=Object.freeze({...library,openLocalPipe:openBkl046NativePipe});
    const runtime=Object.freeze({
        openLocalPipe:openBkl046NativePipe,
        FilterManager,
        io:Object.freeze({
            exists(path){return File.exists(checkedLeaf(path));},
            size(path){return readSize(new FileInfo(checkedLeaf(path)).size);},
            read(path){
                const file=new File;
                try{
                    file.openForReading(checkedLeaf(path));
                    const size=readSize(file.size);
                    const bytes=file.read(DataType_ByteArray,size);
                    need(bytes.length===size && file.size===size,"ZTF_NATIVE_XSPD_SHORT_READ");
                    return bytes;
                }finally{
                    if(file.isOpen)file.close();
                }
            },
            hashBytes(bytes){
                readSize(bytes.length);
                return new CryptographicHash(CryptographicHash.SHA256).hash(bytes).toHex();
            },
        }),
    });
    const parent=Object.freeze({
        assertCurrentAdmission(scope){
            if(!scope || scope.operation!==operation || scope.reservation!==reservation ||
                !/^[\x21-\x7e]{1,128}$/.test(scope.request) || !hex.test(scope.subjectSha256) ||
                !Number.isSafeInteger(scope.session) || scope.session<1)return false;
            if(admittedScope===null)admittedScope=Object.freeze({...scope});
            return matches(scope);
        },
        assertPinnedInputs(scope,proposed){
            if(!matches(scope) || !proposed || !matches(proposed.scope) || proposed.nonce!==config.nonce ||
                proposed.signedBindingSha256!==config.handoff.bindingSha256 || !proposed.xspd ||
                proposed.xspd.reservation!==reservation || proposed.xspd.slot!==slot ||
                proposed.xspd.directory!==root+"/" || proposed.xspd.fragment!==root+"/ztf-fragment.xspd")
                return false;
            if(plan===null)plan=proposed;
            return proposed===plan;
        },
        assertOrionReadyForPublication(scope,artifacts){
            if(!matches(scope) || plan===null || publication!==null || !artifacts ||
                !roles.every(role=>pin(artifacts[role])) ||
                new Set(roles.map(role=>artifacts[role].objectId)).size!==roles.length)return false;
            publication=Object.freeze(Object.fromEntries(roles.map(role=>[role,Object.freeze({...artifacts[role]})])));
            return true;
        },
        assertM20Continuation(scope,consent){
            if(!matches(scope) || publication===null || !consent ||
                consent.invocation!==plan.fields.M20.invocation || !hex.test(consent.startSha256))return false;
            if(acceptedStart===null)acceptedStart=consent.startSha256;
            return acceptedStart===consent.startSha256;
        },
        attestOrion(scope,artifacts,consent){
            need(matches(scope) && !attested && publication!==null && acceptedStart!==null && consent &&
                consent.startSha256===acceptedStart && consent.invocation===plan.fields.M20.invocation &&
                roles.every(role=>pinEqual(publication[role],artifacts[role])),"ZTF_NATIVE_ORION_CUSTODY");
            attested=true;
            return Object.freeze({...admittedScope,field:"Orion",sameOriginalCustody:true});
        },
    });
    return Object.freeze({parent,library:nativeLibrary,runtime});
}
