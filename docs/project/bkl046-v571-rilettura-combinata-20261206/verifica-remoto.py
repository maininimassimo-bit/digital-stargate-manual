"""Reread v571 project Git blobs and members of the published matrix at a pinned commit."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import zipfile

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "c0d633dbc6b9f53ffaef489eed1a75285359c05e"
INDEX_PIN = "d7c61dbebc334275eb52be3476bbf06bf2b2b3b521d1c79659d5d48e1055a76b"
MATRIX_PATH = "docs/evidenze/bkl046-v571-matrici-gaia-dr3-20261205/Matrici-GaiaXPy-campionamento-reale-v1.npz"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def api(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", endpoint], timeout=35))


def fetch(oid):
    blob = api(f"repos/{REPO}/git/blobs/{oid}")
    if blob["encoding"] != "base64" or blob["sha"] != oid:
        raise ValueError(f"Git object differs: {oid}")
    raw = base64.b64decode("".join(blob["content"].split()), validate=True)
    identity = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if identity != oid or blob["size"] != len(raw):
        raise ValueError(f"Git content differs: {oid}")
    return raw


def main(index_path, output):
    index_raw = index_path.read_bytes()
    if sha(index_raw) != INDEX_PIN:
        raise ValueError("Frozen historical index differs")
    index = json.loads(index_raw)["members"]
    if len(index) != 101:
        raise ValueError("Frozen historical member count differs")
    tree = api(f"repos/{REPO}/git/trees/{HEAD}?recursive=1")
    if tree["truncated"]:
        raise ValueError("Project tree truncated")
    paths: dict[str, list[str]] = {}
    for entry in tree["tree"]:
        if entry["type"] == "blob":
            paths.setdefault(entry["sha"], []).append(entry["path"])
    candidates = sorted({row["gitBlobOid"] for row in index.values() if row["gitBlobOid"] in paths})
    with ThreadPoolExecutor(max_workers=5) as pool:
        downloaded = dict(zip(candidates, pool.map(fetch, candidates), strict=True))
    matrix_oid, = [oid for oid in downloaded if MATRIX_PATH in paths[oid]]
    if sha(downloaded[matrix_oid]) != index["capsule/003"]["sha256"]:
        raise ValueError("Matrix carrier differs")
    expected_arrays = {index[f'nested/{number:04d}']['member']: index[f'nested/{number:04d}']['size'] for number in range(1, 8)}
    arrays = {}
    with zipfile.ZipFile(BytesIO(downloaded[matrix_oid])) as archive:
        for info in archive.infolist():
            if info.is_dir() or expected_arrays.get(info.filename) != info.file_size:
                raise ValueError("Unexpected matrix member")
            raw = archive.read(info)
            if info.filename in arrays:
                raise ValueError("Duplicate matrix entry")
            arrays[info.filename] = {"sha256": sha(raw), "bytes": len(raw)}
    if set(arrays) != set(expected_arrays):
        raise ValueError('Historical matrix inventory differs')
    available, missing = {}, {}
    for id_, row in index.items():
        name, digest, size, oid = row["member"], row["sha256"], row["size"], row["gitBlobOid"]
        if oid in downloaded:
            raw = downloaded[oid]
            if sha(raw) != digest or len(raw) != size:
                raise ValueError(f"Historical bytes differ: {id_}")
            available[id_] = {"carrier": "gitBlob", "paths": sorted(paths[oid]), "blob": oid,
                              "sha256": digest, "bytes": size}
        elif id_.startswith("nested/") and name in arrays and arrays[name] == {"sha256": digest, "bytes": size}:
            available[id_] = {"carrier": "publishedNPZ", "path": MATRIX_PATH, "blob": matrix_oid,
                              "archiveMember": name, "sha256": digest, "bytes": size}
        else:
            missing[id_] = {"member": name, "sha256": digest, "bytes": size}
    counts = Counter(("direct" if k.startswith("capsule/") else "nested", v["carrier"])
                     for k, v in available.items())
    observed = {"directGit": counts["direct", "gitBlob"], "nestedGit": counts["nested", "gitBlob"],
                "nestedPublishedNPZ": counts["nested", "publishedNPZ"], "remoteGitBlobs": len(downloaded),
                "remainingDirect": sum(k.startswith("capsule/") for k in missing),
                "remainingNested": sum(k.startswith("nested/") for k in missing)}
    print(json.dumps(observed), flush=True)
    result = {"schema": "BKL046_V571_REMOTELY_READABLE_MEMBERS_V2", "repo": REPO, "commit": HEAD,
              "indexSha256": INDEX_PIN, "counts": observed, "available": available, "unresolved": missing,
              "fullCapsuleReadBack": False, "publisherInvoked": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
