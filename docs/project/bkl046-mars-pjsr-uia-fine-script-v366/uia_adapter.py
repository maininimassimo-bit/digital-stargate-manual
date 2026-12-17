"""Read the same bound UIA controls without sending input to the window."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from time import monotonic

PS=r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
SOURCE=Path(__file__).with_name("leggi-terminale.ps1")
SOURCE_PIN="676de957470a2a4f3dbe1696ee4afc35a6d37ce3ac21332973c8d497e5f95ec7"


def bind_provider(profile):
    source=SOURCE.read_bytes()
    if sha256(source).hexdigest()!=SOURCE_PIN:
        raise ValueError("PJSR_UIA_676de957470a2a4f3dbe1696ee4afc35a6d37ce3ac21332973c8d497e5f95ec7")
    if set(profile)!={"console","command","emptyWorkspace"}:
        raise ValueError("PJSR_UIA_PROFILE")
    selector=json.loads(json.dumps(profile))
    encoded=b64encode(source.decode("utf-8-sig").encode("utf-16le")).decode("ascii")

    def observe(window):
        raw=json.dumps({"window":window,"profile":selector},separators=(",",":"),ensure_ascii=True).encode()+b"\n"
        if len(raw)>8192:
            raise ValueError("PJSR_UIA_TICKET")
        began=monotonic()
        result=subprocess.run([PS,"-NoLogo","-NoProfile","-NonInteractive","-EncodedCommand",encoded],
                              input=raw,capture_output=True,timeout=2,creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode or len(result.stdout)>524288:
            detail=result.stderr.decode("utf-8",errors="replace")
            code=re.search(r"PJSR_UIA_[A-Z0-9]+(?:_[A-Z0-9]+)*",detail)
            raise ValueError(code.group() if code else "PJSR_UIA_OBSERVATION_FAILED")
        found=json.loads(result.stdout.decode("utf-8"))
        return {**found,"inspectionTime":began}

    return observe
