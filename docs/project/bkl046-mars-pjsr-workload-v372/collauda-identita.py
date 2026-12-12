from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import workload as work

here=Path(__file__).parent
before_path=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=before_path.read_bytes()
source=here.parent/"BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py"
raw=source.read_bytes()
assert sha256(raw).hexdigest()==work.IDENTITY_PIN
identity={}
exec(compile(raw,str(source),"exec"),identity)
expected=identity["current_sid"]()
with subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.readline()"],
                      stdin=subprocess.PIPE) as p:
    observed=work.client_identity(p.pid,identity["SidAndAttributes"])
    assert observed["sid"]==expected and observed["pid"]==p.pid and observed["session"]>0
    assert work.peer_allowed(observed,expected)
    assert not work.peer_allowed(observed,"S-1-5-18")
    assert not work.peer_allowed({**observed,"session":0},expected)
    p.stdin.write(b"finish\n");p.stdin.flush()
    assert p.wait(timeout=5)==0

try:
    work.prepare(here,expected,"a"*64)
except ValueError as exc:
    assert str(exc)=="PJSR_WORKLOAD_SCOPE",exc
else:
    raise AssertionError("ordinary fixture was accepted as privileged service path")

assert before_path.read_bytes()==before
report=dict(schema="BKL046_MARS_PJSR_WORKER_PEER_IDENTITY_FIXTURE_V1",actualWin32PeerToken=True,
            processIdAndSessionVerified=True,differentSidAndSessionZeroRejected=True,
            productionWorkloadPathEnforced=True,installedServiceNotTested=True,canonicalUnchanged=True,
            pixInsightStarted=False)
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
