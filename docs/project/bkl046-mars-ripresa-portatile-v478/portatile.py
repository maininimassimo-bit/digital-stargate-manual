"""Run the pinned v470 one-shot runner using the v477 readback on local archives."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(r"C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-ripresa-portatile-v478")
POWERSHELL = Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
V470 = "01da3ba99c124a1bf7086faca35b900dc164931d955fd91ea811c0379f5f0a10"
V477 = "cb16dd9d3f033bffa0b9db8b4876c1b61167af803f47f8d3670c5a689a52bd3c"
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{7}Z")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def readback(mode, stamp):
    require(mode in ("Fixture", "After") and STAMP.fullmatch(stamp), "PJSR_PORTABLE_READBACK_ARGUMENT")
    script = r"""
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$env:PSModulePath = Join-Path $PSHOME 'Modules'
try {
    $base='C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-ripresa-portatile-v478'
    $file=Join-Path $base 'Verifica-Sonda-da-Archivio.ps1'
    $bytes=[IO.File]::ReadAllBytes($file)
    $sha=[Security.Cryptography.SHA256]::Create()
    try { $h=[BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($h -cne 'VERIFIER_PIN') { throw 'PJSR_PORTABLE_READBACK_PIN' }
    $block=[scriptblock]::Create([Text.UTF8Encoding]::new($false,$true).GetString($bytes))
    & $block -Mode READBACK_MODE -EarliestUtc 'VERIFIED_STAMP' -ArchiveRoot (Join-Path $base 'archivi')
    exit 0
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
""".replace("VERIFIER_PIN", V477).replace("READBACK_MODE", mode).replace("VERIFIED_STAMP", stamp)
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    response = subprocess.run([str(POWERSHELL), "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                              capture_output=True, check=True, timeout=60)
    return json.loads(response.stdout)


def portable_after(stamp):
    return readback("After", stamp)


def runner_source(raw):
    require(sha256(raw).hexdigest() == V470, "PJSR_PORTABLE_RUNNER_PIN")
    source = raw.decode("utf-8")
    binding = 'after=base["verify_after"]'
    require(source.count(binding) == 1, "PJSR_PORTABLE_RUNNER_BINDING")
    return source.replace(binding, "after=portable_after")


def main(mode):
    require(mode in ("Inspect", "Resume"), "PJSR_PORTABLE_RUNNER_MODE")
    require(Path(__file__).parent.resolve() == HERE, "PJSR_PORTABLE_DIR")
    runner = HERE / "riprendi_sonda.py"
    source = runner_source(runner.read_bytes())
    scope = {"__file__": str(runner), "__name__": "pjsr_portable_runner",
             "portable_after": portable_after}
    exec(compile(source, str(runner), "exec"), scope)
    return scope["main"](HERE / "osservatore_scm.py", HERE / "confine.py", mode == "Inspect")


if __name__ == "__main__":
    require(len(sys.argv) == 2, "PJSR_PORTABLE_USAGE")
    print(json.dumps(main(sys.argv[1]), sort_keys=True))
