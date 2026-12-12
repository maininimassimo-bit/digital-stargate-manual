from hashlib import sha256
import json
from pathlib import Path
import sys

STORE, TARGET = map(Path, sys.argv[1:])
DRIVER = "BKL046-MARS-ZTF-chiamante-PJSR-20261204"
TERMINAL = "BKL046-MARS-ZTF-terminale-pipe-20261204"

def checked(directory, name, pin):
    raw=(STORE/directory/name).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {name}")
    return raw

def change(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Assembly seam differs: {old}")
    return source.replace(old,new)

def create():
    prior=checked(DRIVER,"chiamante.js","1f99e4b8bab2885e76d68a52baf38bbc9aceb47f2d64bb9f94fd284716f77a30")
    terminal=checked(str(TARGET.parent/"BKL046-MARS-ZTF-terminale-R4-replica-20261204"),"terminale.js","8b323e578d22b7a9ae0bf0f2bfe85912b6f0d33b5f0ca5478a4ca0a2bd7c70f5")
    bundle=checked(DRIVER,"bundle-pjsr.js","0cce69bd54cca1c27548999f1e7faa5df144c24246f6cfcf9687f519ddded9ad")
    test=checked(DRIVER,"collauda.cjs","a0e5f0bf210134ff7eaead2c4e36936ef1c49a6dc488794c6edce4a39bec06e4").decode("utf-8")
    source=prior.decode("utf-8")
    source=change(source,'const observed=parent.attestM20(scope,arg,consent);\n                live("M20");\n                return observed;', '''const capture=parent.collectM20(scope,arg,consent);
                live("M20");
                const {claim,console:consolePin,after}=capture;
                const samePin=(first,second)=>first && second && first.sha256===second.sha256 &&
                    first.byteLength===second.byteLength;
                ztfRequire(samePin(claim.artifacts.before,arg.baseline) &&
                    samePin(claim.artifacts.after,after) && samePin(claim.artifacts.console,consolePin) &&
                    claim.attempted===arg.attempt.attempted &&
                    claim.modelValid===arg.attempt.validModel &&
                    claim.treatmentPublished===arg.attempt.treatmentPublished,
                    "ZTF_PJSR_M20_CAPTURE_DIFFERS");
                const terminal=bindM20Terminal({...orion,field:"M20",invocation:fields.M20.invocation},
                    consent.startSha256,hashAscii,channel,()=>{live("M20");return true;});
                terminal.submit(claim);
                live("M20");
                const outcome=terminal.accept(channel.receiveAcceptance());
                const qualified=outcome==="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW";
                return finish("M20",{...scope,field:"M20",console:consolePin,after,outcome,
                    nativeReason:qualified?"NO_ATLAS_COVERAGE":null,reasonIndependentlyVerified:qualified});''')
    source=change(source,"let used = false, channel = null, consent = null;",
                  "let used = false, channel = null, consent = null;\n    const hashAscii=raw=>parent.hashAscii(raw);")
    source=change(source,"                const hashAscii=raw=>parent.hashAscii(raw);\n","")
    driver=terminal+b"\n"+source.encode("utf-8")
    test=change(test,"wire.push(raw);",'''if(value.schema==="BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V1"){
                        assert.equal(value.receiptSha256,counters.expectedReceiptSha);
                        counters.receiptRead=true;
                    }
                    wire.push(raw);''')
    combined=bundle+b"\n"+driver
    test=change(test,'[field,row.input.sha256]', '[field,row.output.sha256]')
    test=change(test,'const {bindZtfPjsrAttempt}=require("./chiamante.js");\nconst lib=require("./bundle-pjsr.js");',
        '''const context=require("node:vm").createContext({});
const packaged=fs.readFileSync(require.resolve("./candidata-pjsr.js"),"utf8");
require("node:vm").runInContext(packaged,context);
const lib=context.MarsZtfComponents;
const bindZtfPjsrAttempt=context.bindZtfPjsrAttempt;''')
    test=change(test,'driverSha256:sha(fs.readFileSync(require.resolve("./chiamante.js"))), bundleSha256:exactBundle,',
        'driverSha256:sha(fs.readFileSync(require.resolve("./chiamante.js"))), bundleSha256:exactBundle, combinedSha256:sha(packaged),')
    test=change(test,'if (value.schema.endsWith("CLAIM_V1")) treatmentPin=value.treatmentSha256;',
                     'if (value.schema==="BKL046_ZTF_ORION_TREATMENT_CLAIM_V1") treatmentPin=value.treatmentSha256;')
    test=change(test,'                    const ack=JSON.parse(wire[2]); assert.equal(ack.grantSha256,grantHash);',
        '''                    if(wire.length===4) {
                        const claim=JSON.parse(wire[3]);
                        assert.equal(claim.schema,"BKL046_ZTF_M20_TERMINAL_CLAIM_V1");
                        assert.equal(claim.continuationStartSha256,m20Start);
                        assert.equal(claim.invocation,plan.fields.M20.invocation);
                        const {operation,request,reservation,session,invocation,field,nonce,descriptorSha256,
                            continuationStartSha256}=claim;
                        const receipt=canon({operation,request,reservation,session,invocation,field,nonce,descriptorSha256,
                            continuationStartSha256,schema:"BKL046_ZTF_M20_TERMINAL_RECEIPT_V1",
                            claimSha256:mode==="badTerminalAck"?"0".repeat(64):sha(wire[3]),
                            outcome:mode==="missingDiagnostic"?"INCONCLUSIVE_MISSING_DIAGNOSTIC":
                                "NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"}); counters.expectedReceiptSha=sha(receipt); return receipt;
                    }
                    const ack=JSON.parse(wire[2]); assert.equal(ack.grantSha256,grantHash);''')
    test=change(test,'''        attestM20(_,arg,token){
            assert.equal(token.startSha256,m20Start);
            if(mode==="closeAlsoFails") throw Error("ORIGINAL_TERMINAL_FAILURE");
            return result({field:"M20",console:make("console"),after:make("m20-after",arg.baseline.objectId),
                nativeReason:"NO_ATLAS_COVERAGE",reasonIndependentlyVerified:true});
        }''','''        collectM20(_,arg,token){
            assert.equal(token.startSha256,m20Start);
            if(mode==="closeAlsoFails") throw Error("ORIGINAL_TERMINAL_FAILURE");
            const console=make("console"),after=make("m20-after",arg.baseline.objectId);
            const bytes=({sha256,byteLength})=>({sha256,byteLength});
            return {console,after,claim:{attempted:true,modelValid:mode==="falseAttempt",
                treatmentPublished:false,unexpectedModelFile:false,startOrdinal:8,endOrdinal:9,
                artifacts:{before:bytes(mode==="badCustody"?make("not-original"):arg.baseline),
                    after:bytes(after),console:bytes(console)}}};
        }''')
    test=change(test,'[1,1,3]);','[1,1,5]);')
    test=change(test,'assert.throws(ok.execute,/ZTF_PJSR_ATTEMPT_REPLAY/);',
                      '''assert.equal(ok.counters.receiptRead,true); assert.throws(ok.execute,/ZTF_PJSR_ATTEMPT_REPLAY/);
const inconclusive=simulate("missingDiagnostic");
assert.equal(inconclusive.execute().m20,"INCONCLUSIVE_OR_UNEXPECTED_RETAIN_EVIDENCE");
assert.deepEqual([inconclusive.counters.opened,inconclusive.counters.closed,inconclusive.counters.pipeSends],[1,1,5]);''')
    test=change(test,'["closeAlsoFails","ORIGINAL_TERMINAL_FAILURE",6]','''["closeAlsoFails","ORIGINAL_TERMINAL_FAILURE",6],
    ["badTerminalAck","M20_TERMINAL_JS_RECEIPT_DIFFERS",6],
    ["badCustody","M20_CAPTURE_DIFFERS",6],["falseAttempt","M20_CAPTURE_DIFFERS",6]''')
    test=change(test,'realComponentSequenceAndProtocol:true,nativeHostSimulated:true',
                     'terminalClaimSentOnOriginalChannel:true,terminalReadbackSent:true,noDiagnosticRemainedInconclusive:true,realComponentSequenceAndProtocol:true,nativeHostSimulated:true')
    write={
       "bundle-pjsr.js":bundle,
       "chiamante.js":driver,
       "candidata-pjsr.js":combined,
       "collauda.cjs":test.encode("utf-8"),
    }
    TARGET.mkdir()
    for name,raw in write.items():
        path=TARGET/name
        with path.open("xb") as stream:
            stream.write(raw)
        if path.read_bytes()!=raw:
            raise ValueError(f"Readback differs for {name}")
    print(json.dumps({name:sha256(raw).hexdigest() for name,raw in write.items()},sort_keys=True))

if __name__=="__main__":
    create()
