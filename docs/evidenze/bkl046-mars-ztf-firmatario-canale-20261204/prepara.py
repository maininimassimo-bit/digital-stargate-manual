from hashlib import sha256
import json
from pathlib import Path
import sys

STORE, INSTALL, OUTPUT = map(Path, sys.argv[1:])
OLD="BKL046-MARS-DECam-firmatario-20261203"
DPAPI="BKL046-MARS-DECam-custodia-firmatario-20261203"
ZTF="BKL046-MARS-ZTF-autorita-revisione-20261204"
CURRENT="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
HISTORICAL="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"

def sha(raw):
    return sha256(raw).hexdigest()

def verified(path,pin):
    data=path.read_bytes()
    if sha(data)!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return data

def change(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f"Unknown assembly seam: {old}")
    return text.replace(old,new)

def create():
    authority=verified(STORE/ZTF/"autorita.cjs","d76d0a2bdd0a7daef443eeb374d7a88556844ba7063f100737dbaeef114fac99").decode()
    issuer=verified(STORE/OLD/"firmatario.cjs","49b91f9410cc8f16dfe46413616e1f3de5668ec4ffdFAA874fa74f74b10e4e69".lower()).decode()
    custody=verified(STORE/DPAPI/"custodia.cjs","f42ca064abb19ed5f264bda72e0c265ba629e1353fbab28f95c0509be542affb").decode()
    test=verified(STORE/DPAPI/"collauda.cjs","532f2b18be7a6d0dc0635003767256ff0bd41c81c643732da5e47ff61d18a1e7").decode()
    claims=verified(STORE/ZTF/"consumo.cjs","c853cf61dae3cd27fa04de19cfa3e445f0cf0a33d1955a106b4e29edc8677939")
    descriptor_raw=verified(STORE/ZTF/"descrittore-revisione.json","4cbb288ec7fd82641ba0ddad7d8482d89255f62feff4400ceb112f9b23a4cd71")
    descriptor=json.loads(descriptor_raw)
    for name,pin in (("host_servizio.py","428da7aa972aa7ee5412e87b0fd447f6b4f94a4e109bc81c9e1018e11ee361a1"),
                     ("workload.py","9456159f58f8983400074cab6ed22ab8c1e72b740336a9b21784fa4f731ff315"),
                     ("service-config.json","1c0352cd2fe2d500d7c7be06f90852a7bfaa61b4598b92aaf06cddbeb08c62bd")):
        verified(INSTALL/"service"/name,pin)
    authority=change(authority,'''function openAuthority({trustRaw,trustSha256,subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
                       readReservation,claimStore,readOriginal,readTerminal,verifyExit,installedLauncherSha256,installedPixInsightSha256,installedR4ManifestSha256,installedEvidenceSha256}) {''',
        '''function verifyChain({trustRaw,trustSha256,subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
                       installedLauncherSha256,installedPixInsightSha256,installedR4ManifestSha256,installedEvidenceSha256}) {''')
    authority=change(authority,'''        .every(value=>typeof value==='string' && pin.test(value)) || [readReservation,readOriginal,readTerminal,verifyExit,claimStore?.claim].some(fn=>typeof fn!=='function'))''',
                              '''        .every(value=>typeof value==='string' && pin.test(value)))''')
    authority=change(authority,'''    let next=0, failed=false''','''    atTime(enrollment,Date.now(),'MARS_AUTH_ENROLLMENT_TIME');
    atTime(owner,Date.now(),'MARS_AUTH_OWNER_TIME');
    return {enrollment,owner,program,keys,subjectSha256,enrollmentSha256:hash(enrollmentRaw),
        operatorGrantSha256:hash(ownerRaw)};
}

function openAuthority(options) {
    const {readReservation,claimStore,readOriginal,readTerminal,verifyExit}=options;
    if ([readReservation,readOriginal,readTerminal,verifyExit,claimStore?.claim].some(fn=>typeof fn!=='function'))
        throw Error('MARS_AUTH_CONFIG');
    const {enrollment,owner,program,keys,subjectSha256,enrollmentSha256,operatorGrantSha256}=verifyChain(options);

    let next=0, failed=false''')
    start=authority.index("function openAuthority(")
    authority=authority[:start]+authority[start:].replace("hash(ownerRaw)","operatorGrantSha256").replace("hash(enrollmentRaw)","enrollmentSha256")
    authority=change(authority,"module.exports={openAuthority};","module.exports={openAuthority,verifyChain};")
    issuer,custody,test=(text.replace(HISTORICAL,CURRENT).replace("DECAM_SCIENCE_","ZTF_SCIENCE_")
                         .replace("DECAM_ISSUER_","ZTF_ISSUER_").replace("DECAM_KEY_","ZTF_KEY_")
                         for text in (issuer,custody,test))
    issuer=change(issuer,"readPreparedStart,readCloseTarget,actionStore,signCustodied","readPreparedStart,readCloseTarget,readTerminal,actionStore,signCustodied")
    issuer=change(issuer,"readPreparedStart,readCloseTarget,actionStore?.claim","readPreparedStart,readCloseTarget,readTerminal,actionStore?.claim")
    issuer=change(issuer,"        if(action==='START_NATIVE'){\n", "        let terminalFingerprint=null;\n        if(action==='START_NATIVE'){\n")
    issuer=change(issuer,'''                         'ZTF_ISSUER_CLOSE_SCOPE');
        }
        return canonical({reservation:live.reservation,session:live.session,originalParentPid:live.originalParentPid,
                          activeSha256:live.activeSha256,originalSha256:live.originalSha256});''',
        '''                         'ZTF_ISSUER_CLOSE_SCOPE');
            const terminal=readTerminal();
            if (terminal.readbackVerified!==true || terminal.outcome!=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW" ||
                ![terminal.receiptReadSha256,terminal.continuationStartSha256].every(value=>SHA.test(value)))
                throw Error("ZTF_ISSUER_TERMINAL_READBACK");
            const bound={operation:OP,reservation:request.reservation,session:request.session,slot:request.slot,
                descriptorSha256:request.descriptorSha256,bindingSha256:request.bindingSha256,
                receiptSha256:request.terminalSha256,nonce:request.nonce,request:request.request};
            requireExact(Object.fromEntries(Object.keys(bound).map(key=>[key,terminal[key]])),
                bound,"ZTF_ISSUER_TERMINAL_SCOPE");
            terminalFingerprint=canonical({...bound,receiptReadSha256:terminal.receiptReadSha256,
                continuationStartSha256:terminal.continuationStartSha256,outcome:terminal.outcome});
        }
        const reservation=canonical({reservation:live.reservation,session:live.session,originalParentPid:live.originalParentPid,
                          activeSha256:live.activeSha256,originalSha256:live.originalSha256});
        return {reservation,fingerprint:canonical({reservation,terminalFingerprint})};''')
    issuer=change(issuer,"observation!==startObservation","observation.reservation!==startObservation")
    issuer=change(issuer,"startObservation=observation;","startObservation=observation.reservation;")
    issuer=issuer.replace("observed(request,action)!==observation","observed(request,action).fingerprint!==observation.fingerprint")
    test=change(test,"'O:/BKL046-MARS-DECam-firmatario-20261203/autorita.cjs'","path.join(__dirname,'autorita.cjs')")
    test=change(test,"'eccc6f5e15daefbd61fb9054eb59d2445e2eac84b7baf1c6b9803e0ebb0ae181'",repr(sha(authority.encode())))
    test=change(test,"'O:/BKL046-MARS-DECam-firmatario-20261203/firmatario.cjs'","path.join(__dirname,'firmatario.cjs')")
    test=change(test,"'49b91f9410cc8f16dfe46413616e1f3de5668ec4ffdfaa874fa74f74b10e4e69'",repr(sha(issuer.encode())))
    test=change(test,"'O:/BKL046-MARS-DECam-Gaia-autorita-v1/consumo.cjs'","path.join(__dirname,'consumo.cjs')")
    test=change(test,"'1285ec087137ab29f768c138020b803f8d5435bb7c3ef2c0e4d5180664a97432'",repr(sha(claims)))
    test=change(test,"const slot=221;","const slot=1;")
    test=change(test,"'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150'",repr(descriptor["r4ManifestSha256"]))
    test=change(test,"'87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32'",repr(sha(descriptor_raw)))
    test=change(test,"'66a883bd13a044554da1c65fde38009558797ae2c5696c31dff9693c15fc752d'",repr(descriptor["replicaEvidenceSha256"]))
    test=change(test,"slot,session:2};\n    let exitVerified=true;",'''slot,session:2,
        readbackVerified:true,receiptReadSha256:h("fixture read"),continuationStartSha256:h("fixture consent"),
        outcome:"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"};
    let exitVerified=true;''')
    test=change(test,'''        actionStore,signCustodied(raw){signCount++;return sign(raw);} };''',
        '''        readTerminal:()=>({...f.terminal}),
        actionStore,signCustodied(raw){
            signCount++;
            const result=sign(raw);
            if(onSign!==null)onSign();
            return result;
        } };''')
    test=change(test,'    let signCount=0;','    let signCount=0,onSign=null;')
    test=change(test,'            replaceBlob:value=>{observedBlob=value;}};',
        '            replaceBlob:value=>{observedBlob=value;},onSignature:callback=>{onSign=callback;}};')
    mark="    verifyCase('changed-blob',"
    additions='''    verifyCase('missing-terminal-readback',({f,authority,issuer,signCount})=>{
        assert(authority.consumeStart(authority.start(f.start,issuer(f.start)),f.start));
        f.terminal.readbackVerified=false;
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_TERMINAL_READBACK/);
        assert.equal(signCount(),1);
    });
    verifyCase('terminal-scope-mismatch',({f,authority,issuer,signCount})=>{
        assert(authority.consumeStart(authority.start(f.start,issuer(f.start)),f.start));
        f.terminal.receiptSha256=h("foreign receipt");
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_TERMINAL_SCOPE/);
        assert.equal(signCount(),1);
    });
    verifyCase('terminal-drift-during-dpapi',({f,authority,issuer,onSignature})=>{
        assert(authority.consumeStart(authority.start(f.start,issuer(f.start)),f.start));
        onSignature(()=>{f.terminal.receiptReadSha256=h("foreign confirmation");});
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_DRIFT_AFTER_SIGN/);
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_FENCED/);
    });
'''
    test=change(test,mark,additions+mark)
    OUTPUT.mkdir()
    for name,raw in {"autorita.cjs":authority.encode(),"firmatario.cjs":issuer.encode(),"custodia.cjs":custody.encode(),
                     "consumo.cjs":claims,"collauda.cjs":test.encode()}.items():
        file=OUTPUT/name
        with file.open("xb") as target:
            target.write(raw)
        verified(file,sha(raw))
if __name__=="__main__":
    create()
