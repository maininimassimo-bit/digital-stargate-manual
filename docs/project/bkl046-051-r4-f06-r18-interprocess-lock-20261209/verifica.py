"""Exercise two OS processes on a new local NTFS registry; no production dispatch."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time


R18="3f6e90040fb5aee67d060a822bd947a93743ff6a52ae0601e29c2725639970de"
F06="ae0f09a3f0cd671ad7f8c759c8951de1d281cd1f17591f7eb866bdfa59834a0d"
F06_OPERATION="05664aa9514d4debb235d72284e00693"
PROTOCOL="DSG_PI_SERIAL_V1"


def check(ok,label):
    if not ok:
        raise ValueError(label)


def source(path,pin):
    check(sha256(path.read_bytes()).hexdigest()==pin,"Frozen source differs")
    return runpy.run_path(str(path))


def child(r18,f06,registry,signal,mode,action):
    check(registry.parent==signal.parent and registry.name=="state" and
          registry.parent.parent.name.startswith("dsg-r4-interoperability-"),"Unapproved test location")
    module=source(f06,F06) if mode=="F06" else source(r18,R18)
    use_f06=mode=="F06"
    calls=[]
    def scanner():
        calls.append("scan")
        return ()
    def before_claim():
        calls.append("before_claim")
        if action=="deny-preflight":
            raise RuntimeError("FIXTURE_PREFLIGHT_DENIED")
    def before_commit():
        calls.append("before_commit")
        if action=="deny-release":
            raise RuntimeError("FIXTURE_RELEASE_DENIED")
    def check_execution():
        calls.append("execution_check")
    kw={} if use_f06 else {"checked_release":True}
    lease=module["Lease"]("BKL-051" if use_f06 else "BKL-046",F06_OPERATION if use_f06 else "ISOLATED_R18_CONTROL",
                          state=registry,scanner=scanner,**kw)
    try:
        try:
            lease.acquire(**({"before_claim":before_claim} if use_f06 else {}))
            if not use_f06:
                lease.write_record(lease.record["reservation"]+"-original.json",
                                   {"schema":"ISOLATED_FIXTURE_ORIGINAL"})
        except OSError as error:
            status={"outcome":"BUSY","win32":error.errno,"callbacks":calls}
        except RuntimeError as error:
            status={"outcome":str(error),"callbacks":calls}
        else:
            if action=="hold":
                tmp=signal.with_suffix(".tmp")
                tmp.write_text(lease.record["reservation"],encoding="ascii")
                tmp.rename(signal)
                action=sys.stdin.readline().strip()
                check(action in {"release","fail","deny-release"},"Unexpected fixture command")
            if action=="leave":
                status={"outcome":"LEFT_FOR_FIXTURE_CLEANUP","callbacks":calls}
            else:
                try:
                    kwargs={"before_commit":before_commit} if use_f06 else {"execution_check":check_execution}
                    lease.release_after_exit(9 if action=="fail" else 0,**kwargs)
                except RuntimeError as error:
                    status={"outcome":str(error),"callbacks":calls}
                else:
                    status={"outcome":"RELEASED","callbacks":calls}
    finally:
        lease.close_handle()
    print(json.dumps(status))


def parent(r18,f06,out):
    script=str(Path(__file__).resolve())
    def start(registry,signal,mode,action):
        return subprocess.Popen([sys.executable,"-I","-S","-B",script,"child",str(r18),str(f06),
                                 str(registry),str(signal),mode,action],
                                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def finish(p,value=None):
        try:
            stdout,stderr=p.communicate(value,timeout=15)
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            raise
        if p.returncode:
            raise RuntimeError(stderr[-1800:])
        return json.loads(stdout)
    ret={}
    with tempfile.TemporaryDirectory(prefix="dsg-r4-interoperability-") as raw:
        scratch=Path(raw).resolve(strict=True)
        for owner in ("F06","R18"):
            other="R18" if owner=="F06" else "F06"
            final_actions=("release","fail","deny-release") if owner=="F06" else ("release","fail")
            for final in final_actions:
                case=scratch/(owner+"-"+final)
                case.mkdir()
                state,ready=case/"state",case/"ready"
                p=start(state,ready,owner,"hold")
                try:
                    timeout=time.monotonic()+12
                    while not ready.exists() and p.poll() is None and time.monotonic()<timeout:
                        time.sleep(.025)
                    if p.poll() is not None:
                        finish(p)
                        raise RuntimeError("Owner quit before acquiring fixture")
                    check(ready.exists(),"Owner did not acquire")
                    reservation=ready.read_text(encoding="ascii")
                    raw_record=(state/"active.json").read_bytes()
                    record=json.loads(raw_record)
                    check(record["reservation"]==reservation and record["protocol"]==PROTOCOL,"Wrong owner state")
                    blocked=finish(start(state,ready,other,"leave"))
                    check(blocked==dict(outcome="BUSY",win32=32,callbacks=[]),"Contender was not blocked by NTFS")
                    check((state/"active.json").read_bytes()==raw_record,"Contender altered the owner record")
                    result=finish(p,final+"\n")
                    receipt=state/(reservation+"-released.json")
                    if final=="release":
                        check(result["outcome"]=="RELEASED" and not (state/"active.json").exists()
                              and json.loads(receipt.read_bytes())["reservation"]==reservation,"Release incomplete")
                        after=finish(start(state,ready,other,"release"))
                        check(after["outcome"]=="RELEASED" and not (state/"active.json").exists(),
                              "Other client could not proceed after release")
                    else:
                        expected="FIXTURE_RELEASE_DENIED" if final=="deny-release" else "PARENT_FAILED_RESERVATION_RETAINED"
                        check(result["outcome"]==expected and (state/"active.json").read_bytes()==raw_record
                              and not receipt.exists(),"Failed release lost or changed retained state")
                        after=finish(start(state,ready,other,"leave"))
                        check(after==dict(outcome="UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY",callbacks=[]),
                              "Other client could reclaim retained state")
                    ret[case.name]=dict(contention=blocked,owner=result,nextClient=after)
                finally:
                    if p.poll() is None:
                        p.kill()
                        p.communicate(timeout=10)
        case=scratch/"preflight-denied"
        case.mkdir()
        state,ready=case/"state",case/"ready"
        refused=finish(start(state,ready,"F06","deny-preflight"))
        check(refused==dict(outcome="FIXTURE_PREFLIGHT_DENIED",callbacks=["scan","before_claim"])
              and not (state/"active.json").exists(),"Preflight refusal leaked a claim")
        after=finish(start(state,ready,"R18","release"))
        check(after["outcome"]=="RELEASED","Preflight refusal kept the lock")
        ret[case.name]=dict(owner=refused,nextClient=after)
    result=dict(schema="DSG_R4_R18_F06_INTERPROCESS_NTFS_FIXTURE_V1",pins=dict(r18=R18,f06=F06),
                results=ret,canonicalStateAccessed=False,nativeAdmissionRequested=False, pixInsightStarted=False,
                realAuthorityChecked=False,fixtureCallbacksOnly=True)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,indent=2,sort_keys=True)
        stream.write("\n")


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="child":
        child(*(Path(v) for v in sys.argv[2:6]),*sys.argv[6:])
    else:
        parent(*(Path(v) for v in sys.argv[1:]))

