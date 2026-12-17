"""Run the identity verifier only on a fresh isolated NTFS fixture."""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


source,out=map(Path,sys.argv[1:])
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="8357719715ee86345da84a0ea5a18d44c2dabf4c5242d0c6738823b8ed068294"
windows=runpy.run_path(str(source))
guard=runpy.run_path(str(Path(__file__).with_name("identita.py")))["bound_state"]
api=windows["WindowsFiles"]()


def ids(state,lock):
    with ExitStack() as stack:
        path_ids=tuple(api.identity(stack.enter_context(api.directory(p)))
                       for p in (*reversed(state.parents),state))
        handle=api.open(lock,0x80,7,0)
        try:
            return path_ids,api.identity(handle)
        finally:
            assert api.close_handle(handle)


def read_lock(lock):
    # Read attributes and acquire an exclusive NTFS handle without creating any files.
    return api.open(lock,0x80,0,0)


def refused(state,expected,lock_id,path,error):
    try:
        with guard(state,expected,lock_id,api,windows) as check:
            handle=read_lock(path)
            try:
                check(handle)
            finally:
                assert api.close_handle(handle)
    except ValueError as ex:
        assert str(ex)==error,(str(ex),error)
        return str(ex)
    raise AssertionError("Mismatched binding was accepted")


with tempfile.TemporaryDirectory(prefix="dsg-r4-identity-fixture-") as raw_dir:
    root=Path(raw_dir).resolve()
    state=root/"state"
    state.mkdir()
    lock=state/"host.lock"
    lock.touch()
    chain,identity=ids(state,lock)
    with guard(state,chain,identity,api,windows) as verify:
        acquired=read_lock(lock)
        try:
            verify(acquired)
        finally:
            assert api.close_handle(acquired)
    outcome=dict(exact="VERIFIED_WHILE_HELD")
    alternate=state/"other.lock"
    alternate.touch()
    outcome["file-replaced"]=refused(state,chain,identity,alternate,"R4_BIND_LOCK_IDENTITY")
    alternate_state=root/"other-state"
    alternate_state.mkdir()
    alternate_lock=alternate_state/"host.lock"
    alternate_lock.touch()
    outcome["directory-replaced"]=refused(alternate_state,chain,identity,alternate_lock,"R4_BIND_STATE_IDENTITY")
    existing_alias=state/"lock-hardlink"
    existing_alias.hardlink_to(lock)
    outcome["hard-link"]=refused(state,chain,identity,lock,"R4_BIND_LOCK_KIND")
    assert not (state/"active.json").exists() and not (alternate_state/"active.json").exists()

with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(dict(results=outcome,realFileHandles=True,canonicalStateAccessed=False,productionBindingInstalled=False,
                   admissionRequested=False,pixInsightStarted=False),f,sort_keys=True,indent=2)
    f.write("\n")

