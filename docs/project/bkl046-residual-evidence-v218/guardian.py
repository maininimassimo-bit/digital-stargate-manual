"""Run the pinned installed R4 guardian against isolated state and real test children."""
import argparse
import ctypes
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
from threading import Thread


def check(ok,label):
    if not ok:
        raise RuntimeError(label)


def digest(data):
    return sha256(data).hexdigest()


def pinned(source, expected):
    raw=source.read_bytes()
    check(digest(raw)==expected,"installed R4 bytes changed: "+source.name)
    return raw


def config():
    return json.loads(Path(__file__).with_name("protocollo.json").read_bytes())


def guardian(base,state):
    spec=config()
    code=pinned(base/"coordinator.py",spec["r4Pins"]["coordinator.py"])
    ns={"__name__":"qualified_isolated_guardian"}
    exec(compile(code,str(base/"coordinator.py"),"exec"),ns)
    check(state.is_absolute() and state.drive.upper()=="O:" and
          state.parent.name in ("prova","replay") and state.name in spec["scenarios"] and
          state.resolve().parent.parent == Path(__file__).resolve().parent,
          "isolated state only")
    check(state != ns["STATE"] and not state.is_relative_to(ns["STATE"]),"canonical registry excluded")
    try:
        ns["serve"]("BKL-046","BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001",state=state)
    except (ValueError, RuntimeError, OSError) as error:
        print(json.dumps({"status":"ISOLATED_REFUSAL","reason":str(error)}),flush=True)
        return 3
    return 0


def start(args):
    return subprocess.Popen([sys.executable,"-I","-B","-S",*map(str,args)],stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             text=True,creationflags=subprocess.CREATE_NO_WINDOW)


def ready(stream):
    replies=queue.Queue()
    def pump():
        for line in stream:
            replies.put(line)
        replies.put(None)
    Thread(target=pump,daemon=True).start()
    return replies


def receive(replies,status):
    lines=[]
    for _ in range(15):
        line=replies.get(timeout=15)
        if line is None:
            raise RuntimeError("guardian ended before "+status+" "+str(lines[-2:]))
        try:
            report=json.loads(line)
        except json.JSONDecodeError:
            lines.append(line.rstrip())
            continue
        check(report["status"]==status,"unexpected guardian reply: "+json.dumps(report))
        return report
    raise RuntimeError("guardian reply not found")


def send(process,obj):
    process.stdin.write(json.dumps(obj)+"\n")
    process.stdin.flush()


def born(process):
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.GetProcessTimes.argtypes=[w.HANDLE]+[ctypes.POINTER(w.FILETIME)]*4
    kernel.GetProcessTimes.restype=w.BOOL
    values=[w.FILETIME() for _ in range(4)]
    check(kernel.GetProcessTimes(w.HANDLE(int(process._handle)),
          *(ctypes.byref(value) for value in values)), "test child creation timestamp")
    return str((values[0].dwHighDateTime<<32)|values[0].dwLowDateTime)


def cleanup(process):
    if process is None:
        return
    if process.stdin and not process.stdin.closed:
        process.stdin.close()
    try:
        process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        # The process was created by this harness and remains pinned by Popen.
        process.terminate()
        process.wait(timeout=5)
        raise RuntimeError("own test helper failed to exit on EOF")


def observe_process(base,root,scenario):
    script=Path(__file__).resolve()
    state=root/scenario
    state.mkdir()
    process=child=peer=None
    try:
        if scenario=="preexisting":
            child=start(["-c","import sys; sys.stdin.readline()"])
            creation=born(child)
        process=start([script,"--guardian",base,state])
        replies=ready(process.stdout)
        reservation=receive(replies,"LEASE_READY")["reservation"]
        active=state/"active.json"
        acquired=state/(reservation+"-acquired.json")
        original=state/(reservation+"-original.json")
        release=state/(reservation+"-released.json")
        check(active.read_bytes()==acquired.read_bytes(),"active/acquired record bytes")
        if scenario=="contention":
            peer=start([script,"--guardian",base,state])
            reply=receive(ready(peer.stdout),"ISOLATED_REFUSAL")
            check("HOST_BUSY_OR_LOCK_UNAVAILABLE" in reply["reason"] and peer.wait(timeout=15)==3,
                  "kernel exclusive lock")
        if child is None:
            code=37 if scenario=="failed-child" else 0
            child=start(["-c",f"import sys; sys.stdin.readline(); sys.exit({code})"])
            creation=born(child)
        request_creation=str(int(creation)+1) if scenario=="wrong-creation" else creation
        send(process,dict(command="BIND_ORIGINAL",pid=child.pid,creationFiletime=request_creation))
        reasons={"preexisting":"PREEXISTING_PARENT_NO_ADOPTION",
                 "wrong-creation":"LAUNCH_HANDLE_IDENTITY_MISMATCH"}
        if scenario in reasons:
            reply=receive(replies,"ISOLATED_REFUSAL")
            check(reply["reason"]==reasons[scenario] and process.wait(timeout=15)==3 and
                  not original.exists() and not release.exists() and active.exists(),
                  "no original attestation or release on identity refusal")
            return dict(originalBound=False,release=False,retained=True,refusal=reply["reason"])
        bound=receive(replies,"ORIGINAL_BOUND")
        check(bound["pid"]==child.pid and bound["creationFiletime"]==creation
              and bound["callerPid"]==os.getpid(),"real PID, birth and Windows parent")
        saved=json.loads(original.read_bytes())
        check(saved==dict(pid=child.pid,creationFiletime=int(creation),callerPid=os.getpid()),
              "persisted exact original identity")
        if scenario!="early-release":
            child.stdin.write("finish\n")
            child.stdin.flush()
            code=child.wait(timeout=10)
            check(code==(37 if scenario=="failed-child" else 0),"real exit observed")
        send(process,dict(command="RELEASE"))
        if scenario in ("early-release","failed-child"):
            reply=receive(replies,"ISOLATED_REFUSAL")
            expected="ORIGINAL_PARENT_NOT_EXITED" if scenario=="early-release" else "PARENT_FAILED_RESERVATION_RETAINED"
            check(reply["reason"]==expected and process.wait(timeout=15)==3 and
                  active.read_bytes()==acquired.read_bytes() and not release.exists(),"held lease")
            return dict(originalBound=True,release=False,retained=True,refusal=reply["reason"])
        receive(replies,"LEASE_RELEASED")
        rec=json.loads(release.read_bytes())
        check(rec["reservation"]==reservation and rec["parentExitCode"]==0 and
              rec["coordinatorPid"]==process.pid and not active.exists() and process.wait(timeout=15)==0,
              "released isolated original after zero exit")
        return dict(originalBound=True,release=True,retained=False,
                    exclusiveContentionObserved=scenario=="contention")
    finally:
        for handle in (child,peer,process):
            cleanup(handle)


def exercise(base,output):
    spec=config()
    for name,pin in spec["r4Pins"].items():
        pinned(base/name,pin)
    current=json.loads((base/"CURRENT.json").read_bytes())
    check(current["protocol"]=="DSG_PI_COMMON_COORDINATION_R4"
          and current["manifestSha256"]==spec["r4Pins"]["MANIFEST-R4.json"],"installed binding")
    check(os.environ["COMPUTERNAME"].upper()=="DSG-SHARED","exact VM")
    output = output.resolve()
    check(output.name in ("prova","replay") and output.parent == Path(__file__).resolve().parent,
          "isolated exercise directory")
    results={name:observe_process(base,output,name) for name in spec["scenarios"]}
    report=dict(schema="BKL046_DRIZZLE_R4_LIVE_OS_WITNESS_ISOLATED_V1",
        protocolSha256=digest(Path(__file__).with_name("protocollo.json").read_bytes()),
        scenarios=results,installedCoordinatorPin=spec["r4Pins"]["coordinator.py"],
        originalOsChildrenObserved=True,canonicalRegistryAccessed=False,
        nativeExecutions=0,scientificClosures=0,admissionRequested=False)
    with (output/"riepilogo.json").open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--guardian",action="store_true")
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.guardian:
        return guardian(args.root,args.output)
    exercise(args.root,args.output)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
