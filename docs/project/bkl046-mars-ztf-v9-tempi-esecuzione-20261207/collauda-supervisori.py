"""Exercise the scientific join against a delayed real named-pipe client."""
import ast
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
sys.path.append(str(HERE/"interoperabilita"))
from conferma import PIPE_PREFIX
from fonte_r4 import ProcessWitness,kernel
from supervisori import Channel,SupervisorGroup


def facts(pid,handle):
    clocks=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    assert kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in clocks))
    assert kernel.ProcessIdToSessionId(pid,ct.byref(session))
    return dict(pid=pid,session=session.value,creation=clocks[0].dwHighDateTime<<32|clocks[0].dwLowDateTime)


def handler(pipe,original,read):
    assert read()==admitted
    assert pipe.poll(2)
    assert pipe.recv_bytes(64)==b"science"
    return {"pid":original.pid,"scientificResultCollected":True}


kernel.GetCurrentProcess.restype=w.HANDLE
parent=ProcessWitness(**facts(os.getpid(),kernel.GetCurrentProcess()))
admitted=dict(session=parent.session,originalParentPid=parent.pid)
named=PIPE_PREFIX+uuid4().hex
fixture="const fs=require('node:fs'); const fd=fs.openSync(process.argv[1],'r+');setTimeout(()=>{fs.writeSync(fd,'science');},900);setTimeout(()=>fs.closeSync(fd),1700);"
try:
    with SupervisorGroup([Channel("terminal",named,handler)],seconds=4) as group:
        process=subprocess.Popen([sys.argv[1],"-e",fixture,named])
        witness=ProcessWitness(**facts(process.pid,process._handle))
        try:
            group.bind_application(application=witness,registered_parent=parent,read_live=lambda:admitted,admission=admitted)
            measured=monotonic()
            result=group.finish()
            elapsed=monotonic()-measured
            assert elapsed>.7 and result=={"terminal":{"pid":process.pid,"scientificResultCollected":True}}
        finally:
            process.wait(timeout=4)
            witness.close()
finally:
    parent.close()
source=ast.parse((HERE/"padre_scientifico.py").read_bytes())
close=next(node for node in ast.walk(source) if isinstance(node,ast.FunctionDef) and node.name=="close_native")
join=next(node for node in ast.walk(close) if isinstance(node,ast.Call) and
          isinstance(node.func,ast.Attribute) and node.func.attr=="finish_channels")
assert not join.args and not join.keywords
print(json.dumps(dict(planDeadlineUsed=True,closeTimeoutNotUsedForScience=True,
    joinedDelayedChannel=True,elapsedSeconds=round(elapsed,3),pixInsightStarted=False)))
