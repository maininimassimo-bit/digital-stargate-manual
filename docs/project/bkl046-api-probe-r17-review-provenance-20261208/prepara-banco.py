from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
raw = (root / "banco-originale.cjs").read_bytes()
assert sha256(raw).hexdigest() == "264f4e222918f4c08b270b99ac3aa6522e596db4712710d559d9a00cebb74408"
source = raw.decode("utf-8").replace("\r\n", "\n")


def replace(old, new):
    global source
    assert source.count(old) == 1, old
    source = source.replace(old, new)


replace("function setup(row,common,stage,arb,rq,resources){",
        "function setup(row,common,stage,arb,rq,resources,mode='valid'){")
replace("""    mount.set(arbFile,arbRaw);
    mount.set(rqFile,rqRaw);
    const reviewPins={ARB:pin(arbFile,arbRaw),RQ:pin(rqFile,rqRaw)};""", """    let submittedArb=arbRaw,submittedRq=rqRaw;
    const rqBody=JSON.parse(rqRaw).body;
    if(mode==='outsider')submittedRq=sign(rqBody,crypto.generateKeyPairSync('ed25519'));
    if(mode==='other-subject')submittedRq=sign({...rqBody,subjectSha256:'7'.repeat(64)},rq);
    if(mode==='other-operation')submittedRq=sign({...rqBody,operationRef:'5'.repeat(32)},rq);
    if(mode==='other-arb')submittedRq=sign({...rqBody,arbSha256:'f'.repeat(64)},rq);
    if(mode==='wrong-scope')submittedRq=sign({...rqBody,scope:'DSG_PI_COMMON_COORDINATOR_R18_R2'},rq);
    if(mode==='negative-arb'){
        submittedArb=sign({...JSON.parse(arbRaw).body,decision:'BLOCKED'},arb);
        submittedRq=sign({...rqBody,arbSha256:hash(submittedArb)},rq);
    }
    mount.set(arbFile,submittedArb);
    mount.set(rqFile,submittedRq);
    const reviewPins={ARB:pin(arbFile,submittedArb),RQ:pin(rqFile,submittedRq)};""")
replace("""    const owned=launcher.install(pin(descriptorPath,descriptorBytes),reviewPins);
    assert.equal(children.size,0);

    return Object.assign(context,{owned,operationRoot,outputRoot,state,row,activeReads:()=>activeReads});""", """    const reason={
        outsider:'F06_AUTHORITY_SIGNATURE',
        'other-subject':'API_PROBE_AUTHORITY_REVIEW_SCOPE_RQ',
        'other-operation':'API_PROBE_AUTHORITY_REVIEW_SCOPE_RQ',
        'other-arb':'API_PROBE_AUTHORITY_RQ_ARB_LINK',
        'wrong-scope':'API_PROBE_AUTHORITY_REVIEW_SCOPE_RQ',
        'negative-arb':'API_PROBE_AUTHORITY_REVIEW_SCOPE_ARB'
    }[mode];
    const install=()=>launcher.install(pin(descriptorPath,descriptorBytes),reviewPins);
    if(reason){
        assert.throws(install,error=>error.message===reason);
        assert.equal(children.size,0);
        assert.equal(activeReads,0);
        assert(!fs.existsSync(path.join(state,'active.json')));
        return {stage:'install',reason,childCount:0,leaseFilePresent:false};
    }
    const owned=install();
    if(mode==='changed-after-install')mount.set(rqFile,Buffer.from(rqRaw).fill(0));
    assert.equal(children.size,0);

    return Object.assign(context,{owned,operationRoot,outputRoot,state,row,activeReads:()=>activeReads,
        restore:()=>mount.set(rqFile,rqRaw)});""")
replace("""        const instances=[];
        const selected=process.argv[2]===undefined?frozen.descriptors:[frozen.descriptors[Number(process.argv[2])]];
        assert(selected.every(Boolean));
        for(const row of selected) {
            const context=setup(row,common,stage,arb,rq,resources);
            await start(context);
            instances.push(context);
        }
        const outcomes=await Promise.allSettled(instances.map(context=>prepare(context,common)));
        const results=outcomes.map(outcome=>{
            if(outcome.status==='rejected')throw outcome.reason;
            return outcome.value;
        });
        console.log(JSON.stringify({schema:'BKL046_R18_R2_INTEGRATED_PREPARE_V1',results,frozenFiles:frozen.files,
            descriptorRows:frozen.descriptorRows,productionPolicyInstalled:false,
            ephemeralCommonAndScientificReviews:true,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));""", """        const results=[];
        for(const row of frozen.descriptors) {
            const cases={};
            for(const mode of ['outsider','other-subject','other-operation','other-arb','wrong-scope','negative-arb']){
                cases[mode]=setup(row,common,stage,arb,rq,resources,mode);
            }
            const altered=setup(row,common,stage,arb,rq,resources,'changed-after-install');
            await assert.rejects(altered.owned.root.admitOnce(),/API_PROBE_PACKAGE_PIN_CHANGED/);
            altered.restore();
            await assert.rejects(altered.owned.root.admitOnce());
            assert.equal(altered.children.size,0);
            assert.equal(altered.activeReads(),0);
            assert(!fs.existsSync(path.join(altered.state,'active.json')));
            cases['changed-after-install']={stage:'admitOnce',reason:'API_PROBE_PACKAGE_PIN_CHANGED',
                restoredBytesStillRefused:true,childCount:0,leaseFilePresent:false};
            const control=setup(row,common,stage,arb,rq,resources);
            await start(control);
            assert(fs.existsSync(path.join(control.state,'active.json')));
            cases.valid={stage:'admitOnce',childCount:control.children.size,leaseFilePresent:true};
            results.push({operation:row.operation,cases});
        }
        const report={schema:'BKL046_R18_R2_REVIEW_REFUSAL_BEFORE_ADMISSION_V1',results,frozenFiles:frozen.files,
            descriptorRows:frozen.descriptorRows,productionPolicyInstalled:false,
            ephemeralCommonAndScientificReviews:true,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false};
        fs.writeFileSync(process.argv[2],JSON.stringify(report,null,2)+'\\n',{flag:'wx'});
        console.log(JSON.stringify(report));""")
(root / "banco.cjs").write_bytes(source.encode("utf-8"))
