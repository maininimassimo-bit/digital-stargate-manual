"""Read the controller frame and open the exact R4 authority from the original parent."""
from contextlib import ExitStack,contextmanager
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import re

from conferma import require,wire
from verifica import OPERATION
from fonte_r4 import ProcessWitness,ReadAuthority,from_pairs,identity,kernel

KEYS={"schema","admission","guardianPid","guardianCreationFiletime","guardianSession",
      "callerPid","recordPins","registryDirectoryIdentity","workRoot","sessionNonce","claimSha256"}


def local_facts():
    current=kernel.GetCurrentProcess
    current.restype=w.HANDLE
    clocks=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    require(kernel.GetProcessTimes(current(),*(ct.byref(it) for it in clocks)) and
        kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session)),"ZTF_PARENT_HANDLE")
    return dict(pid=os.getpid(),creation=clocks[0].dwHighDateTime<<32|clocks[0].dwLowDateTime,
                session=session.value)


@contextmanager
def bind_parent_handoff(stream,*,state,work_base):
    raw=stream.readline(2049)
    require(0<len(raw)<=2048 and raw.endswith(b"\n"),"ZTF_PARENT_HANDOFF_FRAME")
    row=json.loads(raw,object_pairs_hook=from_pairs)
    require(type(row) is dict and wire(row)+b"\n"==raw and set(row)==KEYS and row["schema"]=="ZTF_R4_PARENT_HANDOFF_V1" and
        row["callerPid"]==os.getppid() and re.fullmatch(r"[a-f0-9]{32}",row["sessionNonce"]) and
        re.fullmatch(r"[a-f0-9]{64}",row["claimSha256"]),"ZTF_PARENT_HANDOFF_SCOPE")
    admitted=row["admission"]
    self_facts=local_facts()
    require(admitted["originalParentPid"]==self_facts["pid"] and admitted["session"]==self_facts["session"],
            "ZTF_PARENT_HANDOFF_IDENTITY")
    state,work_base=Path(state),Path(work_base)
    work=Path(row["workRoot"])
    require(work==work_base/admitted["reservation"] and work.as_posix()==row["workRoot"],
            "ZTF_PARENT_HANDOFF_ROOT")
    identity(work,directory=True)
    require(re.fullmatch(r"[1-9][0-9]{0,19}",row["guardianCreationFiletime"]),"ZTF_PARENT_HANDOFF_GUARDIAN")
    with ExitStack() as stack:
        original=ProcessWitness(**self_facts)
        stack.callback(original.close)
        guard=ProcessWitness(row["guardianPid"],int(row["guardianCreationFiletime"]),row["guardianSession"])
        stack.callback(guard.close)
        authority=ReadAuthority(state,directory_id=tuple(row["registryDirectoryIdentity"]),
            reservation=admitted["reservation"],original=original,guardian=guard,
            caller_pid=row["callerPid"],record_pins=row["recordPins"],operation=OPERATION)
        require(authority.read()==admitted,"ZTF_PARENT_HANDOFF_RECORDS")
        yield authority,dict(admitted),work,dict(action="ACQUIRE",sessionNonce=row["sessionNonce"],claimSha256=row["claimSha256"])
