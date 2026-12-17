from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).parent))
from lega import OPERATION,R4_MANIFEST,assemble
root=Path("O:/")
node=sys.argv[1]
stage=root/"BKL046-MARS-DECam-assemblaggio-profilo-20261203/assembla.py"
raw=stage.read_bytes()
assert sha256(raw).hexdigest()=="55aa3f0b60e656797c2a3762f1f94366a53b796a07fb19131ae2cceac22f800f"
engine={}
exec(compile(raw,str(stage),"exec"),engine)
p=root/"BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
active=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=active.read_bytes()
fixture="a876f9f3-37ee-4ac5-ac33-375aeba58942"
filetime="134406405993565989"
settings=dict(plan_raw=(root/"BKL046-MARS-DECam-ingressi-piano-20261203/piano-candidato.json").read_bytes(),
    settings_raw=(p/"settings-candidata.json").read_bytes(),fragment=(p/"decam-fragment.xspd").read_bytes(),
    scope=dict(reservation=fixture,operation=OPERATION,session=2,originalParentPid=101,originalParentFiletime=filetime),
    ack=dict(status="ORIGINAL_BOUND",pid=101,creationFiletime=filetime,callerPid=102),
    grant=dict(milestone="BKL-046",reservation=fixture,operation=OPERATION,guardianPid=100,
               r4ManifestSha256=R4_MANIFEST,activeSha256="a"*64,originalSha256="b"*64),
    guardian_pid=100,request="test-request",invocations={"Orion":"orion-test","M20":"m20-test"},
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+"a"*32,nonce="b"*32,storage_root="O:/BKL046-DECam-test",
    render=engine["render_script"],read=lambda name:(root/name).read_bytes())
observations=[]
def observer(scope):
    assert scope==settings["scope"]
    observations.append(scope["reservation"])
    return True
payload,binding,report=assemble(**settings,observe=observer)
assert observations==[fixture,fixture]
assert binding["authority"]["parentFiletime"]==filetime and binding["profile"]["slot"]==221
for i,field in enumerate(("Orion","M20"),1):
    stage=binding["plan"]["fields"][field]
    assert stage["mgc"]["inputXisf"].endswith(f"stage-{i}-calibrated.xisf")
    assert stage["mgc"]["databaseTable"][0][0] is True and len(stage["spfc"]["samples"])==5
assert binding["inputs"]["Orion"]["fits"]["path"].startswith("U:/")
subprocess.run([node,"--check","-"],input=payload.split(b"\n",1)[1],capture_output=True,check=True)
def rejected(update,error,callback=observer):
    conf=deepcopy(settings)
    update(conf)
    try:
        assemble(**conf,observe=callback)
    except ValueError as exc:
        assert str(exc)==error,exc
    else:
        raise AssertionError(error)
rejected(lambda c:c["ack"].update(pid=201),"DECAM_ATTEMPT_ACK")
rejected(lambda c:c["grant"].update(r4ManifestSha256="1"*64),"DECAM_ATTEMPT_GRANT")
rejected(lambda c:c.update(fragment=c["fragment"]+b"x"),"DECAM_ATTEMPT_FRAGMENT")
rejected(lambda c:c.update(plan_raw=c["plan_raw"]+b" "),"DECAM_ATTEMPT_PIN")
rejected(lambda _:None,"DECAM_ATTEMPT_NOT_ADMITTED",
         lambda scope: json.loads(active.read_bytes())["reservation"]==scope["reservation"])
calls=iter((True,False))
rejected(lambda _:None,"DECAM_ATTEMPT_ADMISSION_LOST",lambda _:next(calls))
assert active.read_bytes()==before
print(json.dumps(dict(bindingSha256=report["bindingSha256"],startupSha256=report["startupSha256"],
    syntheticR4Fixture=True,canonicalHeldRejected=True,negatives=6,activeSha256=sha256(before).hexdigest(),
    canonicalAdmissionRequested=False,pixInsightStarted=False),sort_keys=True))