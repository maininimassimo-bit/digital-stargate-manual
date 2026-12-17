"""Verify the exact v571 members already readable from a fixed GitHub commit."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

SCOPE_SHA256 = "6c614c81a750d1f8ac81894ee7e16d2d9ac81ef280e04472a0502e7ee41eafd4"
MATRIX_MEMBER = "objects/Matrici-GaiaXPy-campionamento-reale-v1.npz"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def fetch(repository, commit, row):
    api_path = f"repos/{repository}/contents/{row['path']}?ref={commit}"
    response = subprocess.run(["gh", "api", api_path], capture_output=True, timeout=30)
    require(response.returncode == 0, f"Remote path unavailable: {row['path']}")
    item = json.loads(response.stdout)
    require(item["path"] == row["path"] and item["encoding"] == "base64" and
            item["sha"] == row["gitBlobOid"], f"Remote Git identity differs: {row['member']}")
    raw = b64decode("".join(item["content"].split()), validate=True)
    require(item["size"] == len(raw) == row["bytes"] and
            sha256(raw).hexdigest() == row["sha256"] and
            sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == item["sha"],
            f"Remote byte readback differs: {row['member']}")
    return row["member"], raw


def verify(scope_path, output):
    raw_scope = scope_path.read_bytes()
    require(sha256(raw_scope).hexdigest() == SCOPE_SHA256, "Publication scope altered")
    scope = json.loads(raw_scope)
    rows = scope["remoteDirectMembers"]
    with ThreadPoolExecutor(max_workers=4) as executor:
        remote = dict(executor.map(lambda row: fetch(scope["repository"], scope["sourceCommit"], row), rows))
    require(len(remote) == scope["remotelyVerifiedDirectMembers"] == 20, "Direct scope count differs")
    expected = scope["verifiedRemoteArrays"]
    with ZipFile(BytesIO(remote[MATRIX_MEMBER])) as matrix:
        require(sorted(matrix.namelist()) == sorted(row["member"] for row in expected),
                "Remote array inventory differs")
        for row in expected:
            payload = matrix.read(row["member"])
            require(len(payload) == row["bytes"] and sha256(payload).hexdigest() == row["sha256"],
                    f"Remote array differs: {row['member']}")
    result = {
        "schema": "BKL046_V571_GITHUB_DIRECT_SUBSET_READBACK_V1",
        "scopeSha256": SCOPE_SHA256,
        "sourceCommit": scope["sourceCommit"],
        "directMembersByteVerified": len(remote),
        "distinctArrayMembersByteVerified": len(expected),
        "directMembersRequiredLocally": scope["remainingLocalDirectMembers"],
        "fullRemoteOnlyRestoration": False,
        "uploadPerformed": False,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    verify(*(Path(arg) for arg in sys.argv[1:]))

