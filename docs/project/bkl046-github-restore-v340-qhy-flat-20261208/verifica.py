"""Verify recovered Git blobs and rerun three historical deliverables."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def run(root, runtime, out):
    manifest = json.loads((root / "manifest.json").read_bytes())
    destinations = {entry["local"] for entry in manifest}
    remotes = {(entry["commit"], entry["path"]) for entry in manifest}
    require(len(manifest) == len(destinations) == 24 and len(remotes) == 23, "manifest roster")
    for entry in manifest:
        path = root / entry["local"]
        require(root in path.resolve(strict=True).parents, "manifest path")
        raw = path.read_bytes()
        header = f"blob {len(raw)}\0".encode()
        require((len(raw), sha256(raw).hexdigest(), sha1(header + raw).hexdigest()) ==
                (entry["bytes"], entry["sha256"], entry["gitBlob"]), entry["local"])

    out.mkdir()
    ledger, flat, qhy = (root / "remoto" / name for name in ("ledger", "flat", "qhy"))
    cases = (
        (ledger / "consolida.py", [ledger, out / "ledger"]),
        (flat / "misura.py", [flat, out / "flat.json"]),
        (qhy / "collauda.py", [runtime, out, out / "qhy.json"]),
    )
    for script, args in cases:
        subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *map(str, args)], check=True)
    pairs = {
        "ledger": (ledger / "finali" / "rendiconto-v340.json", out / "ledger" / "rendiconto-v340.json"),
        "knowledge": (ledger / "finali" / "conoscenza-v340.json", out / "ledger" / "conoscenza-v340.json"),
        "flat": (flat / "riscontro.json", out / "flat.json"),
        "qhy": (qhy / "riscontro.json", out / "qhy.json"),
    }
    proof = {}
    for key, (original, reproduced) in pairs.items():
        raw = original.read_bytes()
        require(raw == reproduced.read_bytes(), key)
        proof[key] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
    report = {"schema": "BKL046_GITHUB_RESTORE_V340_QHY_FLAT_V1",
              "verifiedPathInstances": len(destinations), "remoteObjects": len(remotes),
              "exactComputationalOutputs": proof, "additionalScientificClosures": 0,
              "nativeExecutions": 0, "requiredRuntime": "DSG-Shared Python with preinstalled NumPy/Astropy",
              "completeGithubTransferVerified": False}
    with (out / "riscontro.json").open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
