from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4
from zipfile import ZipFile

from finestra_nativa import bind_window

here=Path(__file__).parent
root=here.parent
records=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
active=(records/"active.json").read_bytes()
fixture=root/"BKL046-MARS-roundtrip-padre-figlio-v1/identita.py"
raw=fixture.read_bytes()
assert sha256(raw).hexdigest()=="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
api={}
exec(compile(raw,str(fixture),"exec"),api)
history=Path("U:/coordinatore-r4-bkl046/BKL046-MARS-v11-seq1-4cbfc473-riscontro.zip")
assert sha256(history.read_bytes()).hexdigest()=="1cb7c761d0f9802cc84201cd48ad7d3c61cdd991439c9f0f47f5c9d647d7d9b3"
with ZipFile(history) as arc:
    o=json.loads(arc.read("osservazione.json"))
    e=json.loads(arc.read("uscita-amministrativa.json"))
    j=arc.read("finestra.jpg")
    assert sha256(j).hexdigest()==o["frameSha256"]
    assert (o["pid"],o["creationFiletime"],o["window"]["id"])==(e["pid"],e["creationFiletime"],e["hwnd"])
    assert o["launchAdmitted"] and o["nativeWindowObserved"] and e["observedViaHeldHandle"]

@contextmanager
def child(mode):
    cmd=[sys.executable,"-I","-S","-B",str(here/"testimone.py"),mode]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        assert p.stdout.readline()==b"READY\r\n"
        with api["LiveProcess"](p.pid) as hold:
            yield hold,hold.observe()
        assert p.wait(timeout=5)==0

def rejected(call,expected):
    try:
        call()
    except ValueError as exc:
        assert str(exc)==expected,exc
    else:
        raise AssertionError(expected)

witness_class="Qt683QWindowIcon"
with child("changed") as (hold,facts):
    scope=dict(operation="synthetic-window-fixture",request=uuid4().hex,session=facts["session"])
    open_grant=True
    verifier=lambda x:open_grant and x==scope
    def bind(**opts):
        return bind_window(hold,facts,scope=scope,title="PixInsight",check_admission=verifier,**opts)
    observed,revalidate=bind()
    assert observed["windowClass"]==witness_class and revalidate()==observed
    rejected(lambda:bind(expected_class="WrongClass"),"PJSR_WINDOW_CLASS_MISMATCH")
    open_grant=False
    rejected(revalidate,"PJSR_WINDOW_ADMISSION")
    open_grant=True
    rejected(revalidate,"PJSR_WINDOW_OBSERVATION_INVALIDATED")
    observed,revalidate=bind(expected_class=witness_class)
    invalid={**scope,"session":scope["session"]+1}
    rejected(lambda:bind_window(hold,facts,scope=invalid,title="PixInsight",check_admission=lambda s:True),
             "PJSR_WINDOW_SCOPE")
    time.sleep(1)
    rejected(revalidate,"PJSR_WINDOW_CHANGED")

with child("two") as (hold,facts):
    scope=dict(operation="synthetic-window-fixture",request=uuid4().hex,session=facts["session"])
    rejected(lambda:bind_window(hold,facts,scope=scope,title="PixInsight",check_admission=lambda s:s==scope),
             "PJSR_WINDOW_AMBIGUOUS")

assert (records/"active.json").read_bytes()==active
result=dict(schema="BKL046_PJSR_NATIVE_WINDOW_EVIDENCE_V1",
            historical=dict(title=o["window"]["title"],session=o["session"],classRecorded="className" in o["window"] or "windowClass" in o["window"],
                            originalIdentityMatched=True,frameSha256=o["frameSha256"],ordinaryRelease=e["ordinaryRelease"]),
            fixture=dict(classObserved=witness_class,stableOwnedWindow=True,wrongClassRejected=True,
                         changedTitleRejected=True,wrongSessionRejected=True,revokedAdmissionRejected=True,
                         secondWindowRejected=True,invalidObservationCannotBeReused=True),
            canonicalUnchanged=True,pixInsightStarted=False)
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
