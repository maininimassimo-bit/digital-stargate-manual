"""Compose the PJSR entry and exercise it with the existing named-pipe supervisor."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
O=Path("O:/")
BASE=O/"BKL046-MARS-ZTF-XSPD-Transport-PJSR-20261207"
CANDIDATE=O/"BKL046-MARS-ZTF-SPFC-Profilo-Catena-v7-20261207/candidata"


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(text,before,after):
    if text.count(before)!=1:
        raise ValueError(f"Anchor differs: {before!r}")
    return text.replace(before,after)


root=Path(sys.argv[1])
read(BASE/"prepara.py","0749f245261021ae777431d2eef32bd5d531e8afd2c7542ba0e76f77c6550316")
read(BASE/"trasporto.js","932c099ff9f4d12636bfb8917424fd426e82de1d5561ee0bd1ac49421173d0c7")
saved=sys.argv
try:
    sys.argv=[str(BASE/"prepara.py"),str(root)]
    runpy.run_path(str(BASE/"prepara.py"))
finally:
    sys.argv=saved
combined=read(CANDIDATE/"candidata-pjsr.js","7f88b6ada7bab3ab260c9a21558163a7cb8ce66b213c88033fd5a7931d9fab52")
for part in (root/"profilo.js",root/"esporta.js",root/"trasporto.js",HERE/"ingresso.js"):
    combined+=b"\n"+part.read_bytes()
(root/"candidata-pjsr.js").write_bytes(combined)
for name,pin in {
 "geometria-coni.json":"16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740",
 "riferimento-orientamento.json":"f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725",
}.items():
    (root/name).write_bytes(read(CANDIDATE/name,pin))
base=(root/"ponte.cjs").read_text(encoding="utf-8")
begin=base.index("class SandboxFile")
end=base.index("const pjsr=vm.createContext",begin)
fake_file=base[begin:end]
transport_begin=base.index('const {bindZtfSpectralExports}=')
transport_end=base.index('const channel=bindZtfXspdSupervisor',transport_begin)
fake_filter=base[transport_begin:transport_end]
# Retain the real fixture paths and the fake FilterManager. The scientific fixture below supplies the plan.
plan_begin=fake_filter.index("const scope=")
plan_end=fake_filter.index("const lookup=",plan_begin)
fake_filter=fake_filter[:plan_begin]+fake_filter[plan_end:]
js=read(CANDIDATE/"collauda.cjs","f8a0af311deceb33fa2f11cf7693c17cd84c8a0e2b5b1f6726ecdafd112303f0").decode().replace("\r\n","\n")
js=js[:js.index('const xspdCases=')]
a=js.index('const {execFileSync}')
b=js.index('const packaged=',a)
js=js[:a]+'''
const [directory,scenario,endpoint]=process.argv.slice(2);
const accepted=[];
'''+fake_file+'''
const context=require("node:vm").createContext({File:SandboxFile,DataType_ByteArray:1,
    ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
'''+js[b:]
js=once(js,'        return data;\n    }','''
        if(size>4 && data[0]===123) {
            const value=JSON.parse(data.toString("ascii"));
            if(value.result && value.result.exportPin) accepted.push(value.result.exportPin.objectId);
        }
        return data;
    }'''.strip("\n"))
js=once(js,'function simulate(mode) {',fake_filter.replace('mode==="qeDrift"','scenario==="qeDrift"')+'\nfunction simulate(mode) {')
js=once(js,'reservation:"5e655438-47bd-4c89-b728-a9009e805bbb",session:1','reservation,session:2')
js=once(js,'nonce:"b".repeat(32),launchDescriptorSha256:sha("fixture"),endpoint:"fixture-endpoint",',
        'nonce:"3".repeat(32),launchDescriptorSha256:"2".repeat(64),endpoint:"fixture-endpoint",xspdEndpoint:endpoint,'
        'xspd:{slot:221,reservation,directory:prefix,fragment,fragmentSha256:hashBytes(io.read(fragment))},')
js=once(js,'return {counters,execute:bindZtfPjsrAttempt(plan,host,parent)};',
        'return {counters,execute:context.bindZtfPjsrEntry(plan,host,parent,{io,FilterManager:Filter,'
        'openLocalPipe:lib.openLocalPipe,remainsIsolated:(slot,id)=>slot===221&&id===reservation})};')
js=once(js,'for(const field of ["Orion","M20"])\n        plan.fields[field]={invocation:field+"-invocation",',
        'for(const field of ["Orion","M20"])\n        plan.fields[field]={invocation:field.toLowerCase()+"-fixture",')
js+='''
const fixture=simulate("entry");
let status="accepted";
try{
    assert.equal(fixture.execute().m20,"NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING");
    assert.equal(fixture.counters.pipeSends,5);
    assert.throws(fixture.execute,{message:"ZTF_PJSR_ENTRY_REPLAY"});
}catch(error){
    status=error.message;
}
if(scenario!=="ordinary"){
    assert.deepEqual(fixture.counters.calls,["Gaia","SPFC:Orion","MGC:Orion","apply:Orion","SPFC:M20"]);
    assert.equal(fixture.counters.pipeSends,3);
}
process.stdout.write(JSON.stringify({status,accepted})+"\\n");
'''
(root/"ponte.cjs").write_bytes(js.encode())


p=root/"collauda.py"
py=p.read_text(encoding="utf-8").replace('subjectSha256="1"*64','subjectSha256="4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"')
py=once(py,'                if not connection.poll(5):','''
                try:
                    pending=connection.poll(5)
                except BrokenPipeError:
                    witness.wait(timeout=5)
                    raise RuntimeError(witness.stdout.read().decode("utf-8","replace"))
                if not pending:'''.strip("\n"))
p.write_bytes(py.encode())
