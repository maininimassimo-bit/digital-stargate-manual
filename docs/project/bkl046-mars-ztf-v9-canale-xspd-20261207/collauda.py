"""Connect actual v9 XSPD and SPFC protocols to the same original Node test process."""
from contextlib import ExitStack
from functools import partial
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import ctypes as ct
from ctypes import wintypes as w
import json
import os
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
NODE=sys.argv[1]
sys.path.insert(0,str(HERE))
from canale_xspd import XspdServer
from fonte_r4 import ProcessWitness,kernel,identity,open_record,ReadAuthority
from supervisori import Channel,SupervisorGroup
from spfc_supervisore import SpfcSupervisor

previous=O/"BKL046-MARS-ZTF-V9-DN-SPFC-20261207/collauda.py"
assert sha256(previous.read_bytes()).hexdigest()=="7be7ba82aeb7861a9f67fdcbe3e087bdafcd5eac4d5961148ec8ec965f82f45c"
data=runpy.run_path(str(previous))
stage,custody,api,safe=(data[key] for key in ("stage","custody","api","safe"))
static,fits,WCS,np,reader,namespace,parse=(data[key] for key in ("static","fits","WCS","np","reader","namespace","parse"))
verify=data["verify"]
factory,fragment=data["factory"],data["fragment"]
spectra=data["samples"]
prefix=r"\\.\pipe\BKL046-MARS-PIPE-"
cells=data["cells"]["cells"]


def pin(raw):
    return sha256(raw).hexdigest()


def creation(handle):
    value=[w.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in value)):
        raise ct.WinError(ct.get_last_error())
    return value[0].dwHighDateTime<<32|value[0].dwLowDateTime


def stop_fixture(process):
    if process.poll() is None:
        process.terminate()
    process.wait(timeout=5)


def verify_case(mode,base):
    base.mkdir()
    reservation,nonce=str(uuid4()),uuid4().hex
    root=base/reservation
    root.mkdir()
    sid=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(sid))
    core=dict(operation=cells["FAMILY"],request="testimone-xspd",reservation=reservation,session=sid.value)
    scope=dict(core,subjectSha256=data["subject"])
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    spectral_scope={**scope,"descriptorSha256":data["descriptor"],"nonce":nonce}
    fragment_path=root/"ztf-fragment.xspd"
    written={"filters-before.xspd":factory,"filters-after.xspd":spectra["readback"],
        fragment_path.name:fragment,"ref.xspd":spectra["regenerated"],"altered.xspd":spectra["altered"]}
    for name,value in written.items():
        (root/name).write_bytes(value)
    endpoint=prefix+uuid4().hex
    data_paths={}
    pinned={}
    child=None
    with ExitStack() as stack:
        def spawn(*args,**kwargs):
            proc=subprocess.Popen([NODE,*args],**kwargs)
            stack.callback(stop_fixture,proc)
            return proc
        guardian=spawn("-e","setTimeout(()=>{},25000)")
        keeper=ProcessWitness(guardian.pid,creation(guardian._handle),sid.value)
        kernel.GetCurrentProcess.restype=w.HANDLE
        parent=ProcessWitness(os.getpid(),creation(kernel.GetCurrentProcess()),sid.value)
        stack.callback(keeper.close)
        stack.callback(parent.close)
        record=json.dumps(dict(pid=parent.pid,creationFiletime=parent.creation,callerPid=os.getppid())).encode("ascii")
        active=json.dumps(dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=scope["operation"],
            reservation=reservation,coordinatorPid=guardian.pid)).encode("ascii")
        files=dict(zip(("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"),
            (active,active,record),strict=True))
        for name,raw in files.items():
            (base/name).write_bytes(raw)
        authority=ReadAuthority(base,directory_id=identity(base,directory=True),reservation=reservation,
            original=parent,guardian=keeper,caller_pid=os.getppid(),record_pins={k:pin(v) for k,v in files.items()})
        admitted=authority.read()

        def live(proposed):
            if child is not None:
                child.check()
            return all(proposed.get(key)==value for key,value in core.items()) and authority.read()==admitted

        def register(slot,role,item):
            key=(slot["field"],role)
            assert key not in pinned
            pinned[key]=item

        owner=custody["HeldArtifacts"](root,scope=core,invocations=invocations,safe_path=safe,api=api,
            assert_live=live,attested_identity=lambda slot,role,*_:pinned[slot["field"],role])
        plan=dict(scope=scope,nonce=nonce,launchDescriptorSha256=data["descriptor"],xspdEndpoint=endpoint,fields={},
                  xspd=dict(directory=root.as_posix()+"/",fragment=fragment_path.as_posix(),fragmentSha256=pin(fragment)))
        for index,(field,invocation) in enumerate(invocations.items(),1):
            spfc={**static["fields"][field],"field":field,"outputXisf":root.as_posix()+f"/stage-{index}-calibrated.xisf"}
            plan["fields"][field]=dict(invocation=invocation,spfc=spfc)
            raw=Path(spfc["inputFits"]).read_bytes()
            assert pin(raw)==spfc["inputFitsSha256"]
            with fits.open(BytesIO(raw),checksum=True,memmap=False) as stack_fits:
                hdu=stack_fits[0]
                header=hdu.header.copy()
                image=hdu.data.astype("<f4",copy=True)
            blob=reader["fixture_data"](header,image.tobytes(),namespace)
            baseline=cells["gen"]["fixture"](blob,"inline",cells["terms"])
            file=root/(field+"-baseline.xisf")
            file.write_bytes(baseline)
            data_paths[field]=file.as_posix()

        def fragment_read(path,sha):
            assert path==fragment_path.as_posix() and sha==pin(fragment)
            with open_record(fragment_path) as f:
                return f.read(1024**2+1)

        server=XspdServer(plan=plan,owner=owner,factory=factory,verifier=verify,read_fragment=fragment_read,
            register=register,admitted=live,consent=lambda *_:mode!="noConsent",seconds=15)
        monitors=[]
        pins={}
        def profiles(slot):
            filtered=[row for row in server.consumed_profiles() if row["field"]==slot["field"]]
            for row in filtered:
                role=data["xspd"]["ROLES"][row["phase"]]
                assert owner.stage_pin(slot,role)=={key:row[key] for key in ("objectId","sha256","byteLength")}
            return filtered

        for field,row in plan["fields"].items():
            spfc=row["spfc"]
            slot=dict(core,field=field,invocation=row["invocation"])
            source_pin=spfc["inputFitsSha256"]
            def held_source(candidate,sha):
                p=Path(plan["fields"][candidate["field"]]["spfc"]["inputFits"])
                with open_record(p) as f:
                    data_raw=f.read(37872001)
                assert len(data_raw)==37872000 and pin(data_raw)==sha
                return data_raw
            baseline=data["VerifiedSpfcBaseline"](root=root,slot=slot,source_sha256=source_pin,
                owner=owner,api=api,safe_path=safe,identity=identity,register=register,verified_stage=stage.verified_stage,
                property_types={stage.PREFIX+name:kind for name,(kind,_) in stage.TYPES.items()},assert_live=live,
                assert_source=lambda candidate,sha:plan["fields"][candidate["field"]]["spfc"]["inputFitsSha256"]==sha,
                held_input=held_source,profiles=profiles,compare_dn=partial(data["compare"],
                    parse=parse,fits=fits,np=np,WCS=WCS,max_arcsec=1e-6))
            service=SpfcSupervisor(scope=scope,plan=spfc,nonce=nonce,used_endpoints=(endpoint,),baseline=baseline,
                source=lambda binding,_:live(binding),spectra=server.consume_for_spfc,live_seconds=15)
            monitors.append((service,baseline))
            pins[field]=service.launch_pin()

        def wrap(service):
            def run(pipe,original,read):
                def guard(candidate):
                    return live(candidate) and read()==admitted
                return service.serve(pipe,assert_peer_and_admission=guard)
            return run

        channels=[Channel("xspd",endpoint,server.serve)]+[
            Channel("spfc:"+field,service.endpoint,wrap(service)) for field,(service,_) in zip(invocations,monitors)]
        reason=result=None
        with SupervisorGroup(channels,seconds=15) as group:
            proc=spawn(str(HERE/"testimone.cjs"),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            child=ProcessWitness(proc.pid,creation(proc._handle),sid.value)
            stack.callback(child.close)
            group.bind_application(application=child,registered_parent=parent,read_live=authority.read,admission=admitted)
            packet=dict(mode=mode,root=root.as_posix(),endpoint=endpoint,scope=scope,descriptor=data["descriptor"],
                nonce=nonce,fields=plan["fields"],pins=pins,baselines=data_paths,regenerated=(root/"ref.xspd").as_posix(),
                altered=(root/"altered.xspd").as_posix(),observation=cells["nominal"])
            proc.stdin.write(json.dumps(packet))
            proc.stdin.close()
            proc.stdin=None
            try:
                result=group.finish(12)
            except ValueError as exc:
                reason=str(exc.__cause__)
            raw,errors=proc.communicate(timeout=5)
            assert proc.returncode==0 and not errors,(mode,errors,raw)
        for _,baseline in monitors:
            baseline.release_pending_after_exit(lambda:proc.returncode==0)
        owner.release_original(lambda settled:settled==core and proc.returncode==0)
    got=json.loads(raw)
    cases={"ordinary":(None,4,2),"changedBefore":("ZTF_XSPD_SERVER_PROFILE_BINDING",0,0),
           "qeDrift":("ZTF_PROFILE_CATALOG_READBACK",1,0),"wrongPath":("ZTF_XSPD_SERVER_PIN",0,0),
           "wrongInvocation":("ZTF_XSPD_SERVER_EXPORT_SCOPE",0,0),
           "missingProof":("ZTF_SPFC_XSPD_MISSING",0,0),"noConsent":("ZTF_XSPD_SERVER_M20",2,1)}
    consumed=server.consumed_profiles()
    assert (reason,len(consumed),len(got["result"]))==cases[mode],(mode,reason,consumed,got)
    if mode=="ordinary":
        assert len(result["xspd"])==4 and result["spfc:M20"]["dnProof"]["pixelCount"]==9461760
    return dict(case=mode,reason=reason,verifiedBaselines=got["result"],
                consumedProfiles=[row["field"]+":"+row["phase"] for row in consumed])


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="v9-xspd-padre-",dir=HERE) as name:
        modes=("ordinary","changedBefore","qeDrift","wrongPath","wrongInvocation","missingProof","noConsent")
        cases=[verify_case(mode,Path(name)/mode) for mode in modes]
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"],cases=cases,windowsPipesReal=True,
        spectralVerificationReal=True,ntfsCustodyReal=True,pjsrFilterManagerSimulated=True,
        canonicalAdmission=False,pixInsightStarted=False),indent=2))