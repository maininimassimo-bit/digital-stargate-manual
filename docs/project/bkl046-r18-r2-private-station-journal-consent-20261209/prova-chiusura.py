"""Test the exact synchronous denial boundary and the stop-and-report matrix."""
from contextlib import nullcontext, redirect_stdout
import ctypes as ct
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).parent
PINS={
    "diagnostica.py":"782ba5c18562425d6254c30b6b5007a961f157f4f14552b872f2a314430a62e3",
    "attesta.py":"d1eba3ccb207a581a6e7563612588d4656248aac2e71b2b26d6132ad4c786591",
}


def scope(name):
    path=ROOT/name
    data=path.read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(f"Pin differs: {name}")
    out=dict(__file__=str(path),__name__="station_v3_fixture")
    exec(compile(data,str(path),"exec"),out)
    return out


def syscall(runner,helper,work):
    p=runner["PAIR"]
    pair=runner["execute"](p,runner["verified"](p,"e6ae03dda9c3611e2b8b2f12331296cc9af1919d970bfded0cbabc712139e7c0"))
    baseline=pair["load_baseline"]("8153d40645d6db6320472bc1691ff875a2c50a6a34509578756f30a56594cfe9")
    bind=baseline["bind"]
    called=[]
    targeted=helper["load_stdio"]()
    for label,code in (("access",5),("privilege",1314),("stale",0),("threadOnly",5)):
        def fake(token,exe,cmd,pa,ta,inherit,flags,env,directory,start,process):
            handles=(start._obj.base.stdin,start._obj.base.stdout,start._obj.base.stderr)
            if not all(__import__("os").get_handle_inheritable(handle) for handle in handles):
                raise ValueError("Original handle-list setup did not run")
            if ct.get_last_error()!=0:
                raise ValueError("Stale last-error was not cleared at the syscall boundary")
            called.append(label)
            if label!="stale":
                ct.set_last_error(code)
            if label=="threadOnly":
                process._obj.tid=222
            return False

        def bind_case(dll,name,*args):
            if name=="CreateProcessAsUserW":
                return fake
            real=bind(dll,name,*args)
            if name=="UpdateProcThreadAttribute":
                def staled(*values):
                    ok=real(*values)
                    if ok:
                        ct.set_last_error(1234)
                    return ok
                return staled
            return real
        baseline["bind"]=bind_case
        try:
            targeted(baseline,None,set(),runner["PYTHON"],"pass",work,work/f"syscall-{label}","Fixture\\Desk")
        except helper["SynchronousCreationRefusal"] as err:
            if label not in ("access","privilege") or err.winerror!=code:
                raise
        except RuntimeError as err:
            if label not in ("stale","threadOnly") or str(err)!="Creation failed with uncertain child state":
                raise
        else:
            raise ValueError("An injected refusal was treated as success")
    return dict(injectedCases=called,staleErrorAndThreadOnlyRejectedAsUncertain=True,actualCreateInvoked=False)


def matrix(runner,helper,work,mode):
    events=[]
    source=work/"source"
    source.mkdir()
    (source/"python.exe").write_bytes(b"fixture")
    scratch=work/"scratch"
    scratch.mkdir()
    runner["PYTHON"]=source/"python.exe"
    runner["trigger"]=lambda *args:103
    names={"roleGranted":"First","roleAbsent":"Second"}
    profiles=(("control",set()),("restricted",{"synthetic"}))

    def invoke(launch,scope,token,sids,exe,work,casedir,session,station,desktop,**kwargs):
        events.append(("child",bool(sids),station))
        if mode=="early" and not sids or mode=="late" and sids and station=="Second":
            raise helper["SynchronousCreationRefusal"](5)
        if mode=="unexpected" and sids:
            raise OSError("Unclassified child-stage failure")
        return dict(userObjectsVerified=True,nativeLibraries={"gdi32.dll":0,"ole32.dll":0})

    def status(handle,out):
        out._obj.value=0
        events.append(("observedExit",handle))
        return True

    def signal(handle):
        events.append(("signal",handle))
        ct.set_last_error(5 if mode=="signalFailed" else 0)
        return mode!="signalFailed"

    def acl(sd,token):
        return {"right":sd=="First"}

    try:
        result=runner["run_live"](
            None,None,{},dict(attest=invoke,SynchronousCreationRefusal=helper["SynchronousCreationRefusal"]),
            None,dict(impl={"verify_runtime":lambda *_:None,"enumerate_runtime":lambda *_:[]},
                      restricted=lambda _:nullcontext(None),
                      process_case=lambda *_:{"exitCode":37,"restrictedListVerified":True}),
            {"scratch_directory":lambda _:nullcontext(scratch)},
            {"witness":lambda *_:b"witness"},{"must":lambda x:x,"protect":lambda *_:None},None,
            lambda label:{"ready":101,"done":102}[label],
            signal,
            lambda handle:not events.append(("close",handle)),
            lambda handle,_:0,lambda *_:0,status,
            lambda name,opened:name if opened else None,acl,None,None,b"",names,profiles,
            "fixture","owner","role","spare",2)
    except OSError:
        if mode!="unexpected":
            raise
        result=None
    terminal=[("signal",102),("observedExit",103),("close",103),("close",102),("close",101)]
    if events[-5:]!=terminal:
        raise ValueError("Broker cleanup observation changed")
    if mode=="unexpected":
        if result is not None:
            raise ValueError("Unclassified failure was swallowed")
        return dict(unclassifiedPropagated=True,terminal=terminal)
    if mode=="signalFailed":
        if (not result["brokerSignalFailed"] or result["brokerSignalWinError"]!=5
                or result["restrictedSameChildStationAndLibrariesPassed"]
                or len(result["childAttestation"])!=4):
            raise ValueError("Completion signal refusal was not retained")
        return dict(signalFailureReported=True,priorAttestations=4,terminal=terminal)
    expected=0 if mode=="early" else 3
    if len(result["childAttestation"])!=expected or len(result["records"])!=4*expected:
        raise ValueError("Completed child assessments were lost")
    denial=result["synchronousCreationRefusal"]
    if denial["childCreated"] or denial["winerror"]!=5 or result["restrictedSameChildStationAndLibrariesPassed"]:
        raise ValueError("Creation refusal promoted")
    return dict(preservedPriorAttestations=expected,preservedPriorWitnesses=4*expected,denial=denial,terminal=terminal)


def wait_cases(runner,broken=False):
    wait_log=[]
    status_log=[]
    pauses=[]
    notices=[]
    waits=iter(((258,0),(0xffffffff,6),(0,0),(0xffffffff,5)))
    exits=iter(((True,259,0),(False,0,123),(True,259,0),(True,37,0)))

    def wait(h,ms):
        code,error=next(waits)
        ct.set_last_error(error)
        wait_log.append((h,ms,code))
        return code

    def get_exit(h,code):
        ok,value,error=next(exits)
        code._obj.value=value
        ct.set_last_error(error)
        status_log.append((h,ok,value))
        return ok

    def notice(entry):
        notices.append(entry)
        if broken:
            raise BrokenPipeError(32,"fixture progress consumer closed")

    result=runner["wait_for_broker"](103,wait,get_exit,pauses.append,notice)
    expected=dict(exitCode=37,timeouts=1,waitErrors={"4294967295/5":1,"4294967295/6":1},
                  statusErrors={"123":1},inconsistentSignaled=1,
                  noticeError=dict(type="BrokenPipeError",errno=32,winerror=None) if broken else None)
    if result!=expected or pauses!=[5,5] or len(notices)!=1 or not notices[0]["custodyRetained"]:
        raise ValueError("Wait diagnostics diverge")
    if any(row[0]!=103 for row in wait_log+status_log):
        raise ValueError("Broker observation handle changed")
    return dict(wait=wait_log,status=status_log,pauses=pauses,notices=notices,result=result)


def native_control(runner):
    from ctypes import wintypes as w
    import subprocess
    k=ct.WinDLL("kernel32",use_last_error=True)
    open_process=k.OpenProcess
    open_process.argtypes=(w.DWORD,w.BOOL,w.DWORD)
    open_process.restype=w.HANDLE
    close=k.CloseHandle
    close.argtypes=(w.HANDLE,)
    close.restype=w.BOOL
    wait=k.WaitForSingleObject
    wait.argtypes=(w.HANDLE,w.DWORD)
    wait.restype=w.DWORD
    status=k.GetExitCodeProcess
    status.argtypes=(w.HANDLE,ct.POINTER(w.DWORD))
    status.restype=w.BOOL
    with subprocess.Popen([sys.executable,"-I","-S","-B","-c","import time; time.sleep(0.5); raise SystemExit(37)"]) as child:
        h=open_process(0x101000,False,child.pid)
        if not h:
            raise ct.WinError(ct.get_last_error())
        try:
            result=runner["wait_for_broker"](h,wait,status,lambda _:None,lambda _:None)
            if result!=dict(exitCode=37,timeouts=0,waitErrors={},statusErrors={},inconsistentSignaled=0,noticeError=None):
                raise ValueError("Native witness did not terminate with its expected code")
        finally:
            if not close(h):
                raise ct.WinError(ct.get_last_error())
    return result


def main(output):
    helper=scope("attesta.py")
    with tempfile.TemporaryDirectory(prefix="v3-station-tmp-",dir=ROOT.resolve(strict=True)) as tmp:
        path=Path(tmp).resolve(strict=True)
        if path.parent!=ROOT.resolve(strict=True) or not path.name.startswith("v3-station-tmp-"):
            raise ValueError("Unexpected temporary directory")
        with redirect_stdout(StringIO()):
            selected=syscall(scope("diagnostica.py"),helper,path)
            summary={}
            for mode in ("early","late","unexpected","signalFailed"):
                cell=path/mode
                cell.mkdir()
                summary[mode]=matrix(scope("diagnostica.py"),helper,cell,mode)
    evidence=dict(schema="BKL046_R18_V4_BROKER_TERMINAL_FIXTURE_V1",syscall=selected,matrix=summary, waitCases=wait_cases(scope("diagnostica.py")), brokenProgress=wait_cases(scope("diagnostica.py"), True), ordinaryExit=native_control(scope("diagnostica.py")),
                  fixtureOnly=True,elevationRequested=False,nativeExecutions=0,productionQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(evidence,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
