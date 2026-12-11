"""Use installed R4 code on isolated registries with real Windows child handles."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
from queue import Queue

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lease_server as server
import verifica

OP="BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001"
BILINEAR="BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def receive(child,status,timeout=20):
    queue=Queue()
    Thread(target=lambda:queue.put(child.stdout.readline()),daemon=True).start()
    raw=queue.get(timeout=timeout)
    if not raw:
        raise ValueError(f"No response while waiting for {status}")
    message=json.loads(raw)
    assert message["status"]==status,message
    return message


def send(child,message):
    child.stdin.write(json.dumps(message).encode()+b"\n")
    child.stdin.flush()


def fixture(node, coordinator, bank, root, mode):
    lab=root/mode
    lab.mkdir()
    state=lab/"state-replica"
    outputs=lab/"outputs"
    outputs.mkdir()
    operation=BILINEAR if mode=="otherOperation" else OP
    coordinator_module=server.load(coordinator,"pinned_coordinator",server.COORD_SHA)
    server.load(HERE/"guardian_binding.py","guardian_binding",server.BINDING_SHA)
    collector=server.load(HERE/"collect_guardian_binding.py","collector",server.COLLECT_SHA)
    profile=server.load(HERE/"lease_witness.py","aperture_witness",server.WITNESS_SHA)
    guard=subprocess.Popen([sys.executable,"-I","-S","-B",__file__,"guardian",str(coordinator),
                            str(state),operation],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    original=None
    try:
        ready=receive(guard,"LEASE_READY")
        original=subprocess.Popen([str(node),str(HERE/"original_witness.cjs")],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        child=receive(original,"NATIVE_WITNESS_READY")
        observer=collector.ProcessObservers(coordinator_module.toolhelp)
        with observer.open(original.pid) as a, observer.open(child["pid"]) as b:
            facts=observer.sample({original.pid:a,child["pid"]:b})
            owner=facts[original.pid]
            native=facts[child["pid"]]
            assert owner["parentPid"]==os.getpid() and native["parentPid"]==original.pid
            send(guard,{"command":"BIND_ORIGINAL","pid":original.pid,
                        "creationFiletime":str(owner["creationFiletime"])})
            ack=receive(guard,"ORIGINAL_BOUND")
            reservation=ready["reservation"]
            active=state/"active.json"
            case=state/(reservation+"-original.json")
            request="10000000-1000-4000-9000-000000000001"
            peer={"pid":native["pid"],"creationFiletime":str(native["creationFiletime"])}
            if mode=="wrongBirth":
                peer["creationFiletime"]=str(native["creationFiletime"]+1)
            binding={**ack,"requestId":request,"reservation":reservation,"operation":OP,
                     "subjectSha256":"a"*64,"admissionBindingSha256":"b"*64,
                     "commonR4ManifestSha256":profile.MANIFEST,"inputManifestSha256":profile.INPUT_MANIFEST,
                     "activeSha256":sha(active),"originalSha256":sha(case),
                     "operatorPid":os.getpid(),"guardianPid":guard.pid,"nativePeer":peer}
            config={"exe":sys.executable,"server":str(HERE/"lease_server_fixture.py"),
                    "coordinator":str(coordinator),"helpers":str(HERE),"witness":str(HERE/"lease_witness.py"),
                    "state":str(state),"binding":binding}
            failure={"otherOperation":"IGAPS_LEASE_RECORD_BINDING","wrongBirth":"LEASE_CHANNEL_NATIVE_ID"}.get(mode)
            send(original,{"config":config,"inputRoot":str(bank),"outputRoot":str(outputs),
                           "expectedFailure":failure})
            message=receive(original,"APERTURE_PEER_REFUSED" if failure else "APERTURE_WITNESS_SEALED",180)
            if failure:
                assert not list(outputs.iterdir()) and not (state/(reservation+"-released.json")).exists()
                assert active.is_file()
            else:
                proof=verifica.verify(outputs/request,bank/"oracolo.json",bank/"manifest-calcolo.json",
                                      message["seal"]["sha256"])
                assert proof["verifiedCases"]==562 and proof["comparedApertures"]==1124
                assert original.poll() is None and active.is_file()
                message["oracleReadback"]=proof
        original.stdin.close()
        assert original.wait(timeout=20)==0
        if failure:
            guard.stdin.close()
            guard.wait(timeout=10)
            assert active.is_file()
            message["replicaLeaseRetained"]=True
        else:
            send(guard,{"command":"RELEASE"})
            receive(guard,"LEASE_RELEASED")
            assert guard.wait(timeout=10)==0
            assert not active.exists()
            message["replicaLeaseReleased"]=True
        print(mode,message["status"],flush=True)
        return message
    finally:
        for child in (original,guard):
            if child and child.poll() is None:
                child.stdin.close()
                child.wait(timeout=20)


if __name__=="__main__":
    if sys.argv[1]=="guardian":
        coordinator,state=map(Path,sys.argv[2:4])
        assert state.name=="state-replica" and sys.argv[4] in (OP,BILINEAR)
        package=server.load(coordinator,"r4_guardian",server.COORD_SHA)
        sys.exit(package.serve_bound("BKL-046",sys.argv[4],state,lambda:[],os.getppid))
    node,coordinator,bank,root=map(Path,sys.argv[1:])
    output={mode:fixture(node,coordinator,bank,root,mode) for mode in ("otherOperation","wrongBirth","positive")}
    output.update(usedRealPipesAndProcessHandles=True,canonicalStateUsed=False,pixInsightStarted=False)
    with (root/"riepilogo.json").open("x",encoding="utf-8") as stream:
        json.dump(output,stream,sort_keys=True,indent=2)
