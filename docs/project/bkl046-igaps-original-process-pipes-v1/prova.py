import os
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import collaudo as prior

WITNESS_SHA="72a3b3f075e11005506d0ed8e7b0f40b61925fc391f73acffaad794995e0be6b"


def case(paths, mode):
    node,coordinator,helpers,witness,kit,source,out=paths
    out=out/mode
    out.mkdir()
    here=Path(__file__).resolve().parent
    state=out/"state-replica"
    root=out/"requests"
    root.mkdir()
    c=prior.load(coordinator,"r4",prior.COORD_SHA)
    w=prior.load(witness,"witness",WITNESS_SHA)
    prior.load(helpers/"guardian_binding.py","guardian_binding",prior.BINDING_SHA)
    col=prior.load(helpers/"collect_guardian_binding.py","collector",prior.COLLECT_SHA)
    guardian=subprocess.Popen([sys.executable,"-I","-B","-S",str(here/"collaudo.py"),
        "guardian",str(coordinator),str(state)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    original=None
    try:
        ready=prior.receive(guardian,"LEASE_READY")
        original=subprocess.Popen([str(node),str(here/"original_witness.cjs")],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        native=prior.receive(original,"NATIVE_WITNESS_READY")
        obs=col.ProcessObservers(c.toolhelp)
        with obs.open(original.pid) as h1, obs.open(native["pid"]) as h2:
            facts=obs.sample({original.pid:h1,native["pid"]:h2})
            origin=facts[original.pid]
            peer=facts[native["pid"]]
            assert peer["parentPid"]==original.pid and origin["parentPid"]==os.getpid()
            prior.send(guardian,dict(command="BIND_ORIGINAL",pid=original.pid,
                creationFiletime=str(origin["creationFiletime"])))
            ack=prior.receive(guardian,"ORIGINAL_BOUND")
            lease=ready["reservation"]
            active=state/"active.json"
            record=state/(lease+"-original.json")
            expected=dict(pid=peer["pid"],creationFiletime=str(peer["creationFiletime"]))
            if mode=="foreign":
                expected["pid"]=original.pid
            elif mode=="wrongCreation":
                expected["creationFiletime"]=str(peer["creationFiletime"]+1)
            payload=dict(ack,requestId="10000000-1000-4000-9000-000000000001",reservation=lease,
                operation=w.OPERATION,commonR4ManifestSha256=w.MANIFEST,inputManifestSha256=w.INPUT_MANIFEST,
                subjectSha256="a"*64,admissionBindingSha256="b"*64,operatorPid=os.getpid(),
                guardianPid=guardian.pid,activeSha256=sha256(active.read_bytes()).hexdigest(),
                originalSha256=sha256(record.read_bytes()).hexdigest(),nativePeer=expected)
            config=dict(exe=sys.executable,server=str(here/"lease_server.py"),coordinator=str(coordinator),
                helpers=str(helpers),witness=str(witness),state=str(state),binding=payload)
            prior.send(original,dict(config=config,root=str(root),kit=str(kit),source=str(source),
                                     expectFailure={"foreign":"IGAPS_ENDPOINT_WRONG_PARENT",
                                     "wrongCreation":"LEASE_CHANNEL_NATIVE_ID"}.get(mode)))
            done=prior.receive(original,"NATIVE_WITNESS_DEPOSITED" if mode=="normal"
                               else "NATIVE_PEER_REFUSED")
            original.stdin.close()
            assert original.wait(timeout=15)==0
        assert active.is_file()
        prior.send(guardian,dict(command="RELEASE"))
        prior.receive(guardian,"LEASE_RELEASED")
        assert guardian.wait(timeout=10)==0
        assert not active.exists()
        planted=root/"10000000-1000-4000-9000-000000000001"
        if mode=="normal":
            assert len(list((planted/"numerical").glob("*.f32")))==16
            assert not (planted/"numerical-seal.json").exists()
        else:
            assert not list(root.iterdir())
        return done
    finally:
        for child in (original,guardian):
            if child and child.poll() is None:
                child.stdin.close()
                child.wait(timeout=15)


if __name__=="__main__":
    arguments=tuple(Path(p) for p in sys.argv[1:])
    report={mode:case(arguments,mode) for mode in ("normal","foreign","wrongCreation")}
    report.update(usedActualPipes=True,canonicalStateUsed=False,pixInsightStarted=False,
                  authority="FIXTURE_HANDOFF")
    with (arguments[-1]/"riepilogo.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,sort_keys=True,indent=2)
