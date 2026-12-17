import ctypes as ct
from ctypes import wintypes as w
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


RES="fe07f35f-ab77-430a-87b7-a529f2187768"
ACQUIRED=RES+"-acquired.json"
ORIGINAL=RES+"-original.json"
HISTORY=RES+"-interrupted-active.json"
DECISION=RES+"-administrative-disposition-LAB.json"
PENDING=DECISION+".pending"
PINS={
    "active.json":"dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9",
    ACQUIRED:"dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9",
    ORIGINAL:"628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4",
}
SUPPORT="dabe935db6537b9d4859f00d2336e0bdf594729d0554851b55077975e879db75"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok,label):
    if not ok:
        raise ValueError(label)


def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2)+"\n").encode()


def support(path):
    raw=path.read_bytes()
    require(sha(raw)==SUPPORT,"WRONG_HELPER_DIGEST")
    ns={"__name__":"pinned_rehearsal_helpers","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),ns)
    return ns


def kernel():
    k=ct.WinDLL("kernel32",use_last_error=True)
    k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
    k.CreateFileW.restype=w.HANDLE
    k.CloseHandle.argtypes=[w.HANDLE]
    return k


def hold(k,stack,path,access,share,flags):
    handle=k.CreateFileW(str(path),access,share,None,3,flags,None)
    if handle==ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    stack.callback(k.CloseHandle,handle)
    return handle


def transition(folder,proof,pin,api,crash):
    required_root=Path(tempfile.gettempdir()).resolve(strict=True)
    require(folder.resolve(strict=True)==folder and folder.parent==required_root
            and folder.name.startswith("dsg-mars-v12-recovery-lab-"),"NOT_LAB")
    raw=proof.read_bytes()
    require(proof.parent==folder and proof.name=="LAB-ONLY.json" and sha(raw)==pin,"LAB_SCOPE_CHANGED")
    bound=json.loads(raw)
    require(bound["scope"]=="LAB_ONLY" and bound["reservation"]==RES and bound["root"]==str(folder)
            and bound["expectedExit"]==0 and set(bound["identities"])=={"state","lock",*PINS},"LAB_PROOF_INVALID")
    k=kernel()
    active,history=folder/"active.json",folder/HISTORY
    decision,pending=folder/DECISION,folder/PENDING
    with ExitStack() as stack:
        directory=hold(k,stack,folder,0x80,3,0x02200000)
        lock=hold(k,stack,folder/"host.lock",0xC0000000,0,0x00200080)
        identities={name:api["identity_from_handle"](k,handle) for name,handle in (("state",directory),("lock",lock))}
        require(not (folder/(RES+"-released.json")).exists(),"UNEXPECTED_ORDINARY_RELEASE")
        require(active.exists()!=history.exists(),"AMBIGUOUS_STATE")
        archived=history.exists()
        recipient=history if archived else active
        held={}
        for name,path in ((ACQUIRED,folder/ACQUIRED),(ORIGINAL,folder/ORIGINAL),("active.json",recipient)):
            access=0x80010000 if name=="active.json" and not archived else 0x80000000
            handle,stream=api["hold_record"](k,stack,path,access)
            identities[name]=api["identity_from_handle"](k,handle)
            require(sha(stream.read(4097))==PINS[name],"ORIGINAL_BYTES_CHANGED")
            held[name]=(handle,stream)
        require(identities==bound["identities"],"ORIGINAL_IDENTITY_CHANGED")
        expected=encode(dict(scope="LAB_ONLY",reservation=RES,proofSha256=pin,ordinaryRelease=False,
                             originalRecords=PINS,history=HISTORY,identities=identities))
        if not decision.exists():
            require(not archived,"HISTORY_WITHOUT_DECISION")
            if not pending.exists():
                api["save_new"](pending,expected)
            api["stop_at"](crash,"pending")
            with ExitStack() as publication:
                handle,stream=api["hold_record"](k,publication,pending,0x80010000)
                require(stream.read(len(expected)+1)==expected,"PENDING_MISMATCH")
                api["rename_held"](k,handle,decision)
        require(not pending.exists(),"PENDING_WITH_DECISION")
        decision_handle,decision_stream=api["hold_record"](k,stack,decision,0x80000000)
        require(decision_stream.read(len(expected)+1)==expected,"DECISION_MISMATCH")
        api["stop_at"](crash,"published")
        if not archived:
            api["rename_held"](k,held["active.json"][0],history)
        api["stop_at"](crash,"moved")
        require(not active.exists() and api["file_id"](history)==identities["active.json"]
                and api["file_id"](decision)==api["identity_from_handle"](k,decision_handle),
                "READBACK_IDENTITY_CHANGED")
        for name,(_,stream) in held.items():
            stream.seek(0)
            require(sha(stream.read(4097))==PINS[name],"ORIGINAL_READBACK_CHANGED")
        require(not (folder/(RES+"-released.json")).exists(),"ORDINARY_RELEASE_UNEXPECTED")
        return sha(expected)


def test(archive,helper,result):
    api=support(helper)
    rows=[]
    for phase in ("none","pending","published","moved","altered","wrong-object"):
        with tempfile.TemporaryDirectory(prefix="dsg-mars-v12-recovery-lab-") as work:
            folder=Path(work).resolve()
            for name,pin in PINS.items():
                data=(archive/name).read_bytes()
                require(sha(data)==pin,"DIFFERENT_ARCHIVED_ORIGINAL")
                api["save_new"](folder/name,data)
            api["save_new"](folder/"host.lock",b"")
            objects={name:api["file_id"](folder/name) for name in PINS}
            objects.update(state=api["file_id"](folder),lock=api["file_id"](folder/"host.lock"))
            proof=folder/"LAB-ONLY.json"
            raw=encode(dict(scope="LAB_ONLY",reservation=RES,root=str(folder),expectedExit=0,identities=objects))
            api["save_new"](proof,raw)
            command=[sys.executable,"-I","-S","-B",__file__,"--child",str(folder),str(proof),sha(raw),str(helper)]
            if phase in ("altered","wrong-object"):
                target=folder/ORIGINAL
                target.rename(folder/"original-preserved.json")
                api["save_new"](target,(archive/ORIGINAL).read_bytes()+(b"extra" if phase=="altered" else b""))
                wrong=subprocess.run(command+["none"],capture_output=True,timeout=12)
                reason=b"ORIGINAL_BYTES_CHANGED" if phase=="altered" else b"ORIGINAL_IDENTITY_CHANGED"
                require(wrong.returncode==1 and reason in wrong.stderr and (folder/"active.json").exists(),
                        "CORRUPTION_NOT_REFUSED")
                rows.append(dict(case=phase,rejected=True,reservationRetained=True))
                continue
            if phase!="none":
                stopped=subprocess.run(command+[phase],capture_output=True,timeout=12)
                require(stopped.returncode==73,"CRASH_INJECTION_NOT_REACHED")
            finish=subprocess.run(command+["none"],capture_output=True,timeout=12)
            require(finish.returncode==0,finish.stderr.decode(errors="replace"))
            repeat=subprocess.run(command+["none"],capture_output=True,timeout=12)
            require(repeat.returncode==0 and repeat.stdout==finish.stdout,"RETRY_CHANGED_RECEIPT")
            rows.append(dict(case=phase,rejected=False,idempotent=True,activeArchived=True,
                             ordinaryRelease=False,decisionSha256=finish.stdout.decode().strip()))
    with result.open("xb") as file:
        file.write(encode(dict(schema="BKL046_MARS_V12_REPLICA_RECOVERY_V1",reservation=RES,cases=rows,
                              canonicalRegistryWritten=False,pixInsightInputSent=False)))


if __name__=="__main__":
    if sys.argv[1]=="--child":
        directory,proof,pin,helper,crash=sys.argv[2:]
        print(transition(Path(directory),Path(proof),pin,support(Path(helper)),crash))
    else:
        test(*(Path(arg).resolve() for arg in sys.argv[1:]))
