from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

import padre_nativo as p

binds={name:p.load(name) for name in p.MODULES}
record=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=record.read_bytes()
def forbidden(*args,**kwargs):
    raise AssertionError("spawn or authorization on invalid scope")
p.subprocess.Popen, real_popen=forbidden,subprocess.Popen
try:
    args=dict(parent_scope=dict(operation="historical",reservation=str(uuid4()),session=2),
              grant=dict(operation=p.OPERATION,reservation=str(uuid4())),acknowledge={},guardian_pid=0,
              request=uuid4().hex,nonce=uuid4().hex,authorize_start=forbidden,authorize_close=forbidden)
    try:
        p.run_admitted(**args)
    except ValueError as exc:
        assert str(exc)=="PJSR_PARENT_SCOPE",exc
    else:
        raise AssertionError("foreign operation admitted")
finally:
    p.subprocess.Popen=real_popen

now=time.time_ns()//1000000
proposal=dict(operation=p.OPERATION,action="START_NATIVE")
assert p.permit(lambda req:dict(request=req,expiresUtcMs=now+10000),proposal)==now+10000
for request,expiry,reason in (
    ({**proposal,"operation":"foreign"},now+10000,"PJSR_PARENT_PERMIT_SCOPE"),
    (proposal,now-1,"PJSR_PARENT_PERMIT_EXPIRED"),
):
    try:
        p.permit(lambda _:dict(request=request,expiresUtcMs=expiry),proposal)
    except ValueError as exc:
        assert str(exc)==reason,exc
    else:
        raise AssertionError(reason)

helper=r"""
from time import sleep
import sys
sys.path.insert(0,"C:/Program Files/DSG-MARS-UI-v11/qt-runtime")
from PySide6.QtCore import QCoreApplication,QFile,QIODevice
app=QCoreApplication([])
sleep(5.5)
address, payload=sys.argv[1:]
file=QFile(address)
assert file.open(QIODevice.OpenModeFlag.ReadWrite|QIODevice.OpenModeFlag.ExistingOnly|QIODevice.OpenModeFlag.Unbuffered)
body=bytes.fromhex(payload)
assert file.write(body)==len(body) and file.flush()
sleep(1.5)
file.close()
"""

nonce=uuid4().hex
endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+nonce
with binds["pipe"]["LocalPipe"](endpoint) as listener:
    payload=b"cold-start witness"
    begin=time.monotonic()
    with real_popen([sys.executable,"-I","-S","-B","-c",helper,endpoint,payload.hex()]) as qt:
        client=listener.accept(10)
        latency=time.monotonic()-begin
        assert latency>=5.4 and client.poll(2) and client.recv_bytes(4096)==payload
        assert qt.wait(timeout=4)==0

with binds["pipe"]["LocalPipe"](r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex) as listener:
    try:
        listener.accept(0.1)
    except TimeoutError:
        pass
    else:
        raise AssertionError("idle pipe unexpectedly accepted")
assert record.read_bytes()==before
result=dict(schema="BKL046_MARS_PJSR_NATIVE_PARENT_CANDIDATE_V1",pinnedModuleCount=len(binds),
            foreignOperationRejectedBeforeSpawn=True,alteredAndExpiredPermitsRejected=True,
            connectionBeyondPreviousFiveSecondLimitVerified=True,idleTimeoutVerified=True,
            canonicalRegistryUnchanged=True,admissionRequested=False,pixInsightStarted=False)
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
