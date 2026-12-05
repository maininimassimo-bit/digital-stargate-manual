"""Check whether QEMU can initialise WHPX, without disks or guest boot."""
import ctypes
from hashlib import file_digest
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

qemu,report=map(Path,sys.argv[1:])
with qemu.open("rb") as stream:
    executable=file_digest(stream,"sha256").hexdigest()
if executable!="d394ff6fdf64affe5b4087b952684d52d22372d8ada2e4e8da0f411396aabcc8":
    raise ValueError("Frozen QEMU executable differs")
supported=subprocess.run([str(qemu),"-accel","help"],capture_output=True,text=True,check=True)
api=ctypes.WinDLL("WinHvPlatform.dll")
get=api.WHvGetCapability
get.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)]
get.restype=ctypes.c_long
cap=ctypes.c_int32()
size=ctypes.c_uint32()
status=get(0,ctypes.byref(cap),ctypes.sizeof(cap),ctypes.byref(size))
qmp=[{"execute":"qmp_capabilities","id":"cap"},{"execute":"query-status","id":"state"},
     {"execute":"quit","id":"done"}]
commands="".join(json.dumps(command)+"\n" for command in qmp)
probes={}
for accel in ("tcg","whpx"):
    args=[str(qemu),"-machine","q35","-accel",accel,"-m","64","-smp","1","-S","-nodefaults",
          "-display","none","-monitor","none","-serial","none","-nic","none","-qmp","stdio"]
    started=time.perf_counter()
    try:
        process=subprocess.run(args,input=commands,capture_output=True,text=True,timeout=12,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired as timeout:
        probes[accel]={"outcome":"QMP timeout","seconds":round(time.perf_counter()-started,3)}
        continue
    output=[]
    for line in process.stdout.splitlines():
        try:
            output.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    responses={row.get("id"):row.get("return") for row in output if isinstance(row,dict) and "return" in row}
    probes[accel]={"exitCode":process.returncode,"qmpStatus":responses.get("state"),
                   "quitConfirmed":"done" in responses,"stderr":process.stderr.strip().replace(str(qemu), qemu.name),
                   "initialised":process.returncode==0 and "done" in responses and
                                 responses.get("state",{}).get("running") is False,
                   "seconds":round(time.perf_counter()-started,3)}

result={"host":platform.node(),"qemuSha256":executable,"compiledAccelerators":supported.stdout.splitlines()[1:],
        "whvGetCapability":{"query":"HypervisorPresent","hresult":f"0x{status & 0xFFFFFFFF:08X}",
              "bytes":size.value,"present":bool(cap.value) if status==0 else None},
        "probes":probes,"disksAttached":False,"guestBooted":False,
        "accelerationBenchmarkedOnScience":False}
with report.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(result,sort_keys=True))