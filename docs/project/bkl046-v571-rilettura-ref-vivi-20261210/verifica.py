"""Reconcile the frozen v571 member index with the current project PR heads."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import runpy
import sys
from zipfile import ZipFile


READER = Path("O:/BKL046-v571-Rilettura-Remota-Combinata-20261206/verifica-remoto.py")
READER_PIN = "99761376b91446aaa85c86ff4a69516f3a1d69bbad705b03900a0079a2022560"
INDEX = Path("O:/BKL046-v571-Catena-Git-Membri-8660589a6167/riscontro.json")
PRIOR = Path("O:/BKL046-v571-Rilettura-Remota-Combinata-20261206/riscontro.json")
PRIOR_PIN = "60ddee2ed6899d30960a5c05d5bd4ee0c712e55127ceeb1017ed060fb955dabe"
REPO_ID = 1299488083
PRS = (627, 659)
MATRIX = "capsule/003"


def pinned(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Unexpected fingerprint: {path.name}")
    return raw


def heads(api, repo):
    result = {}
    for number in PRS:
        row = api(f"repos/{repo}/pulls/{number}")
        if (row["number"] != number or row["base"]["repo"]["id"] != REPO_ID
                or row["head"]["repo"]["id"] != REPO_ID
                or not re.fullmatch(r"[a-f0-9]{40}", row["head"]["sha"])):
            raise ValueError(f"Unexpected PR identity: {number}")
        result[number] = row["head"]["sha"]
    return result


def read_head(api, repo, commit, members, fetch):
    tree = api(f"repos/{repo}/git/trees/{commit}?recursive=1")
    if tree["truncated"]:
        raise ValueError(f"Truncated Git tree: {commit}")
    tree_objects = {row["sha"] for row in tree["tree"] if row["type"] == "blob"}
    wanted = sorted({row["gitBlobOid"] for row in members.values() if row["gitBlobOid"] in tree_objects})
    with ThreadPoolExecutor(max_workers=5) as pool:
        blobs = dict(zip(wanted, pool.map(fetch, wanted), strict=True))
    available = {}
    for key, row in members.items():
        if row["gitBlobOid"] not in blobs:
            continue
        raw = blobs[row["gitBlobOid"]]
        if (len(raw), sha256(raw).hexdigest()) != (row["size"], row["sha256"]):
            raise ValueError(f"Historical bytes differ: {key}")
        available[key] = {"sha256": row["sha256"], "bytes": row["size"], "carrier": "gitBlob"}

    if MATRIX in available:
        matrix_oid = members[MATRIX]["gitBlobOid"]
        expected = {members[f"nested/{number:04d}"]["member"]: members[f"nested/{number:04d}"]
                    for number in range(1, 8)}
        with ZipFile(BytesIO(blobs[matrix_oid])) as archive:
            names = archive.namelist()
            if len(names) != len(expected) or set(names) != set(expected):
                raise ValueError("Unexpected matrix members")
            for name in names:
                data = archive.read(name)
                if (len(data), sha256(data).hexdigest()) != (expected[name]["size"], expected[name]["sha256"]):
                    raise ValueError("Unexpected matrix bytes")
        for key, row in members.items():
            exact = expected.get(row["member"])
            if (key.startswith("nested/") and key not in available and exact and
                    (row["size"], row["sha256"]) == (exact["size"], exact["sha256"])):
                available[key] = {"sha256": row["sha256"], "bytes": row["size"], "carrier": "publishedNPZ"}

    counts = {"direct": sum(key.startswith("capsule/") for key in available),
              "nested": sum(key.startswith("nested/") for key in available),
              "matrixCarrierPresent": MATRIX in available,
              "remoteGitBlobs": len(blobs), "treeSize": len(tree["tree"])}
    return {"commit": commit, "counts": counts, "available": available}


def main(output):
    pinned(READER, READER_PIN)
    inherited = runpy.run_path(str(READER))
    prior = json.loads(pinned(PRIOR, PRIOR_PIN))
    members = json.loads(pinned(INDEX, inherited["INDEX_PIN"]))["members"]
    old_fetch = inherited["fetch"]
    cache = {}

    def fetch(oid):
        if oid not in cache:
            cache[oid] = old_fetch(oid)
        return cache[oid]

    before = heads(inherited["api"], inherited["REPO"])
    verified = {}
    rows = {}
    for number, commit in before.items():
        row = read_head(inherited["api"], inherited["REPO"], commit, members, fetch)
        readback = output.with_name(f"{output.stem}-pr{number}.json")
        raw = (json.dumps(row, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
        with readback.open("xb") as file:
            file.write(raw)
        verified[number] = {"head": commit, "counts": row["counts"], "reportSha256": sha256(raw).hexdigest()}
        rows[number] = row
    if heads(inherited["api"], inherited["REPO"]) != before:
        raise ValueError("Heads changed during verification")

    union = {}
    for row in rows.values():
        for key, entry in row["available"].items():
            fingerprint = (entry["sha256"], entry["bytes"])
            if union.setdefault(key, fingerprint) != fingerprint:
                raise ValueError("PRs disagree on a historical member")
    all_ids = set(prior["available"]) | set(prior["unresolved"])
    if not union.keys() <= all_ids or len(all_ids) != 101:
        raise ValueError("Historical denominator differs")
    gained = sorted(union.keys() - prior["available"].keys())
    lost = sorted(prior["available"].keys() - union.keys())
    unavailable = sorted(all_ids - union.keys())
    result = {
        "schema": "BKL046_V571_LIVE_PR_HEADS_READBACK_V1", "verifiedHeads": verified,
        "historicalReportSha256": PRIOR_PIN, "distinctGitBlobsRead": len(cache),
        "directMembers": sum(key.startswith("capsule/") for key in union),
        "nestedOccurrences": sum(key.startswith("nested/") for key in union),
        "newMemberIds": gained, "previouslyAvailableMemberIdsMissingFromBothHeads": lost,
        "remainingMemberIds": unavailable, "wholeCapsuleReadBack": False, "publisherInvoked": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
