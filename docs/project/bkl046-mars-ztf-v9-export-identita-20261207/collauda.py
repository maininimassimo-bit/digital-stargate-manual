"""Exercise the lossless export with the real input pair and Windows custody."""
from hashlib import sha256
from functools import partial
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
PREVIOUS=Path("O:/BKL046-MARS-ZTF-V9-DN-SPFC-20261207/collauda.py")
assert sha256(PREVIOUS.read_bytes()).hexdigest()=="7be7ba82aeb7861a9f67fdcbe3e087bdafcd5eac4d5961148ec8ec965f82f45c"
data=runpy.run_path(str(PREVIOUS))
sys.path.insert(0,str(HERE))
from identita import IdentityExport, IdentitySupervisor, compare_export
from custodia_ztf import HeldArtifacts, identity

api,safe,kernel,peer,observe,LocalPipe=(data[key] for key in ("api","safe","kernel","peer","observe","LocalPipe"))
reader,np,fits,WCS,namespace,parse=(data[key] for key in ("reader","np","fits","WCS","namespace","parse"))
properties=data["stage"].__dict__
cells=data["cells"]["cells"]
NODE=sys.argv[1]


def fixture(field,mode):
    source=Path(data["static"]["fields"][field]["inputFits"])
    with fits.open(source,checksum=True,memmap=False) as stack:
        assert stack[0].verify_checksum()==1 and stack[0].verify_datasum()==1
        pixels=stack[0].data.astype("<f4",copy=True)
        header=stack[0].header.copy()
    base=reader["fixture_data"](header,pixels.tobytes(),namespace)
    original=cells["gen"]["fixture"](base,"inline",cells["terms"])
    if mode=="pixelChanged":
        pixels[-1,-1]=np.nextafter(pixels[-1,-1],np.float32(1))
    if mode=="wcsChanged":
        header["CRVAL1"]+=0.0001
    if mode=="keywordChanged":
        header["DSGDNZ"]=-1025
    new=reader["fixture_data"](header,pixels.tobytes(),namespace)
    exported=cells["gen"]["fixture"](new,"embedded",cells["terms"],"value" if mode=="propertyChanged" else None)
    return original,exported


def attempt(mode,field,base):
    root=base/str(uuid4())
    root.mkdir()
    session=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session))
    scope=dict(operation=cells["FAMILY"],reservation=root.name,session=session.value,request="testimone-identita")
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    slot={**scope,"field":field,"invocation":invocations[field]}
    initial,changed=fixture(field,mode)
    baseline=root/f"stage-{1 if field=='Orion' else 2}-calibrated.xisf"
    baseline.write_bytes(initial)
    serialized=root/"serialized-fixture.xisf"
    serialized.write_bytes(changed)
    registry={"calibratedImage":identity(baseline)}
    witness=connection=None

    def live(proposed):
        if proposed!=slot:
            return False
        if connection is None:
            return True
        witness.check()
        pid=w.ULONG()
        return bool(peer(connection.fileno(),ct.byref(pid))) and witness.pid==pid.value

    def register(proposed,role,item):
        assert proposed==slot and role not in registry
        registry[role]=item

    owner=HeldArtifacts(root,scope=scope,invocations=invocations,safe_path=safe,api=api,
                        assert_live=live,attested_identity=lambda _,role,*__:registry[role])
    owner.read(slot,"calibratedImage",len(initial),sha256(initial).hexdigest())
    source=owner.stage_pin(slot,"calibratedImage")
    exporter=IdentityExport(slot=slot,root=root,owner=owner,safe_path=safe,identify=identity,
        register=register,verify_pair=partial(compare_export,parse=parse,np=np,WCS=WCS,max_arcsec=1e-6,
        properties=properties))
    nonce=uuid4().hex
    service=IdentitySupervisor(slot=slot,nonce=nonce,endpoints=(),exporter=exporter,seconds=25)
    payload=dict(mode=mode,scope={**scope,"subjectSha256":data["subject"]},field=field,root=root.as_posix(),
        baseline=source,source=baseline.as_posix(),template=str(serialized),nonce=nonce,invocations=invocations,
        pin=service.launch_pin())

    result=reason=None
    with LocalPipe(service.endpoint) as listener:
        listener.begin_accept()
        actual=subprocess.Popen([NODE,str(HERE/"testimone.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True)
        witness=observe(actual)
        try:
            actual.stdin.write(json.dumps(payload))
            actual.stdin.close()
            actual.stdin=None
            connection=listener.accept(5)
            try:
                result=service.serve(connection,assert_peer_and_admission=live)
            except ValueError as exc:
                reason=str(exc)
            except OSError:
                assert mode in {"existingView","closeFailed"},mode
        finally:
            listener.close()
            out,errors=actual.communicate(timeout=10)
            witness.close()
            owner.release_original(lambda settled:settled==scope and actual.returncode==0)
    assert not errors and actual.returncode==0,(mode,errors)
    got=json.loads(out)
    assert got["preexistingIntact"],got
    if mode=="ordinary":
        assert result and result["field"]==field and result["artifact"]["sha256"]!=source["sha256"]
        assert all(got["result"][key]==value for key,value in result.items())
        assert got["closed"]==1 and got["error"] is None,got
    else:
        expected={"pixelChanged":"ZTF_IDENTITY_PIXELS","wcsChanged":"ZTF_IDENTITY_WCS",
                  "keywordChanged":"ZTF_IDENTITY_FITS_KEYWORDS","propertyChanged":"SPFC_XISF_PROPERTY_VALUE",
                  "wrongBaseline":"ZTF_IDENTITY_BASELINE","existingView":None,"closeFailed":None}
        assert reason==expected[mode] and not got["result"] and got["error"],(mode,reason,got)
        if mode=="existingView":
            assert got["closed"]==0 and got["error"]=="ZTF_IDENTITY_HOST_VIEW" and not exporter.output.exists()
        if mode=="closeFailed":
            assert got["error"]=="FIXTURE_CLOSE_FAILED" and exporter.output.exists() and not exporter.verified
    return dict(case=mode,field=field,serverRefused=reason,clientRefused=got["error"],
        verifiedPixels=result["pixelCount"] if result else 0,verifiedProperties=result["verifiedProperties"] if result else 0,
        verifiedWcsSamples=result["wcsSamples"] if result else 0,closedViews=got["closed"])


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="export-identita-",dir=HERE) as name:
        modes=[("ordinary","Orion"),("ordinary","M20"),*((mode,"Orion") for mode in (
            "pixelChanged","wcsChanged","keywordChanged","propertyChanged","wrongBaseline","existingView","closeFailed"))]
        cases=[attempt(mode,field,Path(name)) for mode,field in modes]
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"],cases=cases,realWindowsPipe=True,realFileCustody=True,
        windowApisSimulated=True,nativeAdmission=False,pixInsightStarted=False),indent=2))