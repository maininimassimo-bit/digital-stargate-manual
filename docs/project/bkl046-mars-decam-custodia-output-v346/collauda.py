from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import uuid4

import custodia_output as c

root=Path(__file__).parent
before_path=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=before_path.read_bytes()
source=Path("O:/BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_gaia.py")
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d"
ns={"__name__":"read_only_runtime"}
exec(compile(raw,str(source),"exec"),ns)
safe,api=ns["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
fixture=root/str(uuid4())
fixture.mkdir()
scope={"operation":"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001","reservation":fixture.name,
       "session":2,"request":"test"}
inv={"Orion":"first","M20":"second"}
slots={f:{**scope,"field":f,"invocation":i} for f,i in inv.items()}
bytes_by_key={}
ids={}
paths={}
for f,i in c.FIELDS.items():
    for name,(suffix,_) in c.ARTIFACTS.items():
        path=fixture/f"stage-{i}-{suffix}"
        raw=(f+" "+name).encode()
        with path.open("xb") as out:
            out.write(raw)
        key=(f,name)
        bytes_by_key[key]=raw
        paths[key]=path
        ids[key]=c.identity(path)

def reject(fn,reason):
    try:
        fn()
    except ValueError as exc:
        assert str(exc)==reason,exc
    else:
        raise AssertionError(reason)
def open_write_blocked(path,access):
    import ctypes
    h=api.dll.CreateFileW(str(path),access,7,None,3,0,None)
    if h not in {None,ctypes.c_void_p(-1).value}:
        api.close(h)
        raise AssertionError("Windows denied neither write nor delete")
    assert ctypes.get_last_error()==32

live=True
def rec(slot,name,size,pin):
    return ids[slot["field"],name]
held=c.HeldArtifacts(fixture,scope=scope,invocations=inv,safe_path=safe,api=api,
                     assert_live=lambda _slot:live,attested_identity=rec)
def acquire(field,name,pin=None):
    raw=bytes_by_key[field,name]
    return held.read(slots[field],name,len(raw),pin or sha256(raw).hexdigest())

reject(lambda:held.verify_stage(slots["Orion"]),"DECAM_ARTIFACT_STAGE_INCOMPLETE")
for name in c.ARTIFACTS:
    assert acquire("Orion",name)==bytes_by_key["Orion",name]
assert held.verify_stage(slots["Orion"])
for name in c.ARTIFACTS:
    path=paths["Orion",name]
    open_write_blocked(path,0x40000000)
    open_write_blocked(path,0x00010000)
reject(lambda:acquire("Orion","model"),"DECAM_ARTIFACT_REPLAY")
foreign={**slots["M20"],"session":True}
reject(lambda:held.read(foreign,"model",4,"0"*64),"DECAM_ARTIFACT_SCOPE")

# A replacement with exact old bytes must still be rejected before the first read.
path=paths["M20","model"]
path.rename(fixture/"fixture-retired-model.xisf")
with path.open("xb") as f:
    f.write(bytes_by_key["M20","model"])
assert c.identity(path)!=ids["M20","model"]
reject(lambda:acquire("M20","model"),"DECAM_ARTIFACT_ATTESTED_IDENTITY")
reject(lambda:acquire("M20","console",pin="f"*64),"DECAM_ARTIFACT_READBACK")
open_write_blocked(paths["M20","console"],0x40000000)
reject(lambda:held.verify_stage(slots["M20"]),"DECAM_ARTIFACT_STAGE_INCOMPLETE")
live=False
reject(lambda:acquire("M20","calibration"),"DECAM_ARTIFACT_ADMISSION")
reject(lambda:held.release_original(lambda _s:False),"DECAM_ARTIFACT_EXIT_UNPROVEN")
open_write_blocked(paths["Orion","calibration"],0x40000000)
held.release_original(lambda s:s==scope)
reject(lambda:held.release_original(lambda _s:True),"DECAM_ARTIFACT_EXIT_UNPROVEN")
for path in paths.values():
    with path.open("r+b"):
        pass
assert before_path.read_bytes()==before
report={"schema":"BKL046_MARS_DECAM_ARTIFACT_NTFS_CUSTODY_TEST_V1",
        "validArtifactsHeld":4,"testCases":["complete-stage","write-and-delete-denied","duplicate-read",
        "foreign-scope","same-content-replacement","digest-mismatch-retained","admission-loss","exit-proof-required","exit-release"],
        "canonicalRegistryUnchanged":True,"admissionSimulated":True,"exitSimulated":True,
        "nativeExecuted":False,"scientificClosures":0}
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest())