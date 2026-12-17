"""Measure the full v9 capacity budget at rest without requesting admission."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import socket
import sys
import time

PACKAGE = Path("O:/BKL046-MARS-ZTF-V9-Capacita-Avvio-20261207")
REFERENCE = Path("O:/BKL046-API-probe-R4-Perdita-Custode-R18-R2-20261208/capacita-mars-v9.json")
CATALOG = "23c2fc5c4d5bcad1f1189199da23bbc7ee4b17fa6071a9b3c39eb70f8b2763c0"


def sha(data):
    return sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    require(socket.gethostname().upper() == "DSG-SHARED", "Wrong host")
    manifest = (PACKAGE / "manifest-candidato.json").read_bytes()
    require(sha(manifest) == CATALOG, "Capacity manifest")
    launcher = PACKAGE / "launcher"
    files = json.loads(manifest)["files"]
    require({p.name for p in launcher.iterdir() if p.is_file()} == set(files), "Package coverage")
    for name, row in files.items():
        data = (launcher / name).read_bytes()
        require((len(data), sha(data)) == (row["bytes"], row["sha256"]), name)
    sys.path.insert(0, str(launcher))
    from capacita_avvio import enforce_capacity, inspect_capacity

    samples = []
    for index in range(5):
        if index:
            time.sleep(1)
        result = inspect_capacity(Path("O:/"), Path("K:/"))
        require(result["trackedArtifactsOnly"] and not result["nativePeakMeasured"], "Scope")
        try:
            ok = enforce_capacity(result)
        except ValueError as exc:
            ok = False
            result["failedCheck"] = str(exc)
        result["pass"] = ok
        result["utc"] = datetime.now(timezone.utc).isoformat()
        samples.append(result)
    limits = samples[0]["minimum"]
    require(all(row["minimum"] == limits for row in samples), "Capacity threshold drift")
    margin = {name: min(row["available"][name] for row in samples) - threshold
              for name, threshold in limits.items()}
    old = REFERENCE.read_bytes()
    previous = json.loads(old)
    require(previous["outputBytes"]["minimum"] == limits["outputBytes"], "Historical threshold drift")
    print(json.dumps(dict(schema="BKL046_V9_CAPACITY_READBACK_V1", host=socket.gethostname(),
          verifiedPackageFiles=len(files), packageManifestSha256=CATALOG,
          previousObservationSha256=sha(old), previousObservationUtc=previous["utc"],
          previousOutputBytes=previous["outputBytes"], currentMinimumMarginBytes=margin,
          samples=samples, allRestSamplesMeetTrackedBudget=all(row["pass"] for row in samples),
          canonicalRegistryAccessed=False, nativeAdmissionRequested=False, pixInsightStarted=False,
          nativePeakMeasured=False), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
