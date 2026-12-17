/* Bounded synchronous client for an already-bound PJSR ExternalProcess. */
function openCenteredDrizzlePipe(proc, binding, expectedGeneration, hash, timeoutMs, bootstrap, closeChannel) {
    const ensure=(ok, label)=>{if(!ok) throw Error(label);};
    const hex=/^[0-9a-f]{64}$/;
    const maxFrame=32768;
    const keys=(record,expected)=>record && typeof record==="object" && !Array.isArray(record) &&
        Object.keys(record).length===expected.length && expected.every(k=>Object.prototype.hasOwnProperty.call(record,k));
    ensure(proc && typeof proc.waitForDataWritten==="function" &&
        typeof proc.waitForDataAvailable==="function" && typeof proc.closeStandardInput==="function",
        "authenticated ExternalProcess transport required");
    ensure(keys(binding,["reservation","pid","creationFiletime","descriptorSha256","bindingSha256"]) &&
        hex.test(expectedGeneration) && typeof hash==="function" &&
        Number.isInteger(timeoutMs) && timeoutMs>=100 && timeoutMs<=10000,"pipe context");
    const snapshot=JSON.stringify(binding);
    let seq=bootstrap?-1:0, state="READY", closed=false;
    function closeInput() {
        if (!closed) {
            closed=true;
            if (closeChannel) closeChannel();
            else proc.closeStandardInput();
        }
    }

    function roundtrip(action,args, direct) {
        ensure(state==="READY","transport closed after failure or completion");
        try {
            ensure(JSON.stringify(binding)===snapshot,"binding changed");
            const request=direct ? {seq:++seq,action,proof:args.proof,directory:args.directory} : {seq:++seq,action,args};
            const encoded=JSON.stringify(request);
            ensure(/^[\x20-\x7e]+$/.test(encoded)&&encoded.length<=maxFrame,"outgoing frame");
            const deadline=Date.now()+timeoutMs;
            proc.standardInput=encoded+"\n";
            ensure(proc.waitForDataWritten(Math.max(1,deadline-Date.now())),"native pipe write timed out");
            let text="";
            while (Date.now()<deadline) {
                const err=proc.stderr;
                ensure(err.length===0,"endpoint stderr");
                const incoming=proc.stdout;
                ensure(text.length+incoming.length<=maxFrame,"incoming frame length");
                for(let j=0;j<incoming.length;j++) {
                    const ch=incoming.at(j);
                    ensure(ch===10||(ch>=32&&ch<=126),"ASCII response");
                    text+=String.fromCharCode(ch);
                }
                const cut=text.indexOf("\n");
                if (cut>=0) {
                    ensure(cut===text.length-1 && cut>0,"unexpected trailing response");
                    const answer=JSON.parse(text.slice(0,cut));
                    ensure(answer && answer.ok===true && answer.seq===seq,"endpoint response binding");
                    return answer;
                }
                const remain=deadline-Date.now();
                ensure(remain>0 && proc.waitForDataAvailable(remain),"native pipe reply timed out");
            }
            throw Error("native pipe reply timed out");
        } catch(error) {
            state="FAILED";
            closeInput();
            throw error;
        }
    }

    function checked(callback) {
        ensure(state==="READY","transport closed after failure or completion");
        try {
            return callback();
        } catch(error) {
            state="FAILED";
            closeInput();
            throw error;
        }
    }

    checked(() => {
        if (bootstrap) {
            ensure(keys(bootstrap,["proof","directory"]) && keys(bootstrap.proof,["file","sha256"]) &&
                hex.test(bootstrap.proof.sha256) && typeof bootstrap.directory==="string" &&
                bootstrap.proof.file===bootstrap.directory+"/handoff.json","exact bootstrap envelope");
            const ack=roundtrip("bootstrap",bootstrap,true);
            ensure(keys(ack,["seq","ok","authorityGeneration","handoffSha256"]) &&
                ack.handoffSha256===bootstrap.proof.sha256 && ack.authorityGeneration===expectedGeneration,
                "bootstrap digest or generation mismatch");
        }
        const opened=roundtrip("open",binding);
        ensure(keys(opened,["seq","ok","authorityGeneration"]) &&
            expectedGeneration===opened.authorityGeneration,"foreign endpoint generation");
    });

    return {
        writeOnce(leaf, data) {
            return checked(()=>{
                const bytes=typeof data==="string"?ByteArray.stringToUTF8(data):new ByteArray(data);
                const sha256=hash(bytes);
                ensure(bytes.length>0 && hex.test(sha256),"write input bytes");
                const reply=roundtrip("put",{leaf,sha256,base64:bytes.toBase64()});
                ensure(keys(reply,["seq","ok","leaf","sha256","size"]) && reply.leaf===leaf &&
                       reply.sha256===sha256 && reply.size===bytes.length,"wrong write acknowledgement");
                return {leaf,sha256,bytes:reply.size};
            });
        },
        read(leaf) {
            return checked(()=>{
                const reply=roundtrip("read",{leaf});
                ensure(keys(reply,["seq","ok","leaf","sha256","base64"]) && reply.leaf===leaf &&
                       hex.test(reply.sha256) && typeof reply.base64==="string","wrong read acknowledgement");
                const value=ByteArray.fromBase64(reply.base64);
                ensure(value.toBase64()===reply.base64 && hash(value)===reply.sha256,"received bytes differ");
                return value;
            });
        },
        close() {
            if(state==="READY") state="CLOSED";
            closeInput();
        }
    };
}
