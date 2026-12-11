"""Run the R4 binder and release protocol using actual child handles and isolated files."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from applicazione import observe_spawn
from conferma import wire
from fonte_r4 import ReadAuthority, identity
from rilascio import R4Release, read_reply


def h(raw):
    return sha256(raw).hexdigest()


def scenario(root,mode):
    root.mkdir()
    state=root/"state"
    evidence=root/"exit-evidence.json"
    with ExitStack() as stack:
        def spawn(name,*args):
            process=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/name),*map(str,args)],
                                     stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            def stop():
                if process.stdin and not process.stdin.closed:
                    process.stdin.close()
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=5)
            stack.callback(stop)
            handle=observe_spawn(process)
            stack.callback(handle.close)
            return process,handle

        guardian,g=spawn("guardiano_testimone.py",state,mode)
        ready=read_reply(guardian.stdout,8)
        assert ready["status"]=="LEASE_READY"
        reservation=ready["reservation"]
        parent,p=spawn("padre_testimone.py")
        guardian.stdin.write(wire(dict(command="BIND_ORIGINAL",pid=p.pid,creationFiletime=str(p.creation)))+b"\n")
        guardian.stdin.flush()
        assert read_reply(guardian.stdout,12)==dict(status="ORIGINAL_BOUND",pid=p.pid,
                                                   creationFiletime=str(p.creation),callerPid=os.getpid())
        pins={name:h((state/name).read_bytes()) for name in
            ("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")}
        authority=ReadAuthority(state,directory_id=identity(state,directory=True),reservation=reservation,
            original=p,guardian=g,caller_pid=os.getpid(),record_pins=pins)
        admitted=authority.read()
        release=R4Release(state=state,authority=authority,guardian=guardian,parent=parent,witness=p)
        parent.stdin.write(wire(dict(admitted=admitted,evidence=evidence.as_posix(),mode=mode))+b"\n")
        parent.stdin.flush()
        evidence_hash=read_reply(parent.stdout,8)["evidenceSha256"]
        if mode=="evidenceAltered":
            evidence.write_bytes(evidence.read_bytes()+b" ")
        if mode=="identicalOriginalReplacement":
            original=state/f"{reservation}-original.json"
            original.rename(state/"original-preserved.json")
            original.write_bytes((state/"original-preserved.json").read_bytes())
        proof=reason=None
        try:
            proof=release.commit(evidence,evidence_hash)
        except ValueError as exc:
            reason=str(exc)
        receipt=state/f"{reservation}-released.json"
        if mode=="ordinary":
            assert reason is None and proof and proof["releaseSha256"]==h(receipt.read_bytes())
            assert not (state/"active.json").exists()
        else:
            assert reason=={"parentFailed":"ZTF_RELEASE_PARENT_FAILED","evidenceAltered":"ZTF_RELEASE_EVIDENCE_PIN",
                "identicalOriginalReplacement":"ZTF_RELEASE_ORIGINAL_IDENTITIES",
                "processStillPresent":"ZTF_RELEASE_GUARDIAN_REPLY"}[mode],(mode,reason)
            assert not receipt.exists() and h((state/"active.json").read_bytes())==pins["active.json"]
        assert all(h((state/name).read_bytes())==pin for name,pin in pins.items() if name!="active.json")
        return dict(case=mode,reason=reason,releaseReceiptVerified=proof is not None,retained=receipt.exists() is False)


with tempfile.TemporaryDirectory(prefix="lab-rilascio-",dir=HERE) as name:
    cases=[scenario(Path(name)/mode,mode) for mode in
        ("ordinary","parentFailed","evidenceAltered","identicalOriginalReplacement","processStillPresent")]
print(json.dumps(dict(cases=cases,installedR4ProtocolExact=True,isolatedRegistry=True,
    scanFixture=True,nativeWindowFixture=False,canonicalRegistryWritten=False,pixInsightStarted=False)))
