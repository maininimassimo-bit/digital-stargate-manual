from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
build=runpy.run_path(str(HERE/"assembla.py"))
pjsr=O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/candidata-pjsr.js"
handoff=O/"BKL046-MARS-ZTF-V9-Handoff-PJSR-20261207/handoff.js"
confirmer=O/"BKL046-MARS-ZTF-V9-Conferma-Padre-20261207/conferma.js"
host=HERE/"host-testimone.js"
host_pin="99c6056b63578cdc66247c679862e4504a5a521871d8522477949fe2ef703e3f"
scope_operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
descriptor="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"
entry_sha=build["ENTRY_PIN"]
prefix=r"\\.\pipe\BKL046-MARS-PIPE-"
cases={}


def wire(data):
    return json.dumps(data,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))


def digest(raw):
    return sha256(raw.encode("ascii") if isinstance(raw,str) else raw).hexdigest()


def rejects(name,fn,error):
    try:
        fn()
    except ValueError as exc:
        assert str(exc)==error,(name,exc)
    else:
        raise AssertionError(name)
    cases[name]=error


with tempfile.TemporaryDirectory(prefix="v9-script-",dir=HERE) as name:
    reservation=str(uuid4())
    work=Path(name)/reservation
    work.mkdir()
    nonce=uuid4().hex
    endpoint=prefix+digest("BKL046-ZTF-HANDOFF:"+nonce)[:32]
    scope=dict(operation=scope_operation,reservation=reservation,request="testimone-v9",session=2,
               subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9")
    binding={**scope,"entrySha256":entry_sha,"workRoot":work.as_posix(),"descriptorSha256":descriptor,
             "nonce":nonce,"endpoint":prefix+uuid4().hex,"xspdEndpoint":prefix+uuid4().hex,
             "profileSlot":221,"invocations":{"Orion":"orion-fixture","M20":"m20-fixture"}}
    plan=dict(scope=scope,signedBindingSha256=digest(wire(binding)),launchDescriptorSha256=descriptor,nonce=nonce,
              endpoint=binding["endpoint"],xspdEndpoint=binding["xspdEndpoint"],
              xspd=dict(directory=work.as_posix()+"/",reservation=reservation,slot=221),
              fields={name:dict(invocation=invocation) for name,invocation in binding["invocations"].items()})
    receipt=dict(entrySha256=entry_sha,bindingSha256=digest(wire(binding)),
                 resolvedPlanSha256=digest(wire(plan)),root=work.as_posix())
    proof={**receipt,"descriptorSha256":descriptor,"nonce":nonce}
    request=wire(dict(schema="BKL046_ZTF_HANDOFF_REQUEST_V1",scope=scope,proof=proof))
    reply=wire(dict(schema="BKL046_ZTF_HANDOFF_ACCEPTED_V1",requestSha256=digest(request),token="a"*64))
    confirmation=dict(endpoint=endpoint,receiptSha256=digest(reply))
    live=dict(endpoint=prefix+digest("BKL046-ZTF-LIVE-R4:"+nonce)[:32],tokenSha256=digest("b"*64))
    args=dict(live=HERE/"ammissione.js",live_admission=live,occupied_endpoints=(binding["endpoint"],binding["xspdEndpoint"]),entry=pjsr,handoff=handoff,confirmer=confirmer,host=host,reviewed_host_sha256=host_pin,
              receipt=receipt,confirmation=confirmation,nonce=nonce)
    fn=build["build"]
    raw,pins=fn(**args)
    assert fn(**args)==(raw,pins) and digest(raw)==pins["startupScriptSha256"]
    assert raw.count(pjsr.read_bytes())==1 and raw.count(handoff.read_bytes())==1 and raw.count(confirmer.read_bytes())==1
    rejects("aliasedLive",lambda:fn(**(args|{"occupied_endpoints":(live["endpoint"],)})),"ZTF_SCRIPT_LIVE_ADMISSION")
    rejects("changedLiveEndpoint",lambda:fn(**(args|{"live_admission":{**live,"endpoint":prefix+"0"*32}})),"ZTF_SCRIPT_LIVE_ADMISSION")
    script=work/"avvio-native.js"
    script.write_bytes(raw)
    inputs={"candidata-pjsr.js":pjsr.read_bytes(),"piano-firmato.json":wire(binding).encode("ascii"),
            "piano-risolto.json":wire(plan).encode("ascii")}
    for file,data in inputs.items():
        (work/file).write_bytes(data)
    rejects("wrongHostPin",lambda:fn(**(args|{"reviewed_host_sha256":"0"*64})),"ZTF_SCRIPT_SOURCE_PIN")
    indirect=work/"indirect.js"
    indirect.write_bytes(b'#include "outside.js"\n')
    rejects("unpinnedInclude",lambda:fn(**(args|{"host":indirect,"reviewed_host_sha256":digest(indirect.read_bytes())})),
            "ZTF_SCRIPT_INDIRECT_SOURCE")
    rejects("differentConfirmationEndpoint",lambda:fn(**(args|{"confirmation":{**confirmation,"endpoint":prefix+"0"*32}})),
            "ZTF_SCRIPT_CONFIRMATION")
    rejects("foreignVolume",lambda:fn(**(args|{"receipt":{**receipt,"root":receipt["root"].replace("O:","K:",1)}})),
            "ZTF_SCRIPT_ROOT")
    node=sys.argv[1]
    fixture=dict(endpoint=endpoint,live=live["endpoint"],request=request,reply=reply,admission=True,reservation=reservation,script=str(script))

    def observe(name,expected,contacts,input_calls,**changes):
        process=subprocess.run([node,str(HERE/"testimone-avvio.cjs")],input=wire(fixture|changes),
                               capture_output=True,text=True,timeout=10,check=True)
        data=json.loads(process.stdout)
        assert data["error"]==expected and data["contacts"]==data["closed"]==contacts, (name,data)
        assert data["inputChecks"]==input_calls, (name,data)
        if name=="verifiedStartup":
            assert data["pulses"]==["check","check","check","close"],data
        if name=="liveReceiptChanged":
            assert data["pulses"]==["check"],data
        cases[name]=data

    observe("verifiedStartup","ZTF_PJSR_ENTRY_ADMISSION",2,1)
    observe("changedReceipt","ZTF_HANDOFF_CONFIRMATION_RECEIPT_PIN",1,0,reply=reply+" ")
    observe("liveReceiptChanged","ZTF_HANDOFF_ADMISSION",2,0,liveInvalid=True)
    observe("admissionLost","ZTF_HANDOFF_ADMISSION",1,0,admission=False)
    for name,file in (("bindingChanged","piano-firmato.json"),("resolvedPlanChanged","piano-risolto.json"),
                      ("libraryChanged","candidata-pjsr.js")):
        (work/file).write_bytes(inputs[file]+b" ")
        observe(name,"ZTF_HANDOFF_FILE_PIN:"+file,2 if name=="libraryChanged" else 0,0)
        (work/file).write_bytes(inputs[file])

print(json.dumps(dict(cases=cases,artifactPins=pins,deterministicSameInputs=True,
                      composedActualPjsrSources=True,hostAndFileApisSimulated=True,
                      nativeAdmissions=0,pixInsightStarted=False,scientificClosures=0),indent=2))
