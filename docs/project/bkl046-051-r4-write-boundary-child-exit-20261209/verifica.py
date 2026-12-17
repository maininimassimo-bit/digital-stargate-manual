"""Stop real Windows child processes at fixture registry write boundaries."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


PINS={"R11":"8357719715ee86345da84a0ea5a18d44c2dabf4c5242d0c6738823b8ed068294",
      "F06":"43b3231c661507fc4177fbec893bf9f68d3da68508852517489ae5c3a8f6e74d"}
EXPECTED_BLOCK="UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY"
F06_OPERATION="05664aa9514d4debb235d72284e00693"
CRASH_EXIT=33


def check(ok,details):
    if not ok:
        raise ValueError(details)


def child(source,state,mode,scenario):
    check(state.name=="state" and state.parent.parent.name.startswith("dsg-r4-crash-boundary-"),
          "Tests only support an isolated temporary registry")
    payload=source.read_bytes()
    check(sha256(payload).hexdigest()==PINS[mode],"Module pin mismatch")
    env={"__name__":"dsg_crash_fixture"}
    exec(compile(payload,str(source),"exec"),env)
    raw_writer=env["write_new"]
    calls=[]
    def scanner():
        calls.append("scan")
        return ()
    def before():
        calls.append("before")
    def write(path,value):
        raw_writer(path,value)
        if (scenario=="after-active" and Path(path).name=="active.json") or (
                scenario=="after-receipt" and Path(path).name.endswith("-released.json")):
            os._exit(CRASH_EXIT)
    env["write_new"]=write
    f06=mode=="F06"
    lease=env["Lease"]("BKL-051" if f06 else "BKL-046",F06_OPERATION if f06 else "ISOLATED_R11_CRASH_CASE",
                       state=state,scanner=scanner,**({} if f06 else {"checked_release":True}))
    if mode=="R11":
        record_writer=lease.write_record
        def write_record(name,value):
            record_writer(name,value)
            if scenario=="after-active" and name=="active.json":
                os._exit(CRASH_EXIT)
        lease.write_record=write_record
    try:
        try:
            lease.acquire(**({"before_claim":before} if f06 else {}))
        except RuntimeError as err:
            print(json.dumps({"outcome":str(err),"callbacks":calls}))
            return
        if mode=="R11":
            lease.write_record(lease.record["reservation"]+"-original.json",{"testFixture":True})
        lease.release_after_exit(0,**({"before_commit":before} if f06 else {"execution_check":before}))
        print(json.dumps({"outcome":"RELEASED","callbacks":calls}))
    finally:
        lease.close_handle()


def main(r11,f06,out):
    inputs={"R11":r11,"F06":f06}
    proof={}
    def invoke(state,mode,scenario):
        return subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"child",
                               str(inputs[mode]),str(state),mode,scenario],
                              capture_output=True,text=True,timeout=12)
    with tempfile.TemporaryDirectory(prefix="dsg-r4-crash-boundary-") as raw:
        scratch=Path(raw).resolve(strict=True)
        for owner in inputs:
            for scenario in ("after-active","after-receipt","control"):
                case=scratch/(owner+"-"+scenario)
                case.mkdir()
                state=case/"state"
                result=invoke(state,owner,scenario)
                if scenario=="control":
                    check(result.returncode==0 and json.loads(result.stdout)["outcome"]=="RELEASED",result.stderr)
                    check(not (state/"active.json").exists(), "Positive control left active")
                    proof[case.name]=dict(released=True,active=False)
                    continue
                check(result.returncode==CRASH_EXIT and not result.stdout and not result.stderr,
                      (case.name,result.returncode,result.stderr))
                active=state/"active.json"
                first=active.read_bytes()
                reservation=json.loads(first)["reservation"]
                acquired=state/(reservation+"-acquired.json")
                receipt=state/(reservation+"-released.json")
                check(acquired.is_file()==(scenario=="after-receipt") and
                      receipt.is_file()==(scenario=="after-receipt"),"Overlap in fixture write boundary")
                if receipt.is_file():
                    check(json.loads(receipt.read_bytes())["reservation"]==reservation,"Wrong fixture receipt")
                snapshot={p.name:sha256(p.read_bytes()).hexdigest() for p in state.iterdir() if p.name!="host.lock"}
                after={}
                for next_client in inputs:
                    attempt=invoke(state,next_client,"control")
                    check(attempt.returncode==0,attempt.stderr)
                    observed=json.loads(attempt.stdout)
                    check(observed=={"outcome":EXPECTED_BLOCK,"callbacks":[]},"Unexpected restart behavior")
                    after[next_client]=observed["outcome"]
                    check(snapshot=={p.name:sha256(p.read_bytes()).hexdigest() for p in state.iterdir()
                                     if p.name!="host.lock"},"Restart altered registry files")
                proof[case.name]=dict(exitCode=CRASH_EXIT,active=True,acquired=acquired.is_file(),
                                      releasedReceipt=receipt.is_file(),restart=after,unchanged=True)
    data=dict(schema="DSG_R4_WRITE_BOUNDARY_NTFS_CHILD_EXIT_V1",pins=PINS,cases=proof,
              realProcessTermination=True,powerLossSimulated=False,productionAuthorityChecked=False,
              canonicalStateAccessed=False,admissionRequested=False,pixInsightStarted=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="child":
        child(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],sys.argv[5])
    else:
        main(*(Path(v) for v in sys.argv[1:]))

