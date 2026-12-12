from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from uuid import uuid4

from claim_ledger import bind_ledger,identity

here=Path(__file__).parent
before_path=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=before_path.read_bytes()
work=Path(mkdtemp(prefix="claims-fixture-",dir=here))
nonce=uuid4().hex
runner=r"""
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from claim_ledger import bind_ledger,identity
p=Path(sys.argv[2])
try:
    result=bind_ledger(p,identity(p,is_dir=True))(sys.argv[3])
    print(json.dumps(result))
except ValueError as exc:
    print(str(exc))
    raise SystemExit(13) from None
"""
def invoke(s):
    return subprocess.run([sys.executable,"-I","-S","-B","-c",runner,str(here),str(work),s],
                          capture_output=True,text=True,timeout=8)
with ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(invoke,[nonce]*4))
assert sorted(p.returncode for p in results)==[0,13,13,13]
assert all(p.stdout.strip()=="PJSR_LEDGER_ALREADY_CONSUMED" for p in results if p.returncode==13)
assert (work/(nonce+".claim")).stat().st_size==0
assert invoke(nonce).returncode==13
other=uuid4().hex
(work/(other+".claim")).write_bytes(b"partial prior attempt")
assert invoke(other).returncode==13
assert invoke("../"+nonce).stdout.strip()=="PJSR_LEDGER_NONCE"
assert before_path.read_bytes()==before
report=dict(schema="BKL046_MARS_PJSR_CREATE_ONLY_MARKER_FIXTURE_V1",
            parallelProcesses=4,successfulClaims=1,remainingAttemptsRejected=True,processRestartRejected=True,
            priorPartialMarkerRejected=True,directoryTraversalRejected=True,serviceIdentitySimulated=True,
            actualTokenTestPending=True,canonicalUnchanged=True,pixInsightStarted=False)
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
