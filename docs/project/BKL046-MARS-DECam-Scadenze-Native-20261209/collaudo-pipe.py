"""Verify delayed connection, interrupted wait and no replay on a Windows pipe."""

import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pipe_locale import LocalPipe


CLIENT = """
import _winapi as win
import sys
from time import sleep
sleep(float(sys.argv[2]))
pipe=win.CreateFile(sys.argv[1],0x40000000,0,0,win.OPEN_EXISTING,0,0)
try:
    sleep(float(sys.argv[3]))
    try:
        written,error=win.WriteFile(pipe,b'one frame')
        assert written==9 and error==0
    except OSError as exc:
        assert float(sys.argv[3])>1 and exc.winerror in (109,232,233),exc
finally:
    win.CloseHandle(pipe)
"""


def run(case):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    with LocalPipe(endpoint) as listener:
        listener.begin_accept()
        client=subprocess.Popen([sys.executable,"-I","-S","-B","-c",CLIENT,endpoint,
                                  "5.4" if case=="delayedConnect" else "0",
                                  "0.05" if case=="delayedConnect" else "1.5"])
        try:
            since=monotonic()
            ticks=[]
            listener.accept_until(since+9,lambda:ticks.append(monotonic()))
            connected=round(monotonic()-since,3)
            if case=="delayedConnect":
                assert connected>5 and len(ticks)>12
                assert listener.poll_until(monotonic()+2,lambda:None)
                assert listener.recv_bytes(4096)==b"one frame"
                return dict(case=case,connectedAfterSeconds=connected,livenessChecks=len(ticks))
            since=monotonic()
            def guard():
                if case=="lostLease" and monotonic()-since>.4:
                    raise ValueError("FIXTURE_LEASE_LOST")
            try:
                available=listener.poll_until(since+(.5 if case=="expired" else 3),guard)
                assert case=="expired" and available is False
            except ValueError as exc:
                assert case=="lostLease" and str(exc)=="FIXTURE_LEASE_LOST"
            refused_at=round(monotonic()-since,3)
            assert .4<refused_at<1.4
            try:
                listener.poll_until(monotonic()+4,lambda:None)
            except ValueError as exc:
                assert str(exc)=="DECAM_LOCAL_PIPE_POLL"
            else:
                raise AssertionError("A fenced operation retried")
            return dict(case=case,refusedAfterSeconds=refused_at,retryRefused=True)
        finally:
            listener.close()
            assert client.wait(timeout=4)==0


if __name__=="__main__":
    cases=[run(case) for case in ("delayedConnect","expired","lostLease")]
    with Path(sys.argv[1]).open("x",encoding="ascii") as output:
        json.dump(dict(cases=cases,windowsPipe=True,pixInsightStarted=False),output,indent=2)
        output.write("\n")
