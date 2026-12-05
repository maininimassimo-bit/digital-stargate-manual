import json
import os
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import collaudo as prior


def main(coordinator,helpers,witness,kit,storage,source,out,node):
    here=Path(__file__).resolve().parent
    w=prior.load(witness,"lease_witness",
        "72a3b3f075e11005506d0ed8e7b0f40b61925fc391f73acffaad794995e0be6b")
    c=prior.load(coordinator,"verified_r4",prior.COORD_SHA)
    prior.load(helpers/"guardian_binding.py","guardian_binding",prior.BINDING_SHA)
    co=prior.load(helpers/"collect_guardian_binding.py","collector",prior.COLLECT_SHA)
    output=out/"requests"
    output.mkdir()
    state=out/"state-replica"
    guardian=subprocess.Popen([sys.executable,"-I","-S","-B",str(here/"collaudo.py"),
        "guardian",str(coordinator),str(state)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    original=worker=None
    try:
        ready=prior.receive(guardian,"LEASE_READY")
        original=subprocess.Popen([sys.executable,"-I","-S","-B","-c",
            "import sys; sys.stdin.buffer.read()"],stdin=subprocess.PIPE)
        observer=co.ProcessObservers(c.toolhelp)
        with observer.open(original.pid) as handle:
            fact=observer.sample({original.pid:handle})[original.pid]
        prior.send(guardian,dict(command="BIND_ORIGINAL",pid=original.pid,
                                 creationFiletime=str(fact["creationFiletime"])))
        ack=prior.receive(guardian,"ORIGINAL_BOUND")
        identity=ready["reservation"]
        active=state/"active.json"
        record=state/(identity+"-original.json")
        payload=dict(ack,requestId="10000000-1000-4000-9000-000000000001",reservation=identity,
            operation=w.OPERATION,commonR4ManifestSha256=w.MANIFEST,
            inputManifestSha256=w.INPUT_MANIFEST,subjectSha256="a"*64,admissionBindingSha256="b"*64,
            operatorPid=os.getpid(),guardianPid=guardian.pid,activeSha256=sha256(active.read_bytes()).hexdigest(),
            originalSha256=sha256(record.read_bytes()).hexdigest())
        config=dict(exe=sys.executable,server=str(here/"lease_server.py"),coordinator=str(coordinator),
                    helpers=str(helpers),witness=str(witness),state=str(state),binding=payload)
        worker=subprocess.Popen([str(node),str(here/"collaudo-node.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        prior.send(worker,dict(config=config,root=str(output),kit=str(kit),source=str(source),storagePath=str(storage)))
        prior.receive(worker,"STAGED_UNDER_LIVE_R4")
        original.stdin.close()
        assert original.wait(timeout=10)==0
        worker.stdin.write(b"observe-exit\n")
        worker.stdin.flush()
        done=prior.receive(worker,"REFUSED_AFTER_EXIT")
        worker.stdin.close()
        assert worker.wait(timeout=15)==0
        assert active.is_file() and not (state/(identity+"-released.json")).exists()
        prior.send(guardian,dict(command="RELEASE"))
        prior.receive(guardian,"LEASE_RELEASED")
        assert guardian.wait(timeout=10)==0
        assert not active.exists()
    finally:
        for child in (worker,original,guardian):
            if child and child.poll() is None:
                child.stdin.close()
                child.wait(timeout=15)
    report=dict(done,realWindowsOriginalHandle=True,storageUsedBoundLeaseChannel=True,
        replicaR4ReleasedAfterRefusal=True,canonicalStateUsed=False,pixInsightStarted=False)
    with (out/"riepilogo.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,sort_keys=True,indent=2)


if __name__=="__main__":
    main(*(Path(p) for p in sys.argv[1:]))
