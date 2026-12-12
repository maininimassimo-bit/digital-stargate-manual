from base64 import b64decode,b64encode
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys

node,curve,factory=sys.argv[1:]
here=Path(__file__).parent
sys.argv=[sys.argv[0],curve,factory]
base=Path("O:/BKL046-MARS-DECam-sequenza-v1")
fixture=base/"test_sequenza.py"
assert hashlib.sha256(fixture.read_bytes()).hexdigest()=="55fa48bc9b0e64a9d73cc097ee98322473d03a14cb4d13781e58092f927ffda0"
sys.path.insert(0,str(base))
import test_sequenza as legacy
from sequenza import DecamSequence
state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=state.read_bytes()
args,_=legacy.make("noApprovedCause")
original=args["acquire"]
seen=[]
def pack(value):
    return b64encode(value).decode("ascii") if value is not None else None
def acquire(slot):
    field=slot["field"]
    row=original(slot)
    receipt=json.loads(row["calibration"])
    original_scope=row["record"]["scope"]
    binding={key:original_scope[key] for key in ("inputSha256","settingsSha256","catalogSha256","pixInsightSha256")}
    binding.update({key:receipt[key] for key in ("configuredGaiaSha256","filterExports")})
    data=dict(stage=len(seen)+1,scope=dict(slot),binding=binding,
              spfc=dict(receipt,formatReadback=row["formatReadback"]),
              mgc=dict(scope=dict(slot),nativeStatus={key:row["record"][key] for key in ("executeGlobal","isValid")},
                       startOrdinal=row["record"]["startOrdinal"],endOrdinal=row["record"].get("endOrdinal",row["record"]["startOrdinal"]+1),
                       outcome=row["nativeOutcome"]),
              time={key:row[key].isoformat().replace("+00:00","Z") for key in ("startUtc","endUtc")},
              calibrated=pack(row["calibratedImage"]),console=pack(row["console"]),
              model=pack(row["model"]),modelProof=row["modelReadback"])
    result=subprocess.run([node,str(here/"collauda.cjs")],input=json.dumps(data).encode(),capture_output=True,check=True)
    tested=json.loads(result.stdout)
    assert tested["negativeCases"]==3
    proof=tested["evidence"]
    assert proof["record"]["terminalDiagnostic"] is None
    for key in ("startUtc","endUtc"):
        proof[key]=datetime.fromisoformat(proof[key])
    seen.append(field)
    return dict(proof,calibration=b64decode(tested["calibration"]),calibratedImage=row["calibratedImage"],
                console=row["console"],model=row["model"])

args["acquire"]=acquire
outcome=DecamSequence().execute(**args)
assert outcome=="NEGATIVE_CAUSE_UNPROVEN" and seen==["Orion","M20"]
assert hashlib.sha256(before).hexdigest()=="8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
assert state.read_bytes()==before
print(json.dumps(dict(fields=seen,outcome=outcome,negativeChecks=6,actualNTFS=True,
                      scientificStatusFixture=True,nativePixInsight=False,canonicalAdmissionRequested=False),sort_keys=True))