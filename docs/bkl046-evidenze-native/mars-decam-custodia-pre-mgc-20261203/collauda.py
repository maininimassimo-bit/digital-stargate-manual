from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import mkdtemp
from uuid import uuid4
from zipfile import ZipFile

here=Path(__file__).parent
sys.path.insert(0,str(here))
from custodia_output import HeldArtifacts, identity

def checked(path,pin):
    raw=Path(path).read_bytes()
    assert sha256(raw).hexdigest()==pin
    return raw

base=Path("O:/BKL046-MARS-DECam-XISF-integrita-v1")
checked(base/"verifica_xisf.py","fb26ff677fa92babc1e9450b13e54420fd03fab385d53c2a49da52c20cbb5126")
factory=checked(base/"test_xisf.py","dc076a580737a275d42126a2eb18e3a906a6039c5360e3dcef3576fd92c193f1").decode().split("results=[]",1)[0]
archive=Path("O:/BKL046-MARS-DECam-GaiaXP-v1/BKL046-MARS-DECam-GaiaXP-v1.zip")
assert sha256(archive.read_bytes()).hexdigest()=="ecca8acbcc83abbf9edc4ddbba4f1d0d4ce7ac37e36c7bdc40adb2231fe9e971"
sys.argv=[str(base/"test_xisf.py"),"O:/BKL046-GaiaXPy-API-v571/site-273",str(archive)]
xisf={"__name__":"xisf_fixture","__file__":str(base/"test_xisf.py")}
exec(compile(factory,str(base/"test_xisf.py"),"exec"),xisf)
windows_path="O:/BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_gaia.py"
windows={"__name__":"windows_custody","__file__":windows_path}
exec(compile(checked(windows_path,"8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d"),windows_path,"exec"),windows)
safe,api=windows["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=state.read_bytes()

with ZipFile(archive) as z:
    fit=z.read("esecuzione-1/Orion-DECam-r-pilot-epoca.fits")
header,plane=xisf["source"]("Orion",fit)
image=xisf["raw_file"](header,plane.astype("<f4").tobytes())
pin=sha256(image).hexdigest()
scratch=Path(mkdtemp(prefix="BKL046-preMGC-fixture-",dir="O:/"))
directory=scratch/str(uuid4())
directory.mkdir()
product=directory/"stage-1-calibrated.xisf"

def denied(action,error):
    try:
        action()
    except ValueError as exc:
        assert str(exc)==error,exc
    else:
        raise AssertionError(error)

def fixture_custody():
    scope=dict(operation="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001",reservation=directory.name,
               session=2,request=uuid4().hex)
    slots={"Orion":"orion-fixture","M20":"m20-fixture"}
    held=HeldArtifacts(directory,scope=scope,invocations=slots,safe_path=safe,api=api,
                       assert_live=lambda _:True,attested_identity=lambda *_:identity(product))
    slot=dict(scope,field="Orion",invocation=slots["Orion"])
    return held,scope,slot

def release(held,scope):
    held.release_original(lambda row:row==scope)

def actual(slot,data):
    return xisf["verify"](slot["field"],fit,data,pin)

try:
    with product.open("xb") as file:
        file.write(image)
    held,scope,slot=fixture_custody()
    try:
        proof=held.verify_before_mgc(slot,len(image),pin,actual)
        first=held._held[("Orion","calibratedImage")][0]
        try:
            with product.open("r+b"): pass
        except OSError as exc:
            assert exc.winerror==32 or exc.errno==13,exc
        else:
            raise AssertionError("Windows accepted concurrent write access")
        denied(lambda:held.verify_stage(slot),"DECAM_ARTIFACT_STAGE_INCOMPLETE")
        assert held.read(slot,"calibratedImage",len(image),pin)==image
        assert held._held[("Orion","calibratedImage")][0] is first
        denied(lambda:held.read(slot,"calibratedImage",len(image),pin),"DECAM_ARTIFACT_REPLAY")
        denied(lambda:held.release_original(lambda _:False),"DECAM_ARTIFACT_EXIT_UNPROVEN")
    finally:
        release(held,scope)
    held,scope,slot=fixture_custody()
    try:
        held.verify_before_mgc(slot,len(image),pin,lambda s,data:dict(field=s["field"],xisfSha256=sha256(data).hexdigest()))
        denied(lambda:held.read(slot,"calibratedImage",len(image),"0"*64),"DECAM_ARTIFACT_PRE_MGC_PIN")
        denied(lambda:held.read(slot,"calibratedImage",len(image),pin),"DECAM_ARTIFACT_REPLAY")
    finally:
        release(held,scope)
    held,scope,slot=fixture_custody()
    try:
        denied(lambda:held.verify_before_mgc(slot,len(image),pin,lambda *_:{}),"DECAM_ARTIFACT_PRE_MGC_PROOF")
        denied(lambda:held.read(slot,"calibratedImage",len(image),pin),"DECAM_ARTIFACT_REPLAY")
    finally:
        release(held,scope)
    held,scope,slot=fixture_custody()
    try:
        assert held.read(slot,"calibratedImage",len(image),pin)==image
        denied(lambda:held.read(slot,"calibratedImage",len(image),pin),"DECAM_ARTIFACT_REPLAY")
    finally:
        release(held,scope)
finally:
    product.unlink(missing_ok=True)
    directory.rmdir()
    scratch.rmdir()

assert state.read_bytes()==before
print(json.dumps({"formatProof":proof,"writeDenied":True,"sameHeldStream":True,
                  "changedFinalPinRejected":True,"badEarlyProofRejected":True,"originalExitRequired":True,
                  "replayRejected":True,"legacySingleReadVerified":True,"syntheticXisf":True,
                  "nativePixInsight":False,"activeSha256":sha256(before).hexdigest()},sort_keys=True))