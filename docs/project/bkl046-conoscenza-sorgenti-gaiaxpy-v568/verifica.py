from hashlib import file_digest, sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

here = Path(__file__).parent
manifest_path = here / "manifest.json"
manifest_bytes = manifest_path.read_bytes()
cfg = json.loads(manifest_bytes)
capsule = (here.parent / "DSG-Shared-BKL046-v571-capsula-b35286574ee8"
           / "BKL046-v571-v1146-capsula-locale.zip")
with capsule.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != cfg["archivedCapsuleSha256"]:
        raise ValueError("Historical capsule differs")


def keep(path, payload):
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError(f"Staged file differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(payload)


records = []
with ZipFile(capsule) as archive:
    for member, upstream, pin in cfg["members"]:
        url = f'https://raw.githubusercontent.com/{cfg["upstreamRepository"]}/{cfg["commit"]}/{upstream}'
        local = archive.read(f"objects/{member}")
        request = Request(url, headers={"User-Agent": "DigitalStarGate/BKL046"})
        with urlopen(request, timeout=30) as reply:
            source = reply.read(1000001)
        if len(source) > 1000000 or sha256(local).hexdigest() != pin or local != source:
            raise ValueError(f"Upstream bytes differ: {upstream}")
        if upstream == "LICENSE" and not all(s in source for s in (
                b"BSD 3-Clause Licence", b"Copyright (c), DPAC, CU5, DPCI.",
                b"DISCLAIMED", b"Neither the name of the copyright holder")):
            raise ValueError("Unexpected upstream license text")
        destination = here / "upstream" / upstream
        destination.parent.mkdir(parents=True, exist_ok=True)
        keep(destination, source)
        records.append({"upstreamPath": upstream, "sha256": pin, "bytes": len(source),
                        "archivedMember": member, "exactMatch": True})
if len(records) != 4 or sum(record["upstreamPath"] == "LICENSE" for record in records) != 1:
    raise ValueError("Redistribution set incomplete")
print(json.dumps({
    "schema": "BKL046_GAIAXPY_SOURCE_DEPENDENCIES_READBACK_V1", "sourceCommit": cfg["commit"],
    "manifestSha256": sha256(manifest_bytes).hexdigest(), "files": records,
    "redistributionScope": "Three exact upstream Python files with their complete BSD-3-Clause LICENSE",
    "allHistoricalReportsCleared": False, "completeGitHubTransfer": False, "scientificClosures": 0,
}, indent=2, sort_keys=True))
