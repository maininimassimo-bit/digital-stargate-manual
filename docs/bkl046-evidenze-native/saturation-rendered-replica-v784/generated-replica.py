
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import collaudo as prior

OPERATION="BKL046_SATURATION_CAL9560_DSG_SHARED_001"

def run(coordinator, helpers, kit, component, out, node, witness_digest):
    witness=here/"lease_witness.py"
    w=prior.load(witness,"saturation_lease_witness",witness_digest)
    c=prior.load(coordinator,"verified_r4",prior.COORD_SHA)
    prior.load(helpers/"guardian_binding.py","guardian_binding",prior.BINDING_SHA)
    co=prior.load(helpers/"collect_guardian_binding.py","collector",prior.COLLECT_SHA)
    results={}
    for mode in ("valid","wrong-bridge-parent","wrong-signature","expired","foreign-reservation"):
        output=out/mode
        output.mkdir()
        state=output/"state-replica"
        requests=output/"requests"
        requests.mkdir()
        guardian=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),
            "guardian",str(coordinator),str(state)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        witness_process=worker=None
        try:
            ready=prior.receive(guardian,"LEASE_READY")
            worker=subprocess.Popen([str(node),str(here/"original.cjs"),str(component),str(kit)],
                                    stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            witness_process=worker
            observer=co.ProcessObservers(c.toolhelp)
            with observer.open(witness_process.pid) as handle:
                info=observer.sample({witness_process.pid:handle})[witness_process.pid]
            prior.send(guardian,dict(command="BIND_ORIGINAL",pid=witness_process.pid,creationFiletime=str(info["creationFiletime"])))
            ack=prior.receive(guardian,"ORIGINAL_BOUND")
            reservation=ready["reservation"]
            active=state/"active.json"
            original=state/(reservation+"-original.json")
            request_id="10000000-1000-4000-9000-000000000001"
            payload=dict(ack,requestId=request_id,reservation=reservation,operation=OPERATION,
                commonR4ManifestSha256=w.MANIFEST,inputManifestSha256=w.INPUT_MANIFEST,
                subjectSha256="d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c",admissionBindingSha256="b"*64,operatorPid=os.getpid(),
                guardianPid=guardian.pid,activeSha256=sha256(active.read_bytes()).hexdigest(),
                originalSha256=sha256(original.read_bytes()).hexdigest())
            config=dict(exe=sys.executable,server=str(here/"lease_server.py"),coordinator=str(coordinator),
                        helpers=str(helpers),witness=str(witness),state=str(state),binding=payload)
            payload["nativePeer"]={"pid":worker.pid,"creationFiletime":str(info["creationFiletime"])}
            prior.send(worker,dict(config=config,mode=mode,root=str(requests)))
            results[mode]=prior.receive(worker,"TEST_RESULT")
            worker.stdin.write(b"finish\n")
            worker.stdin.flush()
            worker.stdin.close()
            assert worker.wait(timeout=15)==0
            assert active.is_file() and not (state/(reservation+"-released.json")).exists()
            prior.send(guardian,dict(command="RELEASE"))
            prior.receive(guardian,"LEASE_RELEASED")
            assert guardian.wait(timeout=10)==0 and not active.exists()
            results[mode]["replicaReleasedByGuardian"]=True
        finally:
            for child in (worker,witness_process,guardian):
                if child and child.poll() is None:
                    child.stdin.close()
                    child.wait(timeout=15)
    result=dict(results=results,realWindowsWitness=True,realBridgeTransport=True,generatedLauncherUsed=True,ephemeralSignedTickets=True,r4Replica=True,canonicalStateUsed=False,
                pixInsightStarted=False,witnessSourceSha256=witness_digest)
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2),encoding="utf-8")
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    action,*args=sys.argv[1:]
    if action=="guardian":
        c=prior.load(Path(args[0]),"verified_common_r4",prior.COORD_SHA)
        sys.exit(c.serve_bound("BKL-046",OPERATION,Path(args[1]),lambda:[],os.getppid))
    if action=="run":
        run(*(Path(x) for x in args[:-1]),args[-1])
