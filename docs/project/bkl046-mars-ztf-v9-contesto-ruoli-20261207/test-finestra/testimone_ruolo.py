"""Receive an R4 context from the exact controller in an isolated test."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/"launcher"))
sys.path.insert(0,str(HERE))
from dispaccio_ruoli import receive_role
from fonte_r4 import ProcessWitness

raw=sys.stdin.buffer.readline()
if not raw:
    raise SystemExit(0)
spec=json.loads(raw)
controller=ProcessWitness(**spec["controller"])
try:
    with receive_role(role="observer",nonce=spec["nonce"],controller=controller,
            state=spec["state"],work_base=spec["workBase"],seconds=5) as (authority,admitted,work,claim):
        assert authority.read()==admitted and work.name==admitted["reservation"]
        print(json.dumps(dict(contextReopened=True,parent=admitted["originalParentPid"],
            claimSha256=claim["claimSha256"])),flush=True)
        sys.stdin.buffer.readline()
except (OSError,ValueError) as exc:
    print(json.dumps(dict(contextReopened=False,reason=str(exc))),flush=True)
finally:
    controller.close()
