"""Test actual Windows handle opens against an unrelated fixture process."""
import ctypes as ct
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from applicazione import observe_spawn
from fonte_r4 import ProcessWitness,kernel
from permessi_processo_sonda import OBSERVE,permit_process_observation

spec=importlib.util.spec_from_file_location("restricted_fixture",HERE/"collauda-sicurezza-canale.py")
fixture=importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
service="S-1-5-80-4284810101-4145537350-3817871510-1605518343-162575771"
foreign="S-1-5-80-575544417-585692541-3164400496-3569693370-3755678671"


def denied(pid,rights):
    handle=kernel.OpenProcess(rights,False,pid)
    error=ct.get_last_error()
    if handle:
        kernel.CloseHandle(handle)
    assert not handle and error==5,(rights,error)


def trial():
    child=subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.read()"],
                           stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    witness=observe_spawn(child)
    handle=kernel.OpenProcess(0x60000,False,child.pid)
    assert handle
    try:
        with fixture.restrict_current(service):
            denied(child.pid,OBSERVE)
        with permit_process_observation(handle,service):
            with fixture.restrict_current(service):
                reader=ProcessWitness(witness.pid,witness.creation,witness.session)
                try:
                    reader.check()
                    for excess in (0x1,0x10,0x20,0x40,0x40000):
                        denied(child.pid,OBSERVE|excess)
                finally:
                    reader.close()
            with fixture.restrict_current(foreign):
                denied(child.pid,OBSERVE)
        with fixture.restrict_current(service):
            denied(child.pid,OBSERVE)
    finally:
        kernel.CloseHandle(handle)
        witness.close()
        child.stdin.close()
        assert child.wait(timeout=5)==0 and not child.stderr.read()
    return dict(observationHandleOpened=True,unrelatedSidDenied=True,excessRightsDenied=True,
                aclRestored=True,actualWindowsProcess=True,fixtureToken=True,
                session0Qualified=False,pixInsightStarted=False)


print(json.dumps(trial()))
