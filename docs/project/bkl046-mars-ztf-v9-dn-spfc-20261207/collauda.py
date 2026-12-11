"""Run the paired SPFC supervisor with the real v9 XSPD verifier and NTFS custody."""
from base64 import b64decode
from functools import partial
from io import BytesIO
from hashlib import sha256
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
R=O/"BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207/replica"
PREVIOUS=O/"BKL046-MARS-ZTF-V9-Supervisore-SPFC-20261207"
NODE=sys.argv[1]
fixture=PREVIOUS/"collauda.py"
assert sha256(fixture.read_bytes()).hexdigest()=="65010fd436b35a18be0fc2580e98cf29112b09c6cd0fcfcbc98ca2a36bb03b92"
cells=runpy.run_path(str(fixture))
stage,custody,api,safe=cells["stage"],cells["custody"],cells["api"],cells["safe"]
server,module=cells["server"],cells["module"]
kernel,peer,observe,LocalPipe=(cells[key] for key in ("kernel","peer","observe","LocalPipe"))
custody["ARTIFACTS"].update({"xspdBefore":("before-spfc.xspd",1024**2),"xspdAfter":("after-spfc.xspd",1024**2)})


def read(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    return raw


def load(path,pin):
    code={"__name__":"verified_spfc_profile","__file__":str(path)}
    exec(compile(read(path,pin),str(path),"exec"),code)
    return code


xspd=load(R/"xspd_custody.py","91059c8f37f32ad731b77560e4bd9ab2237eeb59221ba3576e915de4f07b417a")
verify=load(R/"verifica-xspd.py","a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078")
gate_module=runpy.run_path(str(HERE/"profilo_spfc.py"))
sys.path.insert(0,str(HERE))
from dn_spfc import VerifiedSpfcBaseline, compare
legacy=O/"BKL046-MARS-ZTF-XISF-custodia-20261204/verifica.py"
raw=read(legacy,"4b947a5414c60eb3dd84121a82da392146531fd4162696f73b952a0ec9206cad")
reader={"__name__":"dn_fixture"}
argv=sys.argv
try:
    sys.argv=[argv[0],str(O),str(O/"BKL046-ACS-WFC-runtime-7.2.0"),str(HERE),str(HERE),str(HERE)]
    exec(compile(raw,str(legacy),"exec"),reader)
finally:
    sys.argv=argv
reader["ROOT"]=Path("U:/coordinatore-r4-bkl046")
parse,namespace=reader["product_parser"]()
fits,np,WCS=(reader[key] for key in ("fits","np","WCS"))
factory=verify["INSTALLED"].read_bytes()
fragment=verify["SOURCE"].read_bytes()
samples={key:b64decode(value) for key,value in verify["fixture"](factory,fragment).items()}
subject="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9"
descriptor="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"
bundle=O/"BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207/candidato/piano-statico.json"
static=json.loads(read(bundle,"974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"))


def attempt(mode,base):
    root=base/str(uuid4())
    root.mkdir()
    sid=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(sid))
    scope=dict(operation=cells["cells"]["FAMILY"],reservation=root.name,session=sid.value,request="testimone-spfc-xspd")
    nonce=uuid4().hex
    domain={**scope,"subjectSha256":subject,"descriptorSha256":descriptor,"nonce":nonce}
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    input_pins={field:static["fields"][field]["inputFitsSha256"] for field in invocations}
    pinned={}
    connection=None
    witness=None
    supervisor={}
    baselines={}
    listeners={}
    verified=[]
    sources={}
    sources_by_field={}
    for field in invocations:
        path=Path(static["fields"][field]["inputFits"])
        source=read(path,input_pins[field])
        with fits.open(BytesIO(source),checksum=True,memmap=False) as stack:
            pixels=stack[0].data.astype("<f4",copy=True)
            header=stack[0].header.copy()
        if field=="Orion" and mode=="pixelChanged":
            y,x=np.argwhere(pixels!=0)[0]
            pixels[y,x]=np.nextafter(pixels[y,x],np.float32(1))
        if field=="Orion" and mode=="wcsChanged":
            header["CRVAL1"]+=0.0001
        raw=reader["fixture_data"](header,pixels.tobytes(),namespace)
        baseline_raw=cells["cells"]["gen"]["fixture"](raw,"inline",cells["cells"]["terms"])
        sources_by_field[field]=root/(field+"-baseline.xisf")
        sources_by_field[field].write_bytes(baseline_raw)
    for name in ("regenerated","altered"):
        out=root/(name+".xspd")
        out.write_bytes(samples[name])
        sources[name]=str(out)

    def alive():
        witness.check()
        pid=w.ULONG()
        return bool(peer(connection.fileno(),ct.byref(pid))) and pid.value==witness.pid

    def register(slot,role,identity):
        pinned[slot["field"],role]=identity

    owner=custody["HeldArtifacts"](root,scope=scope,invocations=invocations,safe_path=safe,api=api,
        assert_live=lambda _:alive(),attested_identity=lambda slot,role,*_:pinned[slot["field"],role])

    def spectra(context,phase):
        field=context["field"]
        role=xspd["ROLES"][phase]
        number=custody["FIELDS"][field]
        leaf=root/f"stage-{number}-{phase}-spfc.xspd"
        if leaf.exists():
            occupied=custody["identity"](leaf)
            pinned[field,role]=occupied
            raw=leaf.read_bytes()
            supplied={**domain,"field":field,"phase":phase,"invocation":invocations[field]}
            if mode=="foreignExport" and field=="Orion" and phase=="after":
                supplied["session"]+=1
            gate.observe_export(supplied,byte_length=len(raw),sha256_hex=sha256(raw).hexdigest())
        if mode=="foreignInput":
            return gate.consume_for_spfc({**context,"inputSha256":"0"*64},phase)
        accepted=gate.consume_for_spfc(context,phase)
        if mode=="replayedExport":
            return gate.consume_for_spfc(context,phase)
        return accepted

    def profiles(slot):
        rows=[row for row in gate.consumed_profiles() if row["field"]==slot["field"]]
        for row in rows:
            role=xspd["ROLES"][row["phase"]]
            assert owner.stage_pin(slot,role)=={key:row[key] for key in ("objectId","sha256","byteLength")}
        return rows

    def held_fixture_input(slot,pin):
        file=Path(static["fields"][slot["field"]]["inputFits"])
        with cells["r4"]["open_record"](file) as stream:
            raw=stream.read(37872001)
        assert len(raw)==37872000 and sha256(raw).hexdigest()==pin
        return raw

    vendor=[]
    for field in invocations:
        slot={**scope,"field":field,"invocation":invocations[field]}
        baseline=VerifiedSpfcBaseline(root=root,slot=slot,source_sha256=input_pins[field],
            held_input=held_fixture_input,profiles=profiles,compare_dn=partial(compare,parse=parse,fits=fits,np=np,WCS=WCS,max_arcsec=1e-6),
            owner=owner,api=api,safe_path=safe,identity=custody["identity"],verified_stage=stage.verified_stage,
            property_types={stage.PREFIX+name:kind for name,(kind,_) in stage.TYPES.items()},
            assert_live=lambda _:alive(),assert_source=lambda candidate,pin:input_pins[candidate["field"]]==pin,
            register=register)
        baselines[field]=baseline
        plan=dict(field=field,inputFits=static["fields"][field]["inputFits"],inputFitsSha256=input_pins[field],
            outputXisf=baseline.output.as_posix(),grayFilterName=module["FILTER"],deviceQECurveName=module["QE"])
        supervisor[field]=server["SpfcSupervisor"](scope={**scope,"subjectSha256":subject},plan=plan,
            nonce=nonce,used_endpoints=[item.endpoint for item in supervisor.values()],baseline=baseline,
            source=lambda context,_:alive() and (context["field"]=="Orion" or bool(verified)),
            spectra=spectra,live_seconds=20)
        vendor.append(dict(mode=mode,scope={**scope,"subjectSha256":subject},plan=plan,
            nonce=nonce,pin=supervisor[field].launch_pin(),observation=cells["cells"]["nominal"],
            sources={**sources,"baseline":str(sources_by_field[field])},root=root.as_posix()))
    for field,service in supervisor.items():
        pipe=LocalPipe(service.endpoint)
        pipe.begin_accept()
        listeners[field]=pipe
    process=subprocess.Popen([NODE,str(HERE/"testimone.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,text=True)
    witness=observe(process)
    reason=None
    profiles=[]
    try:
        process.stdin.write(json.dumps(vendor))
        process.stdin.close()
        process.stdin=None
        for field in invocations:
            pipe=listeners[field]
            connection=pipe.accept(5)
            if field=="Orion":
                spectral=xspd["SpectralEvidence"](scope=domain,invocations=invocations,owner=owner,
                    live=lambda _:alive(),verifier=verify,factory=factory,baseline=factory,
                    merged=samples["regenerated"],fragment=fragment)
                gate=gate_module["SpfcSpectralGate"](scope=domain,invocations=invocations,input_pins=input_pins,
                    spectral=spectral,owner=owner,assert_live=lambda _:alive())
            try:
                result=supervisor[field].serve(connection,assert_peer_and_admission=lambda _:alive())
                verified.append(result)
            except ValueError as exc:
                reason=str(exc)
                break
            finally:
                profiles=gate.consumed_profiles()
                pipe.close()
    finally:
        for pipe in listeners.values():
            pipe.close()
        stdout,errors=process.communicate(timeout=10)
        witness.close()
        for baseline in baselines.values():
            baseline.release_pending_after_exit(lambda:process.returncode==0)
        owner.release_original(lambda settled:settled==scope and process.returncode==0)
    assert not errors and process.returncode==0,(mode,errors,process.returncode)
    client=json.loads(stdout)
    expected={
        "ordinary":(None,4,2),"pixelChanged":("ZTF_SPFC_DN_PIXELS",2,0),
        "wcsChanged":("ZTF_SPFC_DN_WCS",2,0),"qeChanged":("ZTF_PROFILE_CATALOG_READBACK",1,0),
        "noExport":("ZTF_SPFC_XSPD_MISSING",0,0),"foreignExport":("ZTF_SPFC_XSPD_BINDING",1,0),
        "foreignInput":("ZTF_SPFC_XSPD_CONSUME_SCOPE",0,0),"replayedExport":("ZTF_SPFC_XSPD_CONSUME_SCOPE",1,0),
    }
    wanted=expected[mode]
    assert (reason,len(profiles),len(verified))==wanted,(mode,reason,profiles,verified)
    assert sum(row["result"] is not None for row in client)==len(verified)
    return dict(case=mode,reason=reason,verifiedBaselines=[item["field"] for item in verified],
        consumedExports=[f"{item['field']}:{item['phase']}" for item in profiles],
        independentDn=[row["dnProof"] for row in verified],hostReadbacks=[row["hostVerified"] for row in client if row["result"]],
        sameOriginalProcess=True)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="spfc-xspd-",dir=HERE) as name:
        cases=[attempt(mode,Path(name)) for mode in ("ordinary","pixelChanged","wcsChanged","qeChanged","noExport","foreignExport","foreignInput","replayedExport")]
    print(json.dumps(dict(cases=cases,realWindowsPipe=True,realFileCustody=True,filterManagerSimulated=True,
        spectralSemanticVerifierUsed=True,canonicalAdmissionRequested=False,pixInsightStarted=False,
        scientificClosures=0),indent=2))
