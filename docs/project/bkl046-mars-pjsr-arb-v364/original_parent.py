"""Observe the original R4 parent before the PixInsight child is created."""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
from os import getpid,getppid
from pathlib import Path
import re

source=Path(__file__).with_name("r4_snapshot.py")
raw=source.read_bytes()
if sha256(raw).hexdigest()!="4143fcfe2956326125299639da7961da1e2fc753f7aa8256adb7b2c5ea848011":
    raise ValueError("PJSR_R4_LOADER_PIN")
trusted={"__file__":str(source)}
exec(compile(raw,str(source),"exec"),trusted)
ProcessObservers,read_records,r4=trusted["load_verified"](trusted["read_sources"]())
coordinator=trusted["R4"]


OPERATION='BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001'


def require(value,message):
    if not value:
        raise ValueError(message)


@contextmanager
def _original_parent(state, scope, ack, grant, guardian_pid):
    operator, parent = getppid(), getpid()
    require(scope['operation']==OPERATION and scope['originalParentPid']==parent and
            len({operator,parent,guardian_pid})==3 and
            ack==dict(status='ORIGINAL_BOUND',pid=parent,creationFiletime=scope['originalParentFiletime'],callerPid=operator),
            'DECAM_ORIGINAL_PARENT_SCOPE')
    require(grant['reservation']==scope['reservation'] and grant['operation']==OPERATION and
            grant['milestone']=='BKL-046' and grant['guardianPid']==guardian_pid and
            all(re.fullmatch('[a-f0-9]{64}',grant[k]) for k in ('activeSha256','originalSha256')),
            'DECAM_ORIGINAL_GRANT_SCOPE')
    frozen=dict(scope)
    observers=ProcessObservers(r4.toolhelp)
    with ExitStack() as stack:
        handles={pid:stack.enter_context(observers.open(pid)) for pid in (operator,parent,guardian_pid)}
        baseline=observers.sample(handles)
        require(str(baseline[parent]['creationFiletime'])==scope['originalParentFiletime'] and
                baseline[parent]['parentPid']==baseline[guardian_pid]['parentPid']==operator and
                baseline[operator]['creationFiletime']<=baseline[guardian_pid]['creationFiletime']<=baseline[parent]['creationFiletime'],
                'DECAM_ORIGINAL_PROCESS_RELATION')

        def records():
            active,acquired,original=read_records(state,guardian_pid)
            lease=json.loads(active[0]); owned=json.loads(original[0])
            require(active[0]==acquired[0] and lease['protocol']=='DSG_PI_SERIAL_V1' and
                    (lease['operation'],lease['milestone'],lease['reservation'])==(OPERATION,'BKL-046',frozen['reservation']) and
                    owned==dict(pid=parent,creationFiletime=int(frozen['originalParentFiletime']),callerPid=operator),
                    'DECAM_ORIGINAL_RECORD_SCOPE')
            require(sha256(active[0]).hexdigest()==grant['activeSha256'] and
                    sha256(original[0]).hexdigest()==grant['originalSha256'],'DECAM_ORIGINAL_GRANT_CHANGED')
            return active,acquired,original

        expected=records()
        require(expected==records(),'DECAM_ORIGINAL_RECORD_DRIFT')

        def observe(proposed):
            require(dict(proposed)==frozen,'DECAM_ORIGINAL_PROPOSED_SCOPE')
            require(records()==expected and observers.sample(handles)==baseline and records()==expected,
                    'DECAM_ORIGINAL_LEASE_DRIFT')
            return True

        yield observe


def canonical_original_parent(*,scope,ack,grant,guardian_pid):
    """Use an existing grant against installed R4 only. This never acquires it."""
    return _original_parent(coordinator/'state',scope,ack,grant,guardian_pid)