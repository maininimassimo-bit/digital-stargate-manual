"""Exercise the normal R4 host.lock in a disposable local NTFS replica."""

import ctypes
from hashlib import sha256
import json
from pathlib import Path
import queue
import runpy
import subprocess
import sys
import tempfile
import threading


OLD='d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335'
NEW='8236e2989a94d2b3ac20c02cbcb4e3e2c8b524e3db0f5d6dd9fb7dacb3c86f0b'
OP='f11e0000000000000000000000000001'


def sha(raw):
    return sha256(raw).hexdigest()


def pinned(file,digest):
    raw=file.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f'Unexpected trial input: {file.name}')
    return raw


def readonly(adapter, handle, types, enabled):
    basic=adapter.info(handle,0,types['BasicInfo'])
    value=types['BasicInfo']()
    attributes=basic.attributes & ~0x80
    value.attributes=(attributes|1) if enabled else (attributes&~1 or 0x80)
    if not adapter.set_info(handle,0,ctypes.byref(value),ctypes.sizeof(value)):
        raise ctypes.WinError(ctypes.get_last_error())
    if bool(adapter.info(handle,0,types['BasicInfo']).attributes&1)!=enabled:
        raise ValueError('Replica read-only attribute did not match')


def lock_holder(path, source, mode):
    path=path.resolve(strict=True)
    fixture=path.parent.parent
    if (path.name!='host.lock' or path.parent.name!='state' or not fixture.name.startswith('replica-r4-') or
            fixture.parent!=Path(__file__).resolve().parent or mode not in {'exclusive-only','durable'}):
        raise ValueError('Witness lock must belong to this isolated dossier')
    pinned(source,NEW)
    types=runpy.run_path(str(source))
    adapter=types['WindowsFiles']()
    handle=adapter.open(path,0xC0000000,0,0)
    try:
        if mode=='durable':
            readonly(adapter,handle,types,True)
        print('EXCLUSIVE_HANDLE_HELD',flush=True)
        sys.stdin.read()
    finally:
        adapter.close_handle(handle)


def prove_protected(root, state, old_code, new_source, mode):
    durable=mode=='durable'
    installed=root/'coordinator.py'
    installed.write_bytes(old_code)
    old_module=runpy.run_path(str(installed))
    scanner_calls=[]

    def scanner():
        scanner_calls.append(True)
        return []

    before_lock=(state/'host.lock').stat()
    holder=subprocess.Popen([sys.executable,'-I','-S','-B',__file__,'--holder',str(state/'host.lock'),str(new_source),mode],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    ready=queue.Queue()
    assert holder.stdout is not None
    threading.Thread(target=lambda:ready.put(holder.stdout.readline().strip()),daemon=True).start()
    try:
        if ready.get(timeout=10)!='EXCLUSIVE_HANDLE_HELD':
            raise ValueError('Install witness never held the exclusive lock')
        excluded=old_module['Lease']('BKL-051',OP,state,scanner)
        try:
            excluded.acquire()
        except OSError as error:
            if error.errno not in ({5,32} if durable else {32}):
                raise
        else:
            excluded.close_handle()
            raise ValueError('Legacy contender acquired the held lock')
        if (state/'active.json').exists() or scanner_calls:
            raise ValueError('Legacy contender ran while installer held the lock')

        # Publish only the new entry in this replica. A preloaded original
        # process keeps its old module and is unaffected by file replacement.
        staged=root/'coordinator.next'
        staged.write_bytes(pinned(new_source,NEW))
        staged.replace(installed)
        newer=runpy.run_path(str(installed))
        new_lease=newer['Lease']('BKL-051',OP,state,scanner)
        try:
            new_lease.acquire()
        except RuntimeError as error:
            if str(error)!='R4_REGISTRY_BINDING_REQUIRED':
                raise
        else:
            raise ValueError('New coordinator accepted missing registry binding')
        if scanner_calls:
            raise ValueError('New coordinator ran the scanner before binding')
        holder.kill()
        if holder.wait(timeout=10)==0:
            raise ValueError('Publisher witness did not terminate unexpectedly')
        if durable:
            candidate=old_module['Lease']('BKL-051',OP,state,scanner)
            try:
                candidate.acquire()
            except OSError as error:
                if error.errno!=5:
                    raise
            else:
                candidate.close_handle()
                raise ValueError('Legacy contender acquired read-only lock after the crash')
            if (state/'active.json').exists() or scanner_calls:
                raise ValueError('Legacy contender progressed during durable restriction')
            adapter=newer['WindowsFiles']()
            # FILE_READ_ATTRIBUTES alone is excluded from Windows share checks.
            # Read access keeps contenders excluded while the attribute is reset.
            handle=adapter.open(state/'host.lock',0x80000180,0,0)
            try:
                readonly(adapter,handle,newer,False)
                try:
                    unexpected=adapter.open(state/'host.lock',0xC0000000,0,0)
                except OSError as error:
                    if error.winerror!=32:
                        raise
                else:
                    adapter.close_handle(unexpected)
                    raise ValueError('Recovery exclusivity did not hold after clearing the attribute')
            finally:
                adapter.close_handle(handle)
        legacy=old_module['Lease']('BKL-051',OP,state,scanner)
        try:
            legacy.acquire()
            record=json.loads((state/'active.json').read_bytes())
            if record['operation']!=OP or not scanner_calls:
                raise ValueError('Legacy witness claim not observed')
            legacy.release_after_exit(0)
        finally:
            legacy.close_handle()
        after_lock=(state/'host.lock').stat()
        if (before_lock.st_dev,before_lock.st_ino)!=(after_lock.st_dev,after_lock.st_ino) or (state/'active.json').exists():
            raise ValueError('Replica lock identity or final state differs')
        return {'oldEntryRejectedWhileExclusiveLockHeld':True,'newEntryRejectedWithoutRegistryBinding':True,
                'oldEntryPreloadedBeforeReplacement':True,'oldEntryClaimedAfterPublisherTermination':not durable,
                'readOnlyBlockedAfterTermination':durable,'exclusiveRecoveryReopened':durable,
                'replicaLockIdentityPreserved':True,'replicaWitnessReleasedNormally':True}
    finally:
        if holder.poll() is None:
            holder.kill()
            holder.wait(timeout=10)
        if holder.stdin is not None:
            holder.stdin.close()
        if holder.stdout is not None:
            holder.stdout.close()
        if holder.stderr is not None:
            holder.stderr.close()


def main(old_source,new_source):
    old_code=pinned(old_source,OLD)
    pinned(new_source,NEW)
    local=Path(__file__).resolve().parent
    if local.drive!='C:':
        raise ValueError('Run the trial only in a local C: dossier')
    results={}
    for mode in ('exclusive-only','durable'):
        root=Path(tempfile.mkdtemp(prefix=f'replica-r4-{mode}-',dir=local))
        state=root/'state'
        state.mkdir()
        (state/'host.lock').write_bytes(b'')
        results[mode]=prove_protected(root,state,old_code,new_source.resolve(strict=True),mode)
    return {'scenarios':results,'legacyQuiescenceRequired':True,'canonicalRegistryAccessed':False,
            'canonicalInstallationChanged':False,'machinePolicyWritten':False,'pixInsightStarted':False}


if __name__=='__main__':
    if sys.argv[1]=='--holder':
        lock_holder(*map(Path,sys.argv[2:4]),sys.argv[4])
    else:
        print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True))
