"""Fixture scientific parent that receives the controller handoff and reports an exit."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from conferma import wire
from ingresso_padre import bind_parent_handoff
from rilascio import write_exit_evidence

state,work,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
with bind_parent_handoff(sys.stdin.buffer,state=state,work_base=work) as (authority,admitted,root,claim):
    assert authority.read()==admitted
    proof=dict(reservation=admitted["reservation"],terminalSha256="a"*64,frameSha256="b"*64,
        pid=admitted["originalParentPid"]+1,creationFiletime="134400000000000000",
        exitCode=0,windowGone=True,originalHandleVerified=True)
    pin=write_exit_evidence(root/"exit-release-evidence.json",admitted=admitted,proof=proof,
        authorize_release=lambda state:dict(action="RELEASE",reservation=state["reservation"],claimSha256=claim["claimSha256"]))
    if mode=="wrongPin":
        pin="0"*64
    sys.stdout.buffer.write(wire(dict(evidenceSha256=pin,originalExitVerified=True))+b"\n")
    sys.stdout.buffer.flush()
raise SystemExit(4 if mode=="parentFailed" else 0)
