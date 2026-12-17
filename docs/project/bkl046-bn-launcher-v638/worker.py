"""Load exact reviewed components for the BN launcher candidate."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

PARENT=("BKL046-BN-padre-nativo-v636/padre-nativo.py",
        "1b386fad1464133eb0acfe1b9be0a9bd144d605dfbdb302b2bdc9c364cfa47d2")
COLLECTOR=("BKL046-BN-custodia-nativa-v637/custodia.py",
           "78acb08eeea3f6c71cd6825f38fc5090f814ddc25086c7f743beda6ae6a317e0")
READER=("BKL046-BN-rilettura-rilascio-v603/rileggi.py",
        "508b485bc363e82aaaf8ac51fade633a35dd67297a487a8e42bf9106f2c292d7")


def pinned(root, ref, name):
    file=root/ref[0]
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=ref[1]:
        raise ValueError(f"{name.upper()}_PIN_MISMATCH")
    mod=ModuleType(name)
    mod.__file__=str(file)
    exec(compile(raw,name,"exec"),mod.__dict__)
    return mod


def audit(root):
    parent=pinned(root,PARENT,"parent")
    _,_,facts=parent.audit(root)
    reader=pinned(root,READER,"reader")
    state=parent.COORDINATOR/"state"
    held=False
    active=None
    try:
        with reader.locked_state(state):
            raw=reader.read(state/"active.json",optional=True)
            if raw:
                row=reader.strict_object(raw)
                reader.acquired_shape(row)
                active={key:row[key] for key in ("milestone","operation","reservation")}
    except OSError as error:
        if error.winerror!=32:
            raise
        held=True
    pinned(root,COLLECTOR,"collector")
    return {**facts,"hostLockBusy":held,"activeReservation":active}


def main(mode,root,*args):
    root=Path(root)
    if mode=="audit" and not args:
        result=audit(root)
    elif mode=="parent" and len(args)==2:
        result=pinned(root,PARENT,"parent").run_admitted_parent(root,*args)
    elif mode=="custody" and not args:
        raw=sys.stdin.buffer.read(8193)
        if not 0<len(raw)<=8192:
            raise ValueError("BN_PARENT_MESSAGE_SIZE")
        message=pinned(root,READER,"reader").strict_object(raw)
        result=pinned(root,COLLECTOR,"collector").collect(root,message)
    else:
        raise ValueError("BN_WORKER_MODE_INVALID")
    print(json.dumps(result,separators=(",",":")),flush=True)


if __name__=="__main__":
    main(*sys.argv[1:])
