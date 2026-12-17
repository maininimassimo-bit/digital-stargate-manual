import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

here=Path(__file__).parent
runtime=runpy.run_path(str(here/"image_runtime.py"))
root=here.parent
process=runpy.run_path(str(root/"BKL046-MARS-roundtrip-padre-figlio-v1/identita.py"))["LiveProcess"]
entry=runpy.run_path(str(root/"BKL046-MARS-PJSR-launcher-terminale-v377/ingresso.py"))
runtime["check_pins"](entry["file_hold"])
context=runtime["child_context"]()
assert Path(context["cwd"])==runtime["APP"]
assert "QT_PLUGIN_PATH" not in context["env"] and "PYTHONPATH" not in context["env"]
active=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
initial=active.read_bytes()

def failed(call, code):
    try:
        call()
    except ValueError as exc:
        assert str(exc)==code, str(exc)
    else:
        raise AssertionError(code)

with TemporaryDirectory(dir=here) as scratch:
    lab=Path(scratch)
    outside=lab/"DSG-BKL046-runtime-witness.dll"
    shutil.copyfile(r"C:\Windows\System32\version.dll",outside)
    copy_pin=sha256(outside.read_bytes()).hexdigest()
    child_code=("import ctypes,sys;"
        "print('READY',flush=True);sys.stdin.readline();"
        "module=ctypes.WinDLL(sys.argv[1]);"
        "print('LOADED',flush=True);sys.stdin.readline()")
    with subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",child_code,str(outside)],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          cwd=context["cwd"],env=context["env"],creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            assert child.stdout.readline()==b"READY\r\n"
            with process(child.pid) as hold:
                facts=hold.observe()
                image=Path(facts["exe"])
                roots=(image.parent,*runtime["SYSTEM_ROOTS"])
                expected={image:sha256(image.read_bytes()).hexdigest()}
                before=runtime["snapshot"](hold,facts)
                assert runtime["validate_paths"](before,roots=roots,required=expected)>0
                failed(lambda:runtime["snapshot"](hold,{**facts,"creationFiletime":"1"}),
                       "PJSR_IMAGE_PROCESS_IDENTITY")
                failed(lambda:runtime["validate_paths"](before,roots=roots,required={image:"0"*64}),
                       "PJSR_IMAGE_LOADED_MODULE_PIN")
                child.stdin.write(b"load\n")
                child.stdin.flush()
                assert child.stdout.readline()==b"LOADED\r\n"
                afterward=runtime["snapshot"](hold,facts)
                assert outside in afterward
                assert runtime["validate_paths"](afterward,roots=(*roots,lab),required={**expected,outside:copy_pin})>0
                failed(lambda:runtime["validate_paths"](afterward,roots=roots,required=expected),
                       "PJSR_IMAGE_MODULE_OUTSIDE_ROOT")
                assert sha256(outside.read_bytes()).hexdigest()==sha256(Path(r"C:\Windows\System32\version.dll").read_bytes()).hexdigest()
                child.stdin.write(b"stop\n")
                child.stdin.flush()
                assert child.wait(timeout=10)==0
        except BaseException:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)
            raise
assert active.read_bytes()==initial
report=dict(modulesBefore=len(before),modulesAfter=len(afterward),actualWin32Snapshots=True,
            alternateLocationRejected=True,wrongPinRejected=True,wrongCreationTimeRejected=True,
            qtPlatformAndConfigPinsVerified=True,explicitLaunchContext=True,
            canonicalUnchanged=True,pixInsightStarted=False)
with Path(sys.argv[1]).open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps(report,sort_keys=True))