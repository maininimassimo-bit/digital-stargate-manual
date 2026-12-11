"""Exercise the two-resource commit with an abandoned staging file."""

from hashlib import sha256
import json
import os
from pathlib import Path
import queue
import re
import runpy
import subprocess
import sys
import tempfile
import threading
import uuid
import winreg


ROOT=Path(__file__).resolve().parent
WORKSPACE=ROOT.parent
COMMON=WORKSPACE/'BKL046-051-Common-F06-Custody-Rebind-20261209/pacchetto'
BASE=WORKSPACE/'BKL046-051-R4-Baseline-Installazione-20261209/originali'
FIXTURE=WORKSPACE/'BKL046-051-R4-Pubblicazione-Ripresa-20261209/replica-pubblicazione-8BGZR9'
VIEWS=winreg.KEY_WOW64_64KEY
REGISTRY_VALUE='RegistryIdentity'


def sha(raw):
    return sha256(raw).hexdigest()


def checked(file,digest):
    raw=file.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f'Pinned fixture differs: {file.name}')
    return raw


def modules():
    coordinator=COMMON/'coordinator.py'
    binding=COMMON/'registry_binding.py'
    cutover=WORKSPACE/'BKL046-051-R4-Collaudo-Cutover-20261209/collaudo.py'
    for file,pin in ((coordinator,'8236e2989a94d2b3ac20c02cbcb4e3e2c8b524e3db0f5d6dd9fb7dacb3c86f0b'),
                     (binding,'3757423be93400d97312bed422e2cac2bbf314b48f8a357cf2823dcc03bca0a3'),
                     (cutover,'08c2b9d9a6787c50ee2f10dbb0b2d53fc890cb5b5d9e059b468d348d60713fc9')):
        checked(file,pin)
    return runpy.run_path(str(coordinator)),runpy.run_path(str(binding)),runpy.run_path(str(cutover))['readonly']


def key_name(token):
    if not re.fullmatch(r'[0-9a-f]{32}',token):
        raise ValueError('Invalid registry fixture token')
    return fr'Software\DSG-R4-Commit-Fixture-{token}'


def set_policy(token,raw,kind=winreg.REG_SZ):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key_name(token),0,winreg.KEY_SET_VALUE|VIEWS) as key:
        winreg.SetValueEx(key,REGISTRY_VALUE,0,kind,raw)
        winreg.FlushKey(key)


def get_policy(token):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key_name(token),0,winreg.KEY_QUERY_VALUE|VIEWS) as key:
        value,kind=winreg.QueryValueEx(key,REGISTRY_VALUE)
    if kind!=winreg.REG_SZ or not isinstance(value,str):
        raise ValueError('Fixture machine policy must be REG_SZ')
    return value


def publisher(root,token):
    root=root.resolve(strict=True)
    if root.parent!=ROOT or not root.name.startswith('replica-current-'):
        raise ValueError('Publisher accepts only an isolated C: fixture')
    coordinator,_,readonly=modules()
    files=coordinator['WindowsFiles']()
    lock=files.open(root/'state/host.lock',0xc0000000,0,0)
    try:
        readonly(files,lock,coordinator,True)
        set_policy(token,(root/'candidate-policy.json').read_text(encoding='ascii'))
        candidate=(root/'candidate-current.json').read_bytes()
        with (root/'CURRENT.pending').open('xb') as stream:
            stream.write(candidate[:len(candidate)//2])
            stream.flush()
            os.fsync(stream.fileno())
        print('PARTIAL_STAGE_FLUSHED_BEFORE_CURRENT',flush=True)
        sys.stdin.read()
    finally:
        files.close_handle(lock)


def assert_refused(function,expected):
    try:
        function()
    except ValueError as error:
        if str(error)!=expected:
            raise
    else:
        raise ValueError('Expected fixture refusal did not occur')


def main():
    if ROOT.drive!='C:':
        raise ValueError('The fixture must use local NTFS storage')
    coordinator,binding,readonly=modules()
    old=checked(BASE/'CURRENT.json','da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd')
    new=checked(FIXTURE/'radice/CURRENT.json','2a8dc98232dfddb4754cf51c516e019265b57bf68d7acd6c5f3b6a415e785f7b')
    virtual=json.loads(checked(FIXTURE/'valore-virtuale-registry.json','9cb666b48a60478402c4725ced69a0b101fc83adca3e99c1bee1135733f5881f'))
    if virtual['currentSha256']!=sha(new):
        raise ValueError('Fixture policy points to a different CURRENT')
    root=Path(tempfile.mkdtemp(prefix='replica-current-',dir=ROOT))
    state=root/'state'
    state.mkdir()
    host_lock=state/'host.lock'
    host_lock.write_bytes(b'')
    current=root/'CURRENT.json'
    current.write_bytes(old)
    files=coordinator['WindowsFiles']()
    chain,identity=binding['identity_fields'](files,state,coordinator)
    record=coordinator['identity_record']
    policy=dict(virtual,statePath=str(state),stateChain=list(map(record,chain)),lock=record(identity))
    policy_raw=json.dumps(policy,sort_keys=True,separators=(',',':'))
    (root/'candidate-policy.json').write_text(policy_raw,encoding='ascii')
    (root/'candidate-current.json').write_bytes(new)
    token=uuid.uuid4().hex
    child=None
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key_name(token),0,winreg.KEY_SET_VALUE|VIEWS):
        pass
    try:
        child=subprocess.Popen([sys.executable,'-I','-S','-B',__file__,'--publisher',str(root),token],
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        queue_ready=queue.Queue()
        threading.Thread(target=lambda:queue_ready.put(child.stdout.readline().strip()),daemon=True).start()
        if queue_ready.get(timeout=10)!='PARTIAL_STAGE_FLUSHED_BEFORE_CURRENT':
            raise ValueError('Fixture publication checkpoint did not occur')
        child.kill()
        if child.wait(timeout=10)==0:
            raise ValueError('Fixture publisher unexpectedly exited successfully')
        if get_policy(token)!=policy_raw or current.read_bytes()!=old:
            raise ValueError('Interrupted state differs')
        assert_refused(lambda:binding['decode'](get_policy(token),state,sha(current.read_bytes())),
                       'R4_REGISTRY_BINDING_CURRENT')
        try:
            unexpected=files.open(host_lock,0xc0000000,0,0)
        except OSError as error:
            if error.winerror!=5:
                raise
        else:
            files.close_handle(unexpected)
            raise ValueError('Read-only fixture lock did not survive publisher termination')

        recovery=files.open(host_lock,0x80000180,0,0)
        try:
            if files.identity(recovery)!=identity:
                raise ValueError('Recovery lock identity differs')
            set_policy(token,policy_raw.encode('ascii'),winreg.REG_BINARY)
            assert_refused(lambda:get_policy(token),'Fixture machine policy must be REG_SZ')
            set_policy(token,policy_raw)
            abandoned=root/'CURRENT.pending'
            partial=abandoned.read_bytes()
            if partial!=new[:len(new)//2] or sha(partial)==sha(new):
                raise ValueError('Abandoned stage does not contain the expected partial bytes')
            replacement=root/f'CURRENT.pending-{uuid.uuid4().hex}'
            with replacement.open('xb') as stream:
                stream.write(new)
                stream.flush()
                os.fsync(stream.fileno())
            if sha(replacement.read_bytes())!=sha(new):
                raise ValueError('Fresh stage differs from the verified candidate')
            replacement.replace(current)
            if abandoned.read_bytes()!=partial:
                raise ValueError('Abandoned stage was changed during recovery')
            matched=binding['decode'](get_policy(token),state,sha(current.read_bytes()))
            if matched!=(chain,identity):
                raise ValueError('Recovered policy does not pin the observed namespace')
            readonly(files,recovery,coordinator,False)
            try:
                unexpected=files.open(host_lock,0xc0000000,0,0)
            except OSError as error:
                if error.winerror!=32:
                    raise
            else:
                files.close_handle(unexpected)
                raise ValueError('Recovery lost exclusive access before release')
        finally:
            files.close_handle(recovery)
        if binding['identity_fields'](files,state,coordinator)!=(chain,identity):
            raise ValueError('Completed registry identity differs')
        report={'hkcuRegistryWriteAndFlush':True,'interruptedBetweenPolicyAndCurrent':True,
                'partialStagePreserved':True,'freshStageVerifiedBeforeReplacement':True,
                'staleCurrentRejected':True,'wrongRegistryTypeRejected':True,'readonlySurvivedPublisherExit':True,
                'newPolicyAndCurrentMatchedUnderLock':True,'lockIdentityPreserved':True,
                'canonicalFilesWritten':False,'hklmWritten':False,'admissionRequested':False,'pixInsightStarted':False}
    finally:
        if child is not None:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=10)
            child.stdin.close()
            child.stdout.close()
            child.stderr.close()
        winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER,key_name(token),VIEWS,0)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key_name(token),0,winreg.KEY_QUERY_VALUE|VIEWS):
            raise ValueError('Fixture registry key remained present')
    except FileNotFoundError:
        report['fixtureRegistryKeyRemoved']=True
    return report


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--publisher':
        publisher(Path(sys.argv[2]),sys.argv[3])
    else:
        print(json.dumps(main(),sort_keys=True))
