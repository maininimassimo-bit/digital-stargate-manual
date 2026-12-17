from hashlib import sha256
from pathlib import Path
import shutil

O=Path("O:/")
root=O/"BKL046-MARS-ZTF-V9-Handoff-PJSR-20261207"
source=O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata"
replica=root/"replica"
shutil.copytree(source,replica)
p=replica/"ponte.cjs"
raw=p.read_bytes()
assert sha256(raw).hexdigest()=="40c944f684beaff7c579102e9981678498a77a7a241b743dd0ad0f7701f7cc91"
src=raw.decode().replace("\r\n","\n")
def edit(before,after):
    global src
    if src.count(before)!=1:
        raise ValueError(f"Fixture seam differs: {before}")
    src=src.replace(before,after)

edit('const lib=context.MarsZtfComponents;', '''const bridge=fs.readFileSync(path.join(__dirname,"..","handoff.js"),"utf8");
require("node:vm").runInContext(bridge,context);
context.FileInfo=class {constructor(name){this.size=fs.statSync(name).size;}};
context.File.readFile=name=>fs.readFileSync(name);
context.CryptographicHash=class {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
};
const lib=context.MarsZtfComponents;''')
edit('    const plan={scope,nonce:','''    const descriptor="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7";
    const terminalEndpoint=endpoint.slice(0,-32)+crypto.randomBytes(16).toString("hex");
    const plan={scope,nonce:''')
edit('launchDescriptorSha256:"2".repeat(64),endpoint:"fixture-endpoint"','launchDescriptorSha256:descriptor,endpoint:terminalEndpoint')
edit('        assertPinnedInputs(){','        assertAuthorizedHandoff(scope,proof){return proof.bindingSha256===plan.signedBindingSha256 && proof.root===prefix.slice(0,-1);},\n        assertPinnedInputs(){')
edit('    return {counters,execute:context.bindZtfPjsrEntry(plan,host,parent,{io,FilterManager:Filter,openLocalPipe:lib.openLocalPipe,remainsIsolated:(slot,id)=>slot===221&&id===reservation})};','''    const runtime={io,FilterManager:Filter,openLocalPipe:lib.openLocalPipe,remainsIsolated:(slot,id)=>slot===221&&id===reservation};
    const root=prefix.slice(0,-1);
    const binding={...scope,entrySha256:sha(packaged),workRoot:root,descriptorSha256:descriptor,
        nonce:plan.nonce,endpoint:plan.endpoint,xspdEndpoint:plan.xspdEndpoint,profileSlot:221,
        invocations:{Orion:plan.fields.Orion.invocation,M20:plan.fields.M20.invocation}};
    const byteBinding=JSON.stringify(binding);
    plan.signedBindingSha256=sha(byteBinding);
    const bytePlan=JSON.stringify(plan);
    const receipt={root,entrySha256:binding.entrySha256,
        bindingSha256:plan.signedBindingSha256,resolvedPlanSha256:sha(bytePlan)};
    const names={lib:path.join(root,"candidata-pjsr.js"),binding:path.join(root,"piano-firmato.json"),plan:path.join(root,"piano-risolto.json")};
    for(const [name,bytes] of [[names.lib,packaged],[names.binding,byteBinding],[names.plan,bytePlan]]) {
        fs.writeFileSync(name,bytes,{flag:"wx"});
    }
    if(scenario==="ordinary"){
        for(const [name,message,original] of [
            [names.binding,"ZTF_HANDOFF_FILE_PIN:piano-firmato.json",byteBinding],
            [names.plan,"ZTF_HANDOFF_FILE_PIN:piano-risolto.json",bytePlan],
            [names.lib,"ZTF_HANDOFF_FILE_PIN:candidata-pjsr.js",packaged],
        ]){
            fs.appendFileSync(name," ");
            assert.throws(context.bindCustodiedZtfHandoff(receipt,host,parent,runtime),{message});
            fs.writeFileSync(name,original);
        }
        assert.throws(context.bindCustodiedZtfHandoff(receipt,host,
            {...parent,assertAuthorizedHandoff:()=>false},runtime),{message:"ZTF_HANDOFF_ADMISSION"});
        assert.throws(context.bindCustodiedZtfHandoff(receipt,host,
            {...parent,assertCurrentAdmission:()=>false},runtime),{message:"ZTF_HANDOFF_ADMISSION"});
        assert.equal(counters.opened,0);
    }
    return {counters,execute:context.bindCustodiedZtfHandoff(receipt,host,parent,runtime)};''')
edit('message:"ZTF_PJSR_ENTRY_REPLAY"','message:"ZTF_HANDOFF_REPLAY"')
p.write_bytes(src.encode())

p=replica/"collauda.py"
raw=p.read_bytes()
assert sha256(raw).hexdigest()=="b8e351d43cff67c3e655426a87433208c87c9308ad3d1b51c7a713fde18d3ea5"
src=raw.decode().replace("\r\n","\n")
edit('localNamedPipe=True,kernelPeerIdentityChecked=True,exactPjsrReader=True,pjsrFileApiSimulated=True,',
     'localNamedPipe=True,kernelPeerIdentityChecked=True,exactPjsrReader=True,pjsrFileApiSimulated=True,\n'
     '         rejectedBeforePipe=["alteredBinding","alteredResolvedPlan","alteredLibrary","foreignParent","lostAdmission"],')
edit('descriptorSha256="2"*64','descriptorSha256="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"')
edit('assert finish in expected[mode]','assert finish in expected[mode], (mode,finish)')
p.write_bytes(src.encode())
