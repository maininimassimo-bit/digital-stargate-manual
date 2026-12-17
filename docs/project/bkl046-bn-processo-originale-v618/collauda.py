"""Use the v618 owner against an actual harmless subprocess on DSG-Shared."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).parent))
from proprietario import Owned,file_sha,native_command,win32_observer

archive=Path(sys.argv[1])
observer=win32_observer(archive/"BKL046-BN-testimone-Win32-v598/osserva.py")
executable=Path(sys.executable)
code="import sys; sys.stdin.buffer.readline(); raise SystemExit(int(sys.argv[1]))"
tested=[]
for rc in (0,37,259):
    with subprocess.Popen([sys.executable,"-I","-S","-B","-c",code,str(rc)],
                          stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            try:
                Owned(child,executable,"0"*64,observer)
            except ValueError as error:
                assert str(error)=="ORIGINAL_IMAGE_OR_LIFETIME_MISMATCH"
            else:
                raise AssertionError("Wrong executable digest accepted")
            bound=Owned(child,executable,file_sha(executable),observer)
            assert bound.identity()["parentPid"]==os.getpid()
            assert bound.await_exit(0.01) is None
        finally:
            child.stdin.close()
        observed=bound.await_exit(10)
        assert observed["pid"]==child.pid and observed["exitCode"]==rc
        assert int(observed["creationFiletime"])<int(observed["exitFiletime"])
        tested.append(observed)
r=archive/"BKL046-BN-staging-padre-v616/stage-fixture/capture-entry.js"
command=native_command(r,file_sha(r))
assert command[-1]=="-r="+str(r)
assert command[1:5]==["-n","--automation-mode","--no-startup-scripts","--no-startup-check-updates"]
try:
    native_command(r,"0"*64)
except ValueError as error:
    assert str(error)=="PJSR_ENTRY_CHANGED"
else:
    raise AssertionError("Wrong source digest accepted")
spec=Path(r"C:\Program Files\PixInsight\doc\docs\CommandLineInterface\CommandLineInterface.html")
print(json.dumps({"schema":"BKL046-BN-owned-launch-exit-v618","observedExit":tested,
                  "nativeCommandConstructed":True,"nativeCommandExecuted":False,
                  "incorrectImagePinRejected":True,"incorrectSourcePinRejected":True,
                  "liveTimeoutPreservedOwnership":True,"cliDocumentSha256":sha256(spec.read_bytes()).hexdigest(),
                  "pixInsightStarted":False,"admissionRequested":False},indent=2))
