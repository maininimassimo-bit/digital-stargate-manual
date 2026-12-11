"""Find attributable v571 decision candidates without emitting discussion content."""
import json
from concurrent.futures import ThreadPoolExecutor
import re
import subprocess


REPO = "maininimassimo-bit/digital-stargate-manual"
OWNER = 304545711
REPO_ID = 1299488083
CAPSULE = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
DESTINATION = "maininimassimo-bit/digital-stargate-architecture-office"


def gh(endpoint, pages=False):
    args = ["gh", "api"]
    if pages:
        args += ["--paginate", "--slurp"]
    value = json.loads(subprocess.run(
        args + [f"repos/{REPO}/{endpoint}"], check=True, capture_output=True, timeout=35,
    ).stdout)
    return [record for page in value for record in page] if pages else value


def inspect(number):
    pr = gh(f"pulls/{number}")
    if (pr["number"], pr["base"]["repo"]["id"], pr["base"]["repo"]["owner"]["id"]) != (number, REPO_ID, OWNER):
        raise ValueError(f"PR identity differs: {number}")
    sources = {"discussion": f"issues/{number}/comments", "review": f"pulls/{number}/reviews",
               "reviewComment": f"pulls/{number}/comments"}
    records = [("description", pr)]
    for kind, endpoint in sources.items():
        records.extend((kind, row) for row in gh(f"{endpoint}?per_page=100", pages=True))
    owner_count = 0
    hits = []
    for kind, row in records:
        if (row.get("user") or {}).get("id") != OWNER or row.get("author_association") != "OWNER":
            continue
        owner_count += 1
        body = (row.get("body") or "").lower()
        exact = CAPSULE in body
        version = bool(re.search(r"\bv571\b|\bv?1\.146\b", body))
        destination = DESTINATION in body
        if exact or version or destination:
            hits.append({"source": kind, "id": row["id"], "exactCapsuleMentioned": exact,
                         "versionMentioned": version, "destinationMentioned": destination,
                         "updatedAt": row.get("updated_at") or row.get("submitted_at")})
    return {"number": number, "head": pr["head"]["sha"], "recordsRead": len(records),
            "ownerRecordsRead": owner_count, "ownerCandidateReferences": hits}


def main():
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(inspect, (627, 659)))
    print(json.dumps({"schema": "BKL046_V571_OWNER_DISCOVERY_V1", "pullRequests": rows,
                      "matchingOwnerReferences": sum(len(r["ownerCandidateReferences"]) for r in rows),
                      "decisionVerified": False, "uploadPerformed": False,
                      "publisherInvoked": False}, sort_keys=True))


if __name__ == "__main__":
    main()