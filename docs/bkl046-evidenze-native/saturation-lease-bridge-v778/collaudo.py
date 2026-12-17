from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

COORD_SHA="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
COLLECT_SHA="8773c1643fd6aa56083e068856ff3b7f6f3bb01278e533002658fd955a197315"
BINDING_SHA="baced3404c75a45fbb0d8a515c170ad78a018150152a990f08a57015233c9a52"


def load(path,name,pin=None):
    raw=path.read_bytes()
    if pin and sha256(raw).hexdigest()!=pin:
        raise ValueError("Unexpected source pin: "+name)
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module


def send(process,value):
    process.stdin.write(json.dumps(value).encode()+b"\n")
    process.stdin.flush()


def receive(process,expected):
    value=json.loads(process.stdout.readline())
    assert value["status"]==expected
    return value


def main(coordinator, helpers, output):
    state=output/"replica-state"
    c=load(coordinator,"verified_common_r4",COORD_SHA)
    load(helpers/"guardian_binding.py","guardian_binding",BINDING_SHA)
    col=load(helpers/"collect_guardian_binding.py","collector",COLLECT_SHA)
    w=load(Path(__file__).with_name("lease_witness.py"),"witness")
    source=Path(__file__).resolve()
    base=[sys.executable,"-I","-B","-S",str(source)]
    guardian=subprocess.Popen(base+["guardian",str(coordinator),str(state)],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    witness=None
    seen={}
    try:
        ready=receive(guardian,"LEASE_READY")
        witness=subprocess.Popen([sys.executable,"-I","-B","-S","-c",
                                  "import sys; sys.stdin.buffer.read()"],stdin=subprocess.PIPE)
        observer=col.ProcessObservers(c.toolhelp)
        with observer.open(witness.pid) as handle:
            facts=observer.sample({witness.pid:handle})[witness.pid]
        send(guardian,dict(command="BIND_ORIGINAL",pid=witness.pid,
                           creationFiletime=str(facts["creationFiletime"])))
        bound=receive(guardian,"ORIGINAL_BOUND")
        rec=state/f"{ready['reservation']}-original.json"
        active=state/"active.json"
        b=dict(bound,requestId="10000000-1000-4000-9000-000000000001",
            reservation=ready["reservation"],operation=w.OPERATION,commonR4ManifestSha256=w.MANIFEST,
            subjectSha256="a"*64,admissionBindingSha256="b"*64, inputManifestSha256=w.INPUT_MANIFEST,
            operatorPid=os.getpid(),guardianPid=guardian.pid,activeSha256=sha256(active.read_bytes()).hexdigest(),
            originalSha256=sha256(rec.read_bytes()).hexdigest())
        with w.LeaseWitness(state,b,col,observer) as good:
            assert good.check()=={k:b[k] for k in w.OUTPUT}
            wrong=b|{"creationFiletime":str(int(b["creationFiletime"])+1)}
            try:
                with w.LeaseWitness(state,wrong,col,observer):
                    raise AssertionError("Accepted reused identity")
            except ValueError as error:
                assert str(error)=="IGAPS_LEASE_ORIGINAL_FILETIME"
                seen["samePidOtherBirth"]=str(error)
            wrong=b|{"reservation":"20000000-2000-4000-9000-000000000002"}
            try:
                with w.LeaseWitness(state,wrong,col,observer):
                    raise AssertionError("Accepted other reservation")
            except ValueError as error:
                assert str(error)=="IGAPS_LEASE_RECORD_BINDING"
                seen["foreignReservation"]=str(error)
            with w.LeaseWitness(state,b,col,observer) as watch:
                original=rec.read_bytes()
                try:
                    rec.write_bytes(original+b"\n")
                    for key,reason in (("changedOriginal","IGAPS_LEASE_RECORD_HASH"),
                                       ("retryOnFailed","IGAPS_LEASE_SESSION_CLOSED_OR_FAILED")):
                        try:
                            watch.check()
                        except ValueError as error:
                            assert str(error)==reason
                            seen[key]=reason
                        else:
                            raise AssertionError("Accepted changed record")
                finally:
                    rec.write_bytes(original)
                    info=rec.stat()
                    os.utime(rec, ns=(info.st_atime_ns,info.st_mtime_ns-2_000_000_000))
            try:
                good.check()
            except ValueError as error:
                assert str(error)=="IGAPS_LEASE_RECORD_IDENTITY_CHANGED"
                seen["restoredBytesDifferentMetadata"]=str(error)
            else:
                raise AssertionError("Accepted rewritten record")
            with w.LeaseWitness(state,b,col,observer) as exit_watch:
                witness.stdin.close()
                assert witness.wait(timeout=10)==0
                try:
                    exit_watch.check()
                except ValueError as error:
                    assert str(error)=="ORIGINAL_PROCESS_NOT_LIVE"
                    seen["witnessExited"]=str(error)
                else:
                    raise AssertionError("Accepted exited witness")
        send(guardian,dict(command="RELEASE"))
        receive(guardian,"LEASE_RELEASED")
        assert guardian.wait(timeout=10)==0
        assert not active.exists() and (state/f"{ready['reservation']}-released.json").is_file()
    finally:
        if witness and witness.poll() is None:
            witness.stdin.close()
            witness.wait(timeout=10)
        if guardian.poll() is None:
            guardian.stdin.close()
            guardian.wait(timeout=10)
    result=dict(nativePixInsightStarted=False,canonicalStateAccessed=False,replicaLeaseReleased=True,
        installedCoordinatorSha256=COORD_SHA,realWitnessProcess=True,negativeControls=seen,
        scope="Installed R4 code (fixture seam), same Windows processes and retained handles, replica registry")
    with (output/"riepilogo.json").open("x",encoding="utf-8") as handle:
        json.dump(result,handle,sort_keys=True,indent=2)


if __name__=="__main__":
    action,*args=sys.argv[1:]
    if action=="guardian":
        c=load(Path(args[0]),"verified_common_r4",COORD_SHA)
        sys.exit(c.serve_bound("BKL-046","BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001",
                              Path(args[1]),lambda:[],os.getppid))
    if action=="test":
        main(*(Path(a) for a in args))
