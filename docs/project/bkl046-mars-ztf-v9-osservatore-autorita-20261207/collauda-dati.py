"""Prepare the full v9 scientific parent with the actual eight storage inputs held."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import ctypes as ct
from ctypes import wintypes as w
import json
import os
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent/'launcher'
O=Path("O:/")
NODE=sys.argv[1]
sys.path.insert(0,str(HERE))
from conferma import OPERATION,PIPE_PREFIX,wire
from custodia import PreparedHandoff,ENTRY_SHA256,encode
from custodia_ingressi import HeldInputs
from fonte_r4 import ProcessWitness,kernel,ReadAuthority,identity
from padre_scientifico import ScientificParent
from materiale_osservatore import bind_prepared_observation
from tentativo import execute_admitted_parent

native=O/"BKL051-F06-bootstrap-compose-v1/package"
native_sources={
    "tools/scientific_transients/native_read_locks.py":"e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py":"ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/pixinsight/local_pilot/broker.py":"704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}
for leaf,expected_pin in native_sources.items():
    assert sha256((native/leaf).read_bytes()).hexdigest()==expected_pin
sys.path.insert(0,str(native))
from tools.scientific_transients.native_read_locks import NativeReadLocks,_WindowsFiles,safe_path

def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=Path(path).read_bytes()
    assert digest(raw)==pin,(path,digest(raw))
    return raw


def namespace(path,pin,*args):
    raw=read(path,pin)
    result={"__name__":"scientific_fixture"}
    previous=sys.argv
    try:
        if args:
            sys.argv=[previous[0],*(str(arg) for arg in args)]
        exec(compile(raw,str(path),"exec"),result)
    finally:
        sys.argv=previous
    return result


resolver=namespace(O/"BKL046-MARS-ZTF-V9-Impronta-Piano-Terminale-20261207/replica/risolvi.py",
                   "5ff6a9f5216ed08a5566b7f5541bf4b44f04b1265dc46f52111fe3ea1d9140e6")
entry_base=O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata"
entry=entry_base/"candidata-pjsr.js"
static_path=O/"BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207/candidato/piano-statico.json"
static=read(static_path,resolver["STATIC"])
geometry=read(entry_base/"geometria-coni.json",resolver["GEOMETRY"])
material=read(O/"BKL046-rendiconto-v293-preparazione/fonti/launcherInputs.json",resolver["MATERIAL"])
xspd=namespace(HERE/"verifica-xspd.py","a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078")
props=namespace(HERE/"proprieta.py","c1ee5c5c35f70bf71203f47119bfa24210369cd768f2ae5098d8cb875a5a86aa")
reader=namespace(O/"BKL046-MARS-ZTF-XISF-custodia-20261204/verifica.py",
    "4b947a5414c60eb3dd84121a82da392146531fd4162696f73b952a0ec9206cad",
    O,O/"BKL046-ACS-WFC-runtime-7.2.0",HERE,HERE,HERE)
reader["ROOT"]=Path("U:/coordinatore-r4-bkl046")
parse,_=reader["product_parser"]()
terminal=namespace(O/"BKL046-MARS-ZTF-riscontro-terminale-M20-20261204/verifica.py",
    "09cd6504a8cf95da87d07015c5ce1e82cf1aebe8f06d9d22068752cc356b265c",O,O,O,HERE)
schema=dict(json.loads(static))

def creation(handle):
    values=[w.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in values)):
        raise ct.WinError(ct.get_last_error())
    return values[0].dwHighDateTime<<32|values[0].dwLowDateTime


def signed_fixture(record):
    js="""
const fs=require('node:fs'),crypto=require('node:crypto');
const row=JSON.parse(fs.readFileSync(0,'utf8'));
const bytes=Buffer.from(row.raw,'base64');
if(!row.key){
  const pair=crypto.generateKeyPairSync('ed25519');
  console.log(JSON.stringify({key:pair.publicKey.export({format:'der',type:'spki'}).toString('base64'),
      signature:crypto.sign(null,bytes,pair.privateKey).toString('base64')}));
}else{
  const key=crypto.createPublicKey({key:Buffer.from(row.key,'base64'),format:'der',type:'spki'});
  console.log(JSON.stringify(crypto.verify(null,bytes,key,Buffer.from(row.signature,'base64'))));
}
"""
    def execute(value,**signature):
        row=json.dumps(dict(raw=b64encode(encode(value)).decode("ascii"),**signature))
        result=subprocess.run([NODE,"-e",js],input=row,text=True,capture_output=True,check=True,timeout=10)
        return json.loads(result.stdout)
    signature=execute(record)
    return lambda value:execute(value,**signature) is True


def model_statistics(raw):
    _,pixels=parse(raw)
    np=reader["np"]
    assert np.isfinite(pixels).all() and pixels.shape==(3080,3072)
    return dict(width=3072,height=3080,minimum=float(pixels.min()),maximum=float(pixels.max()),
        negative=int((pixels<0).sum()),positive=int((pixels>0).sum()),zero=int((pixels==0).sum()))


def check(base):
    reservation,nonce=str(uuid4()),uuid4().hex
    root=base/reservation
    root.mkdir()
    sid=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(sid))
    guard_process=subprocess.Popen([NODE,"-e","process.stdin.resume()"],stdin=subprocess.PIPE)
    keeper=ProcessWitness(guard_process.pid,creation(guard_process._handle),sid.value)
    kernel.GetCurrentProcess.restype=w.HANDLE
    parent=ProcessWitness(os.getpid(),creation(kernel.GetCurrentProcess()),sid.value)
    held=None
    prepared=None
    science=None
    try:
        active=encode(dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
            reservation=reservation,coordinatorPid=guard_process.pid))
        original=encode(dict(pid=parent.pid,callerPid=os.getppid(),creationFiletime=parent.creation))
        records=dict(zip(("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"),
            (active,active,original),strict=True))
        for name,raw in records.items():
            (base/name).write_bytes(raw)
        authority=ReadAuthority(base,directory_id=identity(base,directory=True),reservation=reservation,
            original=parent,guardian=keeper,caller_pid=os.getppid(),record_pins={k:digest(v) for k,v in records.items()})
        admitted=authority.read()
        material_row=json.loads(material)
        fragment=read(xspd["SOURCE"],xspd["FRAGMENT"])
        (root/"ztf-fragment.xspd").write_bytes(fragment)
        rows=[dict(path=schema["fields"][field]["inputFits"],bytes=schema["fields"][field]["reference"]["input"]["byteLength"],
                sha256=schema["fields"][field]["inputFitsSha256"]) for field in ("Orion","M20")]
        rows.append(dict(path=(root/"ztf-fragment.xspd").as_posix(),bytes=len(fragment),sha256=xspd["FRAGMENT"]))
        rows.extend({"path":"U:/coordinatore-r4-bkl046/Gaia-DR3-SP-PixInsight-small-1.0.0/"+it["name"],
            "bytes":it["bytes"],"sha256":it["sha256"]} for it in material_row["gaia"])
        mars=material_row["mars"]
        rows.append(dict(path="U:/coordinatore-r4-bkl046/MARS-DR2-download/"+mars["name"],
                         bytes=mars["bytes"],sha256=mars["sha256"]))
        api=_WindowsFiles()
        live=lambda:authority.read()==admitted
        held=HeldInputs(rows,safe_path=safe_path,api=api,live=live)
        held.acquire()
        assert held.read_matching(rows[0]["path"],rows[0]["sha256"],80*1024**2)==Path(rows[0]["path"]).read_bytes()
        denied=[]
        for attempted,reason in (
            (lambda:held.read_matching(rows[0]["path"],rows[0]["sha256"],512),"ZTF_INPUT_READ_SIZE"),
            (lambda:held.check_matching(rows[0]["path"],"0"*64),"ZTF_INPUT_NOT_PINNED")):
            try:
                attempted()
            except ValueError as exc:
                assert str(exc)==reason
                denied.append(reason)
            else:
                raise AssertionError(reason)
        binding={**admitted,"request":"testimone-padre-scientifico","subjectSha256":schema["subjectSha256"],
            "entrySha256":ENTRY_SHA256,"descriptorSha256":resolver["DESCRIPTOR"],"nonce":nonce,"workRoot":root.as_posix(),
            "xspdEndpoint":PIPE_PREFIX+uuid4().hex,"endpoint":PIPE_PREFIX+uuid4().hex,"profileSlot":221,
            "orientation":{field:dict(transform="flipY",pixelCenterOffset=0.5,maxArcsec=0.01) for field in ("Orion","M20")},
            "invocations":{"Orion":"orion-fixture","M20":"m20-fixture"}}
        verify_signed=signed_fixture(binding)
        def resolve(candidate):
            return resolver["resolve"](static,geometry,material,admitted=admitted,run_binding=candidate,
                verify_signed_launch=verify_signed,verify_paths=lambda directory,inputs,outputs:
                    directory==root.as_posix() and len(inputs)==len(rows) and all(held.check_matching(item["path"],item["sha256"])
                        for item in inputs) and all(Path(name).parent==root and not Path(name).exists() for name in outputs))
        prepared=PreparedHandoff(admitted=admitted,signed_binding=binding,pjsr=read(entry,ENTRY_SHA256),resolve=resolve,
            safe_path=safe_path,lock_files=NativeReadLocks,assert_live=live,
            verify_storage=lambda directory,old:directory==root and identity(root,directory=True)==old)
        plan=json.loads((root/"piano-risolto.json").read_bytes())
        profile_directory=Path(os.environ["APPDATA"])/"Pleiades"
        science=ScientificParent(profile_directory=profile_directory,plan=plan,custody=prepared,inputs=held,admitted=admitted,read_live=authority.read,
            api=api,safe_path=safe_path,lock_files=NativeReadLocks,spectral_verifier=xspd,spfc_properties=props,
            fits=reader["fits"],np=reader["np"],WCS=reader["WCS"],parse_xisf=parse,
            verify_orion=lambda slot,**kwargs:reader["verify_orion_product"](slot,parse=parse,**kwargs),
            read_model=model_statistics,factory_catalog=read(xspd["INSTALLED"],xspd["FACTORY"]),
            permit_m20=lambda _:False,review_console=lambda *_:None,verify_diagnostic=lambda *_:False,
            verify_terminal=terminal["verify_terminal"],seconds=15)
        host=HERE/"host_nativo.js"
        recorded_binding=wire(binding)
        recorded_plan=wire(plan)
        observed=[]
        def independent(*,binding_pin):
            return bind_prepared_observation(work=root,admitted=admitted,read_live=authority.read,
                binding_sha256=binding_pin,verify_plan=lambda actual,resolved:
                    actual==recorded_binding and resolved==recorded_plan)
        class DeniedAuthority:
            prepared=None
            refusals=0
            def bind_prepared_start(self,read):
                self.prepared=read
                return True
            def authorize_start(self,request):
                assert self.prepared()==request
                assert request["profileSlot"]==221 and request["slot"]==1
                evidence=independent(binding_pin=request["bindingSha256"])()
                assert evidence==request
                observed.append(evidence["startupScriptSha256"])
                try:
                    independent(binding_pin="0"*64)()
                except ValueError as exc:
                    assert str(exc)=="ZTF_OBSERVER_PREPARED_PLAN"
                    denied.append(str(exc))
                else:
                    raise AssertionError("Wrong bound plan accepted")
                self.refusals+=1
                return None
            def consume_start(self,*_):
                raise AssertionError("Unexpected permit consumption")
        signer=DeniedAuthority()
        try:
            execute_admitted_parent(science,parent,signer,node=NODE,
                title="fixture gate",window_class="fixture gate",seconds=8)
        except ValueError as exc:
            assert str(exc)=="ZTF_HANDOFF_PERMIT"
            denied.append(str(exc))
        else:
            raise AssertionError("Start gate bypass")
        assert signer.refusals==1
        app=science.application
        stage=prepared.verify_before_launch()
        compiled=(root/"avvio-native.js").read_bytes()
        assert host.read_bytes() in compiled
        assert b'"nativeProfile":'+encode(science._profile.startup_pin()) in compiled
        assert b'const runtime=Object.create(host.runtime,{remainsIsolated:{value:remainsIsolated}});' in compiled
        assert app.process is None and (root/"avvio-native.js").is_file()
        return dict(host=os.environ["COMPUTERNAME"],actualInputPins=len(rows),actualInputBytes=sum(row["bytes"] for row in rows),
            actualScientificHandlers=True,nativeHostCompiled=True,profileGuardCompiled=True,verifiedStartupSha256=stage["startupScriptSha256"],observerRecompiledExactScript=observed==[stage["startupScriptSha256"]],
            negativeControls=denied,
            processStarted=False,pixInsightStarted=False,nativeAdmission=False,registryIsolated=True)
    finally:
        if science is not None and science.native_launch is not None:
            science.native_launch.abandon_before_launch()
        if prepared is not None:
            prepared.abandon_before_launch()
        if held is not None:
            held.abandon_before_launch()
        guard_process.stdin.close()
        guard_process.wait(timeout=5)
        parent.close()
        keeper.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="v9-scientific-parent-",dir=HERE.parent) as name:
        result=check(Path(name))
    print(json.dumps(result,indent=2))