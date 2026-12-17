"""Fixture parent that collects the exit of a real, non-PixInsight child."""
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).parent))
from applicazione import observe_spawn
from rilascio import write_exit_evidence,process_exited

data=json.loads(sys.stdin.buffer.readline())
child=subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read()"],
    stdin=subprocess.PIPE)
observed=observe_spawn(child)
try:
    child.stdin.close()
    code=process_exited(child,observed,4)
    proof=dict(reservation=data["admitted"]["reservation"],terminalSha256="a"*64,frameSha256="b"*64,
        pid=child.pid,creationFiletime=str(observed.creation),exitCode=code,windowGone=True,originalHandleVerified=True)
    evidence=write_exit_evidence(Path(data["evidence"]),admitted=data["admitted"],proof=proof,
        authorize_release=lambda verified:{"action":"RELEASE","reservation":verified["reservation"],"claimSha256":"c"*64})
    print(json.dumps(dict(evidenceSha256=evidence,observedExit=code)),flush=True)
finally:
    observed.close()
raise SystemExit(4 if data["mode"]=="parentFailed" else 0)
