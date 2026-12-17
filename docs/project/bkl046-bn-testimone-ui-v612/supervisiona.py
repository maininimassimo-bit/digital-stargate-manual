from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from types import ModuleType

exe, marker, observer, folder = map(Path,sys.argv[1:])
reader = ModuleType("observer")
raw = observer.read_bytes()
if sha256(raw).hexdigest() != "7716189c5c9d59af1338ea76454f8f4090759fee799d7ba0cb8543f0a1ab0df3":
    raise ValueError("WIN32_OBSERVER_CHANGED")
exec(compile(raw,"observer","exec"),reader.__dict__)

def put(name,value):
    with (folder/name).open("x",encoding="utf-8") as file:
        json.dump(value,file,indent=2)

with subprocess.Popen([str(exe),str(marker)]) as child:
    original = reader.OriginalProcess(child)
    begin={"pid":child.pid,"creationFiletime":str(original.creation),"parentPid":os.getpid(),
           "imageSha256":sha256(exe.read_bytes()).hexdigest(),"markerSha256":sha256(marker.read_bytes()).hexdigest()}
    put("avvio.json",begin)
    code=child.wait(timeout=90)
    result=original.exit(child.pid,begin["creationFiletime"])
    if code != 0 or result["exitCode"] != code:
        raise ValueError("WITNESS_EXIT_MISMATCH")
    put("uscita.json",result)