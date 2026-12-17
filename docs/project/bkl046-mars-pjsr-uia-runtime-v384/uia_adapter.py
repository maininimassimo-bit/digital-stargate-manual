"""Read the same bound UIA controls without sending input to the window."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from time import monotonic

PS=r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
SYSTEM=Path("C:/Windows/System32")
WORK=SYSTEM / "WindowsPowerShell/v1.0"
PS_PIN="d8f182560210d43baaf767d482ad1dc1207372522e91413b9d5e515a875e552d"
INTEROP=Path(__file__).with_name("Interop.dll")
INTEROP_PIN="d2fa2ebbed9e7138a23a3a19051ae783563e9a285e523ad9cfc12cd69eba503c"
SOURCE=Path(__file__).with_name("leggi-terminale.ps1")
SOURCE_PIN="cb0b52ba8411e77ecb7fd1018c80c1902e2409b02e64b233992d6dda090604d7"


def process_environment():
    return {"SystemRoot":r"C:\Windows","WINDIR":r"C:\Windows",
            "PATH":str(SYSTEM),"PSModulePath":str(WORK / "Modules"),
            "TEMP":str(WORK),"TMP":str(WORK)}


def bind_provider(profile):
    source=SOURCE.read_bytes()
    interop=INTEROP.read_bytes()
    if sha256(source).hexdigest()!=SOURCE_PIN or sha256(interop).hexdigest()!=INTEROP_PIN:
        raise ValueError("PJSR_UIA_SNAPSHOT_PIN")
    if sha256(Path(PS).read_bytes()).hexdigest()!=PS_PIN:
        raise ValueError("PJSR_UIA_EXECUTABLE_PIN")
    if set(profile)!={"console","command","emptyWorkspace"}:
        raise ValueError("PJSR_UIA_PROFILE")
    selector=json.loads(json.dumps(profile))
    encoded=b64encode(source.decode("utf-8-sig").encode("utf-16le")).decode("ascii")

    def observe(window):
        raw=json.dumps({"window":window,"profile":selector,"interop":b64encode(interop).decode("ascii")},separators=(",",":"),ensure_ascii=True).encode()+b"\n"
        if len(raw)>20000:
            raise ValueError("PJSR_UIA_TICKET")
        began=monotonic()
        result=subprocess.run([PS,"-NoLogo","-NoProfile","-NonInteractive","-EncodedCommand",encoded],
                              input=raw,capture_output=True,timeout=2,cwd=WORK,env=process_environment(),
                              creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode or len(result.stdout)>524288:
            detail=result.stderr.decode("utf-8",errors="replace")
            code=re.search(r"PJSR_UIA_[A-Z0-9]+(?:_[A-Z0-9]+)*",detail)
            raise ValueError(code.group() if code else "PJSR_UIA_OBSERVATION_FAILED")
        found=json.loads(result.stdout.decode("utf-8"))
        return {**found,"inspectionTime":began}

    return observe
