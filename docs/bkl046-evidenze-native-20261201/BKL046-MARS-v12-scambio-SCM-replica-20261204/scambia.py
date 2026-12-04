"""Exercise the MARS replacement protocol solely in a local replica."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import re
import sys
import tempfile

FILES=("service/r4_originals.py","service/workload.py","worker-config.json","service/service-config.json")
COMMAND="replica-scm.json"
RECEIPTS=("historical-dispatch.json","historical-terminal.json")
READY="reviewed-inputs.json"
JOURNAL="originals"
FROZEN_MANIFEST="85d24cdb6ae122e5dc9c040ca7a9c8c57dc59d1214eb5e3037363829c71f6b79"
FOLDER_PATTERN=re.compile(r"mars-v12-scm-swap-[a-zA-Z0-9_-]+")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def digest(raw):
    return sha256(raw).hexdigest()


def path_guard(path,directory=False):
    item=path.lstat()
    need(not getattr(item,"st_file_attributes",0)&1024
         and (path.is_dir() if directory else path.is_file() and item.st_nlink==1),
         "REPLICA_OBJECT_SCOPE")


def read(path):
    path_guard(path)
    return path.read_bytes()


def write_new(path,raw):
    descriptor,temporary=tempfile.mkstemp(prefix=".journal-",dir=path.parent)
    try:
        with os.fdopen(descriptor,"wb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.rename(temporary,path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def replace(path,raw):
    path_guard(path)
    descriptor,temporary=tempfile.mkstemp(prefix=".replacement-",dir=path.parent)
    try:
        with os.fdopen(descriptor,"wb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary,path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    need(read(path)==raw,"REPLICA_READBACK")


@contextmanager
def locked(path):
    path_guard(path)
    with path.open("r+b") as file:
        try:
            msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise ValueError("REPLICA_LOCK_BUSY") from None
        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(file.fileno(),msvcrt.LK_UNLCK,1)


def guard(root,scope):
    for name,pin in scope["preserved"].items():
        need(digest(read(root/name))==pin,"REPLICA_PRESERVED_RECORD")


def snapshot(root):
    return {name:digest(read(root/name)) for name in (*FILES,COMMAND)}


def checked_inputs(root):
    need(root.parent==Path("O:/") and FOLDER_PATTERN.fullmatch(root.name)
         and (root/"replica-only").read_text()=="MARS_REPLICA_ONLY\n","REPLICA_ONLY")
    for folder in (root,root/"service",root/"candidate",root/"candidate/service",root/JOURNAL):
        path_guard(folder,True)
    scope=json.loads(read(root/READY))
    need(scope["candidateManifestSha256"]==FROZEN_MANIFEST and
         set(scope["before"])==set(scope["candidate"])==set((*FILES,COMMAND))
         and set(scope["preserved"])==set(("active.json","acquired.json","original.json",*RECEIPTS)),
         "REPLICA_MANIFEST_SCOPE")
    return scope


def prepare(root,scope):
    need(snapshot(root)==scope["before"],"REPLICA_BASELINE")
    for name in (*FILES,COMMAND):
        journal_file=root/JOURNAL/name
        journal_file.parent.mkdir(exist_ok=True)
        if journal_file.exists():
            need(digest(read(journal_file))==scope["before"][name],"REPLICA_BACKUP_MISMATCH")
        else:
            write_new(journal_file,read(root/name))
    marker=encode({"scopeSha256":digest(read(root/READY))})
    intent=root/"intent.json"
    if intent.exists():
        need(read(intent)==marker,"REPLICA_INTENT_SCOPE")
    else:
        write_new(intent,marker)


def enact(root,action,stop_after):
    scope=checked_inputs(root)
    with ExitStack() as stack:
        stack.enter_context(locked(root/"transition.lock"))
        stack.enter_context(locked(root/"r4.lock"))
        guard(root,scope)
        before,candidate=scope["before"],scope["candidate"]
        active=snapshot(root)
        for name,value in active.items():
            need(value in (before[name],candidate[name]),"REPLICA_UNRECOGNIZED_ACTIVE")
        for name,pin in candidate.items():
            need(digest(read(root/"candidate"/name))==pin,"REPLICA_CANDIDATE_PIN")
        intent=root/"intent.json"
        terminal=root/"committed.json"
        aborted=root/"rolled-back.json"
        marker=encode({"scopeSha256":digest(read(root/READY))})
        if terminal.exists() or aborted.exists():
            completed=terminal.exists()
            need(not (terminal.exists() and aborted.exists()) and
                 read(terminal if completed else aborted)==marker
                 and active==(candidate if completed else before),"REPLICA_TERMINAL_READBACK")
            need((action=="apply" and completed) or (action=="recover" and not completed),
                 "REPLICA_OPPOSITE_TERMINAL")
            return "ALREADY_COMMITTED" if completed else "ALREADY_ROLLED_BACK"
        if action=="apply":
            need(not intent.exists(),"REPLICA_PENDING_USE_RECOVERY")
            prepare(root,scope)
            if stop_after==0:
                os._exit(91)
            for i,name in enumerate((*FILES,COMMAND),1):
                guard(root,scope)
                replace(root/name,read(root/"candidate"/name))
                if stop_after==i:
                    os._exit(91)
            need(snapshot(root)==candidate,"REPLICA_COMMIT_READBACK")
            guard(root,scope)
            write_new(terminal,marker)
            return "COMMITTED"
        need(action=="recover" and intent.is_file() and read(intent)==marker,"REPLICA_INTENT_SCOPE")
        saved={name:read(root/JOURNAL/name) for name in (*FILES,COMMAND)}
        need({name:digest(data) for name,data in saved.items()}==before,"REPLICA_BACKUP_MISMATCH")
        for i,name in enumerate(reversed((*FILES,COMMAND)),1):
            guard(root,scope)
            if active[name]!=before[name]:
                replace(root/name,saved[name])
            if stop_after==i:
                os._exit(91)
        need(snapshot(root)==before,"REPLICA_ROLLBACK_READBACK")
        guard(root,scope)
        write_new(aborted,marker)
        return "ROLLED_BACK"


if __name__=="__main__":
    print(enact(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3])))