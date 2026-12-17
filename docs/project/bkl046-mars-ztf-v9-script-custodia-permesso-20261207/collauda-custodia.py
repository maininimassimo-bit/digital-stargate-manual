from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE = Path(__file__).parent
O = Path("O:/")
native_package = O / "BKL051-F06-bootstrap-compose-v1/package"
pins = {
    "tools/scientific_transients/native_read_locks.py":"e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py":"ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/pixinsight/local_pilot/broker.py":"704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}
for leaf, pin in pins.items():
    assert sha256((native_package / leaf).read_bytes()).hexdigest() == pin
sys.path.insert(0,str(native_package))
from tools.scientific_transients.native_read_locks import NativeReadLocks, safe_path

handoff = runpy.run_path(str(HERE/"custodia.py"))
resolver_path = O/"BKL046-MARS-ZTF-V9-Impronta-Piano-Terminale-20261207/replica/risolvi.py"
resolver_raw = resolver_path.read_bytes()
assert sha256(resolver_raw).hexdigest()=="5ff6a9f5216ed08a5566b7f5541bf4b44f04b1265dc46f52111fe3ea1d9140e6"
assembler=runpy.run_path(str(HERE/"assembla.py"))
resolver={}
exec(compile(resolver_raw,str(resolver_path),"exec"),resolver)
static = (O/"BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207/candidato/piano-statico.json").read_bytes()
leaf = O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata"
geometry = (leaf/"geometria-coni.json").read_bytes()
material = (O/"BKL046-rendiconto-v293-preparazione/fonti/launcherInputs.json").read_bytes()
entry = (leaf/"candidata-pjsr.js").read_bytes()
expected = json.loads(static)
entry_hash = handoff["ENTRY_SHA256"]
operation = handoff["OPERATION"]
cases = []


def denied(fn, reason):
    try:
        fn()
    except ValueError as exc:
        assert str(exc) == reason, (reason,exc)
    else:
        raise AssertionError(reason)
    cases.append(reason)


with tempfile.TemporaryDirectory(prefix="v9-handoff-",dir=HERE) as name:
    root = Path(name)
    reservation = str(uuid4())
    work = root/reservation
    work.mkdir()
    admitted = dict(operation=operation,reservation=reservation,session=2,originalParentPid=os.getpid(),
                    activeSha256="a"*64,originalSha256="b"*64)
    prefix = r"\\.\pipe\BKL046-MARS-PIPE-"
    binding = {**admitted,"request":"testimone-v9","subjectSha256":expected["subjectSha256"],
               "entrySha256":entry_hash,"descriptorSha256":resolver["DESCRIPTOR"],"nonce":uuid4().hex,
               "workRoot":work.as_posix(),"endpoint":prefix+uuid4().hex,"xspdEndpoint":prefix+uuid4().hex,
               "profileSlot":221,"orientation":{field:dict(transform="flipY",pixelCenterOffset=0.5,maxArcsec=0.01)
                                                for field in ("Orion","M20")},
               "invocations":{"Orion":"orion-fixture","M20":"m20-fixture"}}
    node = Path(sys.executable).parents[1]/"node/bin/node.exe"
    signer = """
const fs=require("node:fs"), c=require("node:crypto");
const row=JSON.parse(fs.readFileSync(0,"utf8"));
const bytes=Buffer.from(row.message,"base64");
if(row.command==="sign"){
    const keys=c.generateKeyPairSync("ed25519");
    console.log(JSON.stringify({key:keys.publicKey.export({type:"spki",format:"der"}).toString("base64"),
        signature:c.sign(null,bytes,keys.privateKey).toString("base64")}));
}else{
    const key=c.createPublicKey({key:Buffer.from(row.key,"base64"),type:"spki",format:"der"});
    console.log(JSON.stringify(c.verify(null,bytes,key,Buffer.from(row.signature,"base64"))));
}
"""
    def signature(command,value,**kwargs):
        from base64 import b64encode
        request=dict(command=command,message=b64encode(value).decode("ascii"),**kwargs)
        run=subprocess.run([str(node),"-e",signer],input=json.dumps(request),text=True,
                           check=True,capture_output=True,timeout=10)
        return json.loads(run.stdout)
    authorized = handoff["encode"](binding)
    signed=signature("sign",authorized)
    live=True
    storage=True
    def resolve(row):
        return resolver["resolve"](static,geometry,material,admitted=admitted,run_binding=row,
            verify_signed_launch=lambda candidate:signature("verify",handoff["encode"](candidate),**signed),
            verify_paths=lambda directory,inputs,outputs:directory==work.as_posix() and len(inputs)==8 and len(outputs)==10)
    def prepare(**changes):
        config=dict(admitted=admitted,signed_binding=binding,pjsr=entry,resolve=resolve,safe_path=safe_path,
            lock_files=NativeReadLocks,assert_live=lambda:live,verify_storage=lambda directory,identity:storage and directory==work)
        return handoff["PreparedHandoff"](**(config|changes))
    denied(lambda:prepare(pjsr=entry+b"\n"),"ZTF_HANDOFF_ENTRY_BYTES")
    denied(lambda:prepare(signed_binding={**binding,"request":"foreign"}),"ZTF_PLAN_AUTHORITY")
    staging=prepare()
    try:
        denied(prepare,"ZTF_HANDOFF_EXISTING")
        live=False
        denied(staging.handoff_receipt,"ZTF_HANDOFF_ADMISSION_LOST")
        live=True
        storage=False
        denied(staging.handoff_receipt,"ZTF_HANDOFF_STORAGE_DRIFT")
        storage=True
        denied(staging.verify_before_launch,"ZTF_SCRIPT_CUSTODY_REQUIRED")
        handoff_receipt=staging.handoff_receipt()
        host=HERE/"host-testimone.js"
        confirmation=dict(endpoint=prefix+sha256(("BKL046-ZTF-HANDOFF:"+binding["nonce"]).encode("ascii")).hexdigest()[:32],
                          receiptSha256="a"*64)
        startup,script_pins=assembler["build"](entry=leaf/"candidata-pjsr.js",
            handoff=O/"BKL046-MARS-ZTF-V9-Handoff-PJSR-20261207/handoff.js",
            confirmer=O/"BKL046-MARS-ZTF-V9-Conferma-Padre-20261207/conferma.js",
            host=host,reviewed_host_sha256="99c6056b63578cdc66247c679862e4504a5a521871d8522477949fe2ef703e3f",
            receipt=handoff_receipt,confirmation=confirmation,nonce=binding["nonce"])
        denied(lambda:staging.stage_startup(startup+b" ",script_pins["startupScriptSha256"],NativeReadLocks),
               "ZTF_SCRIPT_CUSTODY_PIN")
        staging.stage_startup(startup,script_pins["startupScriptSha256"],NativeReadLocks)
        denied(lambda:staging.stage_startup(startup,script_pins["startupScriptSha256"],NativeReadLocks),
               "ZTF_SCRIPT_CUSTODY_ORDER")
        pins=staging.verify_before_launch()
        assert pins["startupScriptSha256"]==sha256((work/"avvio-native.js").read_bytes()).hexdigest()
        assert set(pins)=={"entrySha256","bindingSha256","resolvedPlanSha256","root","startupScriptSha256"} and pins["root"]==work.as_posix()
        assert pins["entrySha256"]==sha256(entry).hexdigest()
        assert pins["bindingSha256"]==sha256(authorized).hexdigest()
        assert pins["resolvedPlanSha256"]==sha256((work/"piano-risolto.json").read_bytes()).hexdigest()
        child_code = """import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1])
names=('candidata-pjsr.js','piano-firmato.json','piano-risolto.json','avvio-native.js')
print(json.dumps([hashlib.sha256((root/name).read_bytes()).hexdigest() for name in names]),flush=True)
input()
"""
        denied(lambda:staging.create_original(lambda _:False,None),"ZTF_HANDOFF_PERMIT")
        child=staging.create_original(lambda offered:offered==pins,lambda directory:subprocess.Popen(
            [sys.executable,"-I","-S","-B","-c",child_code,str(directory)], stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True))
        try:
            assert json.loads(child.stdout.readline())==[pins[key] for key in ("entrySha256","bindingSha256","resolvedPlanSha256","startupScriptSha256")]
            write_probe = """import ctypes,sys
from ctypes import wintypes
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p]
kernel.CreateFileW.restype=wintypes.HANDLE
kernel.CloseHandle.argtypes=[wintypes.HANDLE]
for path in sys.argv[1:]:
    handle=kernel.CreateFileW(path,0x40000000,7,None,3,0,None)
    if handle==ctypes.c_void_p(-1).value:
        print(ctypes.get_last_error())
    else:
        kernel.CloseHandle(handle)
        print('open')
"""
            blocked = subprocess.run([sys.executable,"-I","-S","-B","-c",write_probe,
                *(str(work/name) for name in ("candidata-pjsr.js","piano-firmato.json","piano-risolto.json","avvio-native.js"))],
                capture_output=True,check=True,text=True,timeout=10)
            assert blocked.stdout.splitlines()==["32","32","32","32"],blocked.stdout
            denied(lambda:staging.release_after_exit(child),"ZTF_HANDOFF_ORIGINAL_EXIT_UNPROVEN")
            denied(staging.abandon_before_launch,"ZTF_HANDOFF_ABANDON_ORDER")
            denied(lambda:staging.create_original(None,None),"ZTF_HANDOFF_LAUNCH_ORDER")
        finally:
            child.communicate("\n",timeout=10)
            staging.release_after_exit(child)
        assert child.returncode==0
        with (work/"avvio-native.js").open("r+b"):
            pass
    finally:
        if staging._state=="READY":
            staging.abandon_before_launch()
print(json.dumps(dict(cases=cases,pins=pins,observedChildRead=True,writerDeniedWhileChildAlive=True,
                      writeOpenAfterExit=True,fixtureSigner="Ed25519 laboratory ephemeral",canonicalAdmissionRequested=False,
                      pixInsightStarted=False,scientificClosures=0),indent=2))
