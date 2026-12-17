from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import tempfile
import time
from types import SimpleNamespace
from hashlib import sha256


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
COORD=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py")
PINS={
    "replica":"d0f78857d70990949c424cec0653ff8f50e17735fd9156a473b5a32e42e32d89",
    "custody":"f9d17462e6ed31c52886a9dac7415b2f4a1fd1eac551a3f80b966cbdd6d85664",
    "process":"fe483b726bf092f9b809bb9a8cc000ac253dbcb3e28560c8643d0029c4bfcc97",
    "publish":"d94de3ad34efe601cb73f24ccb97c843bdee0a1444b0ed1a2d89597fc7e34786",
}
CHILD = """
import json, sys, time
from pathlib import Path
from threading import Event, Thread
stopped = Event()
Thread(target=lambda: (sys.stdin.readline(),stopped.set()),daemon=True).start()
ticket = Path(sys.argv[1])/'ticket.json'
end = time.monotonic()+12
print(json.dumps({'state':'READY'}),flush=True)
while not ticket.is_file():
    if time.monotonic()>=end:
        sys.exit(41)
    if stopped.wait(.02):
        sys.exit(0)
print(json.dumps(json.loads(ticket.read_bytes()),sort_keys=True),flush=True)
if not stopped.wait(max(0,end-time.monotonic())):
    sys.exit(42)
"""


def load(path,pin):
    if sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return runpy.run_path(str(path))


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def modules():
    guard=runpy.run_path(str(HERE/"controllo.py"))
    core=load(BASE/"BKL046-Orion-XDRZ-DQ-R4-replica-20261204"/"collauda.py",PINS["replica"])
    custody=load(BASE/"BKL046-MARS-v12-custodia-testimone-20261204"/"custodia.py",PINS["custody"])
    identity=load(Path("O:/BKL046-Drizzle-catena-supervisore-v1/native_identity.py"),PINS["process"])
    publication=load(BASE/"BKL046-N11B-Drizzle-ticket-atomico-20261204"/"pubblica.py",PINS["publish"])
    return guard,core,custody,identity,publication


def worker(state, stage, reservation, mode):
    guard,core,custody,identity,publication=modules()
    print(json.dumps(identity["self_identity"]()),flush=True)
    job=json.loads(sys.stdin.readline())
    need(job["reservation"]==reservation,"worker reservation")
    now=lambda:guard["snapshot"](custody,state,reservation)
    base=now()
    k=identity["_api"]()
    caller=lambda:identity["handle_facts"](k,k.GetCurrentProcess())
    with ExitStack() as processes:
        def spawn():
            p=processes.enter_context(sp.Popen([sys.executable,"-I","-S","-B","-u","-c",CHILD,str(stage)],
                                              stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
            processes.callback(core["cleanup"],p)
            need(core["wait_record"](p)=={"state":"READY"},"child ready")
            return p
        child=spawn()
        held=identity["OriginalHandleWitness"](SimpleNamespace(child=child))
        consumer=held
        if mode=="differentProcess":
            second=spawn()
            consumer=identity["OriginalHandleWitness"](SimpleNamespace(child=second))
        live_guard=watch_guardian(job["guardianIdentity"],identity,processes)
        verify=guard["verifier"](baseline=base,current=now,frame=job["frame"],parent=caller,
            child=consumer._facts,child_identity=held.identity,guardian_alive=live_guard)
        calls=0
        def recheck():
            nonlocal calls
            calls+=1
            if mode=="alteredRecord" and calls==2:
                with (state/"active.json").open("ab") as f:
                    f.write(b" ")
            verify()

        payload=dict(schema="N11B_WINDOWS_TRANSPORT_REPLICA",mode="REPLICA",reservation=reservation,
                     child=held.identity)
        data=(json.dumps(payload,sort_keys=True)+"\n").encode()
        try:
            publication["publish"](stage,data,recheck,time.monotonic()+8)
        except ValueError as exc:
            code={"differentProcess":"N11B_TICKET_ORIGINAL_HANDLE",
                  "alteredRecord":"N11B_TICKET_REGISTRY_CHANGED"}.get(mode)
            need(str(exc)==code and not (stage/"ticket.json").exists(),"publication rejected")
            print(json.dumps({"result":code,"published":False}),flush=True)
            return
        need(mode=="success","unexpected ticket")
        observed=core["wait_record"](child)
        child.stdin.close()
        need(observed==payload and child.wait(timeout=5)==0 and held._facts()["exitCode"]==0,"child receipt")
        print(json.dumps({"result":"ORIGINAL_READ_COMPLETE","published":True}),flush=True)


def watch_guardian(expected,identity,stack):
    import ctypes
    from ctypes import wintypes as w
    k=identity["_api"]()
    k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]
    k.OpenProcess.restype=w.HANDLE
    k.CloseHandle.argtypes=[w.HANDLE]
    handle=k.OpenProcess(0x00101000,False,expected["pid"])
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    stack.callback(k.CloseHandle,handle)

    def alive():
        facts=identity["handle_facts"](k,handle)
        return facts["exited"] is False and all(facts.get(key)==value for key,value in expected.items())

    need(alive(),"guardian identity")
    return alive


def testcase(mode,core,guard):
    with tempfile.TemporaryDirectory(prefix="BKL046-XDRZ-R4-",dir="O:/") as folder,ExitStack() as stack:
        root=Path(folder)
        state=root/"state-replica"
        stage=root/"stage"
        stage.mkdir()
        guardian=stack.enter_context(sp.Popen([sys.executable,"-I","-S","-B","-c",core["ENTRY"],
                                               str(COORD),str(state),guard["OPERATION"]],
                                              stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(core["cleanup"],guardian)
        ready=core["wait_record"](guardian)
        need(ready["status"]=="LEASE_READY","replica lease")
        reservation=ready["reservation"]
        original=stack.enter_context(sp.Popen([sys.executable,"-I","-S","-B",__file__,
                           "worker",str(state),str(stage),reservation,mode],
                          stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(core["cleanup"],original)
        seen=core["wait_record"](original)
        need(seen["pid"]==original.pid,"scientific parent")
        core["cmd"](guardian,dict(command="BIND_ORIGINAL",**seen))
        bound=core["wait_record"](guardian)
        need(bound==dict(seen,status="ORIGINAL_BOUND",callerPid=os.getpid()),"parent binding")
        paths=[state/"active.json",state/f"{reservation}-original.json"]
        frame={**seen,"callerPid":bound["callerPid"],"operation":guard["OPERATION"],"reservation":reservation,
               "activeSha256":sha256(paths[0].read_bytes()).hexdigest(),"originalSha256":sha256(paths[1].read_bytes()).hexdigest()}
        core["cmd"](original,dict(frame=frame,guardianIdentity=dict(pid=guardian.pid,creationFiletime=core["process_creation"](guardian.pid)),reservation=reservation))
        reply=core["wait_record"](original)
        need(original.wait(timeout=25)==0,"parent exit")
        if mode=="success":
            need(reply==dict(result="ORIGINAL_READ_COMPLETE",published=True),"original success")
            core["cmd"](guardian,dict(command="RELEASE"))
            need(core["wait_record"](guardian)=={"status":"LEASE_RELEASED"} and guardian.wait(timeout=5)==0,
                 "replica release")
            need((state/f"{reservation}-released.json").exists(),"release record")
            return dict(mode=mode,parentBound=True,originalReadComplete=True,releasedAfterParentExit=True)
        guardian.stdin.close()
        need(guardian.wait(timeout=5)!=0 and not (state/f"{reservation}-released.json").exists() and
             not (stage/"ticket.json").exists(),"retained on failure")
        return dict(mode=mode,parentBound=True,rejected=reply["result"],retained=True)


def main():
    report=Path(sys.argv[1])
    guard,core,_,_,_=modules()
    core["read"](COORD,core["GUARD"])
    core["read"](Path(sys.executable),core["PYTHON"])
    cases=[testcase(mode,core,guard) for mode in ("success","differentProcess","alteredRecord")]
    data=dict(schema="BKL046_N11B_TICKET_ORIGINAL_HANDLE_R4_REPLICA_V1",pins=PINS,
              replicaCoordinatorSha256=core["GUARD"],cases=cases,canonicalAdmission=False,
              pixInsightStarts=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,indent=2)
        out.write("\n")
    print(json.dumps(cases))


if __name__=="__main__":
    if len(sys.argv)>2 and sys.argv[1]=="worker":
        worker(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],sys.argv[5])
    else:
        main()