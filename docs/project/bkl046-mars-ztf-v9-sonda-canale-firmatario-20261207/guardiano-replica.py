"""Run exact R4 code against an isolated registry with a lab scan hook."""
from hashlib import sha256
from pathlib import Path
import sys

coordinator=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py")
source=Path(sys.argv[3]) if len(sys.argv)>3 else coordinator
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
isolated=Path(sys.argv[1])
candidate=Path(__file__).parent
assert isolated.resolve().is_relative_to(candidate) and isolated.name=="state"
namespace={"__file__":str(coordinator),"__name__":"r4_replica"}
exec(compile(raw,str(coordinator),"exec"),namespace)
scans=0


def scan():
    global scans
    scans+=1
    return [123] if scans>1 and sys.argv[2]=="processStillPresent" else []


with namespace["original_caller"]() as live:
    try:
        raise SystemExit(namespace["serve_bound"]("BKL-046",
            "BKL046_MARS_ZTF_ORIENTATION_ONLY",isolated,scan,live))
    except RuntimeError as exc:
        if str(exc)!="GUARDIAN_INPUT_LOST_OR_OVERSIZE":
            raise
        raise SystemExit(1)
