from hashlib import file_digest, sha1, sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

here = Path(__file__).parent
root = here.parent
pins = {
    "refs.txt": "b95d682946e3a00f72893357e6ae32f446dbf4d79ec71d411d0c6c1b68112118",
    "oggetti.txt": "82e0548f09aed0ed0ce93a3d469bbe08b2a8ca4befca02e4ca61f99da756e235",
    "bundle": "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60",
}
bundle = (root / "DSG-Shared-BKL046-v1146-report-bytes-0de09c8607a6"
          / "BKL046-v1146-report-source-bytes.zip")


def read(name):
    raw = (here / name).read_bytes()
    if sha256(raw).hexdigest() != pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw.decode().splitlines()


refs = {}
for row in read("refs.txt"):
    oid, ref = row.split(" ")
    if not re.fullmatch(r"[a-f0-9]{40}", oid) or not ref.startswith("refs/") or ref in refs:
        raise ValueError("Malformed Git ref inventory")
    refs[ref] = oid
if refs["refs/verification/pull-659"] != "6d3dbd4d0f35966e6fe09cad93ac76dd066dfe0c":
    raise ValueError("Unexpected PR position")
all_objects, blob_placeholders = set(), set()
for row in read("oggetti.txt"):
    oid = row.lstrip("?")
    if not re.fullmatch(r"[a-f0-9]{40}", oid) or oid in all_objects:
        raise ValueError("Malformed Git object inventory")
    all_objects.add(oid)
    if row.startswith("?"):
        blob_placeholders.add(oid)
if not set(refs.values()).issubset(all_objects):
    raise ValueError("Incomplete ref coverage")

with bundle.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != pins["bundle"]:
        raise ValueError("Historical report bundle differs")

matched = []
total_bytes = 0
with ZipFile(bundle) as archive:
    manifest = json.loads(archive.read("manifest.json"))
    objects = manifest["objects"]
    if len(objects) != 708 or len(archive.namelist()) != len(objects) + 1:
        raise ValueError("Unexpected historical object inventory")
    for expected, size in sorted(objects.items()):
        member = archive.getinfo(f"objects/{expected}.json")
        if member.file_size != size:
            raise ValueError("Historical member size differs")
        content_hash, oid_hash = sha256(), sha1(f"blob {size}\0".encode())
        count = 0
        with archive.open(member) as stream:
            while chunk := stream.read(1024**2):
                count += len(chunk)
                content_hash.update(chunk)
                oid_hash.update(chunk)
        if count != size or content_hash.hexdigest() != expected:
            raise ValueError("Historical member bytes differ")
        total_bytes += count
        git_oid = oid_hash.hexdigest()
        if git_oid in all_objects:
            matched.append({"candidateGitBlob": git_oid, "sha256": expected, "bytes": size})

print(json.dumps({
    "schema": "BKL046_V1146_EXACT_REPORTS_GIT_HISTORY_V1",
    "repository": "maininimassimo-bit/digital-stargate-manual",
    "pins": pins, "historicalReports": len(objects), "verifiedHistoricalBytes": total_bytes,
    "headRefs": sum(k.startswith("refs/heads/") for k in refs),
    "tagRefs": sum(k.startswith("refs/tags/") for k in refs),
    "extraPrRefs": {k: v for k, v in refs.items() if k.startswith("refs/verification/")},
    "reachableObjectIds": len(all_objects), "reachableBlobPlaceholders": len(blob_placeholders),
    "candidates": matched, "candidateCount": len(matched),
    "releaseAssetsCompared": False, "redistributionRightsEstablished": False,
    "completeGitHubTransfer": False, "scientificClosures": 0,
}, indent=2, sort_keys=True))
