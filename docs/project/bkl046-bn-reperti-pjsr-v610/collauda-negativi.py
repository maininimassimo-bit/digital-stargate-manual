"""Adversarial replay against the archived v610 simulated capture."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root, package = map(Path,sys.argv[1:])
source = package/"raw-fixture"
authority = package/"authority-fixture.json"
expected = {
    "terminalDuplicated": "PJSR_TERMINAL_MISMATCH",
    "wrongNonce": "PJSR_FINISH_MISMATCH",
    "existingFailure": "PJSR_FAILURE_DIAGNOSTIC_PRESENT",
    "unlistedArtifact": "PJSR_RAW_INVENTORY_MISMATCH",
    "replacedSource": "PJSR_BOUND_INPUT_CHANGED",
}
results = {}
for variant, label in expected.items():
    with tempfile.TemporaryDirectory(prefix="bn-ingress-") as name:
        target = Path(name)
        raw = target/"input"
        shutil.copytree(source,raw)
        if variant=="terminalDuplicated":
            file=raw/"console.txt"
            line=file.read_bytes()
            file.write_bytes(line+line)
        elif variant=="wrongNonce":
            file=raw/"capture-finish.json"
            record=json.loads(file.read_bytes())
            record["nonce"]="5"*64
            file.write_text(json.dumps(record),encoding="utf-8")
        elif variant=="existingFailure":
            (raw/"capture-failure.json").write_text("{}",encoding="utf-8")
        elif variant=="unlistedArtifact":
            (raw/"capture"/"extra.txt").write_text("x",encoding="utf-8")
        elif variant=="replacedSource":
            file=raw/"capture-entry.js"
            file.write_bytes(file.read_bytes()+b"\n")
        out=target/"candidate"
        result = subprocess.run([sys.executable,"-I","-S","-B",str(package/"normalizza.py"),
            str(root),str(raw),str(authority),str(out)],capture_output=True,timeout=30)
        if result.returncode==0 or label.encode() not in result.stderr or out.exists():
            raise ValueError(f"{variant}: {result.stderr!r}")
        results[variant]=label
print(json.dumps(results,indent=2))
