from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from prepara_avvio import PLAN, fixed_plan, render
from attesta_testimone import OriginalPeer
here=Path(__file__).parent
root=here.parent
r4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
active=r4/"state/active.json"
before=active.read_bytes()
plan=fixed_plan()
for name,key in (("CURRENT.json","r4CurrentSha256"),("MANIFEST-R4.json","r4ManifestSha256")):
    assert sha256((r4/name).read_bytes()).hexdigest()==plan[key]
assert sha256(Path("C:/Program Files/PixInsight/bin/PixInsight.exe").read_bytes()).hexdigest()==plan["imageSha256"]
source=root/"BKL046-MARS-DECam-pipe-locale-v350/pipe_locale.py"
assert sha256(source.read_bytes()).hexdigest()==plan["localPipeSha256"]
sys.path.insert(0,str(source.parent))
from pipe_locale import LocalPipe
identity=root/"BKL046-MARS-roundtrip-padre-figlio-v1/identita.py"
raw=identity.read_bytes()
assert sha256(raw).hexdigest()=="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
api={"__name__":"test_helper"}
exec(compile(raw,str(identity),"exec"),api)
qt_source=root/"BKL046-MARS-DECam-pipe-locale-v350/testimone_qt.py"
runtime="C:/Program Files/DSG-MARS-UI-v11/qt-runtime"
scope=dict(operation=plan["operation"],reservation=str(uuid4()),session=1,request=uuid4().hex,
           nonce=uuid4().hex,descriptorSha256=PLAN)
grant=dict(milestone="BKL-046",operation=scope["operation"],reservation=scope["reservation"],
           activeSha256="a"*64,originalSha256="b"*64)
with api["LiveProcess"](__import__("os").getpid()) as parent:
    scope["session"]=parent.observe()["session"]
def expected(sc,g):
    return sc==scope and g==grant
def rejected(s,g,v,reason):
    try:
        render(s,g,verified_admission=v)
    except ValueError as exc:
        assert str(exc)==reason,exc
    else:
        raise AssertionError(reason)
rejected({**scope,"operation":"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"},grant,expected,"WITNESS_SCOPE")
rejected(scope,{**grant,"reservation":str(uuid4())},expected,"WITNESS_GRANT_SCOPE")
rejected(scope,grant,lambda *_:False,"WITNESS_ADMISSION")
rejected(scope,{**grant,"activeSha256":"0"*64},expected,"WITNESS_ADMISSION")
built=render(scope,grant,verified_admission=expected)
assert built==render(scope,grant,verified_admission=expected)
with TemporaryDirectory(dir=here) as scratch:
    tmp=Path(scratch)/"parse.js"
    tmp.write_bytes(built["script"].split(b"\n",1)[1])
    subprocess.run([sys.argv[1],"--check",str(tmp)],check=True,timeout=10)
with LocalPipe(built["endpoint"]) as listener:
    child=subprocess.Popen([sys.executable,"-I","-S","-B","-u",str(qt_source),runtime,built["endpoint"],"qfile"],
                           stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        with api["LiveProcess"](child.pid) as hold:
            launch=hold.observe()
            assert launch["session"]==scope["session"]
            child.stdin.write(built["frame"].hex().encode()+b"\n")
            child.stdin.flush()
            pipe=listener.accept(3)
            proof=OriginalPeer(hold,launch_facts=launch,scope=scope,assert_admitted=lambda s:dict(s)==scope)
            got=proof.authenticate(pipe,field="Witness",invocation="pipe-witness-v351",
                                   reply_sha256=built["intentSha256"],seconds=1)
            assert got==built["frameSha256"]
            child.stdin.write(b"finish\n")
            child.stdin.flush()
            assert child.wait(timeout=5)==0,child.stderr.read()
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)
assert active.read_bytes()==before
result={"schema":"BKL046_MARS_PJSR_WITNESS_PLAN_TEST_V1","planSha256":PLAN,
        "distinctOperationBound":True,"validFrameReadFromQtWitness":True,"wrongOperationRejected":True,
        "wrongReservationRejected":True,"falseOrAlteredAdmissionRejected":True,
        "generatedPjsrSyntaxChecked":True,"r4GrantSimulated":True,"pixInsightStarted":False}
raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode()
with Path(sys.argv[2]).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest())