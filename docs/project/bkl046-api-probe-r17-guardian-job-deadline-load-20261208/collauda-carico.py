"""Measure the exact guardian timer replica with single-core contention."""
from contextlib import contextmanager, ExitStack
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from statistics import median
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent
BASELINE_PIN="d11a82780dc23baf7d6e4afa47287ac480f0393a1ec0b6a100e45f54ae51161e"
WORKER = r"""
from pathlib import Path
import ctypes as c,sys,time
from ctypes import wintypes as w
k=c.WinDLL("kernel32",use_last_error=True)
k.GetCurrentProcess.restype=w.HANDLE
k.GetProcessAffinityMask.argtypes=[w.HANDLE,c.POINTER(c.c_size_t),c.POINTER(c.c_size_t)]
k.GetProcessAffinityMask.restype=w.BOOL
current,system=c.c_size_t(),c.c_size_t()
assert k.GetProcessAffinityMask(k.GetCurrentProcess(),c.byref(current),c.byref(system))
assert current.value==int(sys.argv[2])
Path(sys.argv[1]).touch(exist_ok=False)
end=time.monotonic()+30
data=123
while time.monotonic()<end:
    for _ in range(5000):
        data=(1664525*data+1013904223)&0xffffffff
"""


def need(ok,message):
    if not ok:
        raise ValueError(message)


def kernel():
    k=c.WinDLL("kernel32",use_last_error=True)
    k.GetCurrentProcess.restype=w.HANDLE
    k.GetProcessAffinityMask.argtypes=[w.HANDLE,c.POINTER(c.c_size_t),c.POINTER(c.c_size_t)]
    k.GetProcessAffinityMask.restype=w.BOOL
    k.SetProcessAffinityMask.argtypes=[w.HANDLE,c.c_size_t]
    k.SetProcessAffinityMask.restype=w.BOOL
    k.GetProcessTimes.argtypes=[w.HANDLE,*([c.POINTER(w.FILETIME)]*4)]
    k.GetProcessTimes.restype=w.BOOL
    return k


def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())


def affinity(k,handle):
    process,system=c.c_size_t(),c.c_size_t()
    check(k.GetProcessAffinityMask(handle,c.byref(process),c.byref(system)))
    return process.value


def cpu_ns(k,handle):
    values=[w.FILETIME() for _ in range(4)]
    check(k.GetProcessTimes(handle,*(c.byref(item) for item in values)))
    return sum((item.dwHighDateTime<<32)|item.dwLowDateTime for item in values[2:])*100


@contextmanager
def one_core(k):
    me=k.GetCurrentProcess()
    original=affinity(k,me)
    need(original>0,"No active core")
    core=original & -original
    check(k.SetProcessAffinityMask(me,core))
    try:
        need(affinity(k,me)==core,"Core scope changed")
        yield core
    finally:
        check(k.SetProcessAffinityMask(me,original))


def stop(child):
    if child.poll() is None:
        child.terminate()
        child.wait(timeout=5)


def begin_contention(k,root,core,stack):
    participants=[]
    for i in range(2):
        ready=root/("cpu-ready-"+str(i))
        child=subprocess.Popen([sys.executable,"-I","-S","-B","-c",WORKER,str(ready),str(core)],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
        stack.callback(stop,child)
        until=time.monotonic()+5
        while not ready.exists():
            need(child.poll() is None and time.monotonic()<until,"Contention worker not ready")
            time.sleep(0.01)
        need(affinity(k,int(child._handle))==core,"Unexpected worker affinity")
        participants.append(child)
    return participants


def run_trial(root,case,api,k,core,replica):
    with ExitStack() as stack:
        peers=begin_contention(k,root,core,stack) if case=="contended" else []
        samples=[cpu_ns(k,int(child._handle)) for child in peers]
        start=time.perf_counter_ns()
        window={}

        def after_expiry():
            need(all(child.poll() is None for child in peers),"Worker exited before deadline observation")
            window["wall"]=time.perf_counter_ns()-start
            window["cpu"]=sum(cpu_ns(k,int(child._handle))-before
                              for child,before in zip(peers,samples,strict=True))
            if peers:
                need(window["cpu"]*2>window["wall"],"Contention did not use half of assigned core")
            for child in peers:
                stop(child)

        result=replica["run"](api,root,"expired_while_running",after_expiry)
        wall,cpu=window["wall"],window["cpu"]
        need(result["expired"] and not result["releaseAcknowledged"] and result["retainedOnExpiry"] and
             not result["effectObserved"],"Expiry safety case")
        return dict(waitedMilliseconds=round(wall/1e6,3),participantCpuMilliseconds=round(cpu/1e6,3),
                    observationDelayMilliseconds=round(result["observerDelayNs"]/1e6,3),
                    releaseRefused=True,reservationRetained=True,effectObserved=False,
                    resumed=result["resumedBeforeDeadline"],reachedWitnessBarrier=result["reachedWitnessBarrier"])


def main(report,mount):
    mount=mount.resolve(strict=True)
    need(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED" and mount.drive=="O:" and
        not report.exists(),"Use DSG-Shared, isolated O: target and fresh report")
    bank=ROOT/"collauda-scadenza.py"
    need(sha256(bank.read_bytes()).hexdigest()==BASELINE_PIN,"Deadline fixture changed")
    replica=runpy.run_path(str(bank))
    source=bank.read_bytes().decode("utf-8-sig").replace("\r\n","\n")
    old="""            need(parent.receive()=={"resumed":True,"reason":None},"Unexpected initial deadline")
            wait_ready(folder/"ready")"""
    new="""            resume_reply=parent.receive()
            need(resume_reply in ({"resumed":True,"reason":None},
                                  {"resumed":False,"reason":"R4_JOB_LOCAL_DEADLINE_REACHED"}),
                 "Unexpected resume status")
            if case=="valid":
                need(resume_reply["resumed"],"Live control did not resume")
                wait_ready(folder/"ready")"""
    need(source.count(old)==1,"Exact fixture adaptation")
    source=source.replace(old,new)
    insertion="""        return dict(expired=expired,resumedBeforeDeadline=resumed,effectObserved=not expired,"""
    adapted="""        return dict(expired=expired,resumedBeforeDeadline=resume_reply["resumed"] if resumed else False,
                    reachedWitnessBarrier=(folder/"ready").exists(),effectObserved=not expired,"""
    need(source.count(insertion)==1,"Exact outcome adaptation")
    source=source.replace(insertion,adapted)
    run_signature="def run(api, folder, case):"
    expiry_hook='            elapsed=guardian.receive()'
    need(source.count(run_signature)==source.count(expiry_hook)==1,"Exact timing instrumentation")
    source=source.replace(run_signature,"def run(api, folder, case, after_expiry):")
    source=source.replace(expiry_hook,expiry_hook+"\n            after_expiry()")
    scope={"__name__":"deadline_load_replica","__file__":str(bank)}
    exec(compile(source,str(bank),"exec"),scope)
    replica=scope
    api=replica["BASE"]["load_api"]()
    k=kernel()
    result={"withoutAdditionalLoad":[],"contended":[]}
    with one_core(k) as core:
        for i in range(6):
            # Alternate order to distribute time-dependent host effects.
            order=("withoutAdditionalLoad","contended") if i%2==0 else ("contended","withoutAdditionalLoad")
            for case in order:
                with tempfile.TemporaryDirectory(prefix="DSG-custody-",dir=mount) as tmp:
                    result[case].append(run_trial(Path(tmp),case,api,k,core,replica))
    def summarize(rows):
        delays=[row["observationDelayMilliseconds"] for row in rows]
        return dict(trials=len(rows),medianMilliseconds=median(delays),maximumMilliseconds=max(delays),
                    reachedWitnessBarrier=sum(row["reachedWitnessBarrier"] for row in rows),
                    resumed=sum(row["resumed"] for row in rows))
    value=dict(schema="BKL046_R17_JOB_DEADLINE_LOAD_REPLICA_V1",samples=result,
        summary={case:summarize(rows) for case,rows in result.items()},
        fixtureSha256=BASELINE_PIN,logicalCoreCount=1,additionalCpuWorkers=2,
        testDeadlineMilliseconds=2500,canonicalRegistryAccesses=0,
        nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(value,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(value["summary"],sort_keys=True))


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
