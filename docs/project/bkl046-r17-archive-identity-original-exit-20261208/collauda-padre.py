"""Exercise the actual custodian watcher with the original Windows parent process."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent
SCRATCH=Path(r"O:\dsg-shared-runtime-v3")
PARENT=r"""
import json,sys,time
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
ns={"__name__":"witness_parent"}
exec(compile(raw,sys.argv[1],"exec"),ns)
job=int(sys.stdin.readline())
mode=sys.argv[2]
if mode in {"active_zero","active_failure"}:
    code="from pathlib import Path; import time; Path('witness-ready').touch(exist_ok=False); time.sleep(20); Path('effect').touch(exist_ok=False)"
    info=ns["spawn_suspended"](job,[sys.executable,"-I","-S","-B","-c",code],str(Path.cwd()))
    assert ns["member_is_bound"](info.process,job)
    assert ns["close"](job)
    assert ns["resume"](info.thread)==1
    print(info.pid,flush=True)
else:
    assert ns["close"](job)
    print("empty",flush=True)
assert sys.stdin.readline().strip()=="exit"
raise SystemExit(0 if mode.endswith("_zero") else 17)
"""


def load():
    p=ROOT/"candidato/coordinator.py"
    ns={"__name__":"guardian_fixture"}
    exec(compile(p.read_bytes(),str(p),"exec"),ns)
    return p,ns


def run(folder,mode,path,ns):
    args=[sys.executable,"-I","-S","-B","-c",PARENT,str(path),mode]
    with subprocess.Popen(args,cwd=folder,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as parent:
        original=ns["OriginalProcess"](parent.pid,os.getpid(),0)
        api=ns["LaunchHandles"]()
        identity=api.process_identity(original.handle)
        job=ns["GuardianExecution"](operation="1"*32,
                reservation="c99236a3-8900-4bfc-aae7-bb0e1bc6fa87",
                guardian=api.process_identity(api.current()),seconds=3600,
                original_exit=original.poll_exit_code)
        target=api.open_process(0x101040,False,parent.pid)
        if not target:
            raise ctypes.WinError(ctypes.get_last_error())
        witness_handle=None
        try:
            packet=job.transfer(api,target,identity)
            parent.stdin.write(packet["handle"]+"\n")
            parent.stdin.flush()
            marker=parent.stdout.readline().strip()
            if mode.startswith("active"):
                witness_handle=api.open_process(0x101000,False,int(marker))
                assert witness_handle
                until=time.monotonic()+5
                while not (folder/"witness-ready").exists():
                    assert time.monotonic()<until
                    time.sleep(.025)
            else:
                assert marker=="empty"
            parent.stdin.write("exit\n")
            parent.stdin.flush()
            assert parent.wait(timeout=5)==(0 if mode.endswith("_zero") else 17)
            until=time.monotonic()+5
            while job.parent_exit is None or job.job is not None:
                assert time.monotonic()<until,"Guardian did not observe parent termination"
                time.sleep(.025)
            reason=None
            try:
                job.require_running()
            except RuntimeError as err:
                reason=str(err)
            eligible=mode=="empty_zero"
            assert (reason is None) is eligible
            assert job.signalled is (not eligible)
            if witness_handle:
                assert api.wait(witness_handle,5000)==0
                assert not (folder/"effect").exists()
            return dict(parentExit=job.parent_exit,jobClosed=True,revocationSignalled=job.signalled,
                        wouldAllowReleaseChecks=eligible,reason=reason,childExitObserved=bool(witness_handle))
        finally:
            if witness_handle:
                assert api.close_handle(witness_handle)
            assert api.close_handle(target)
            job.close()
            original.close()


def main():
    assert os.environ["COMPUTERNAME"].upper()=="DSG-SHARED"
    p,ns=load()
    modes=("empty_zero","empty_failure","active_zero","active_failure")
    with tempfile.TemporaryDirectory(dir=SCRATCH,prefix="DSG-guardian-parent-") as work:
        result={}
        for mode in modes:
            folder=Path(work)/mode
            folder.mkdir()
            result[mode]=run(folder,mode,p,ns)
    out=Path(sys.argv[1])
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_R17_GUARDIAN_ORIGINAL_PARENT_EXIT_V1",cases=result,
                       guardianSha256=sha256(p.read_bytes()).hexdigest(),nativeAdmissionRequested=False,
                       canonicalRegistryAccesses=0,pixInsightStarted=False),f,sort_keys=True,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()
