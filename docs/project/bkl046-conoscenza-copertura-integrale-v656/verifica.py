"""Audit exact Git blob coverage of the v1.146 historical reports."""
import collections
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


CAPSULE_SHA = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
GIT_OID = re.compile(r"[0-9a-f]{40}")


def require(valid, message):
    if not valid:
        raise ValueError(message)


def digest_report(archive, path, length):
    sha256 = hashlib.sha256()
    blob = hashlib.sha1(f"blob {length}\0".encode("ascii"))
    byte_count = 0
    with archive.open(path) as report:
        while chunk := report.read(1 << 20):
            sha256.update(chunk)
            blob.update(chunk)
            byte_count += len(chunk)
    require(byte_count == length, path)
    return sha256.hexdigest(), blob.hexdigest()


def audit(capsule, inventory, tree, head):
    require(GIT_OID.fullmatch(head), "Invalid baseline commit")
    require(tree["truncated"] is False and GIT_OID.fullmatch(tree["sha"]), "Incomplete tree")
    inventory_rows = inventory["reports"]
    require(inventory["ordinalBase"] == 0, "Invalid ordinal base")
    require(len(inventory_rows) == 708, "Invalid inventory size")
    paths = collections.defaultdict(list)
    by_path = {}
    for entry in tree["tree"]:
        path = entry["path"]
        require(path not in by_path, "Duplicated tree path")
        by_path[path] = entry
        if entry["type"] == "blob" and entry["mode"] in ("100644", "100755"):
            require(GIT_OID.fullmatch(entry["sha"]), "Invalid Git blob")
            paths[entry["sha"]].append(path)

    results = []
    digests = {}
    with capsule.open("rb") as source:
        require(hashlib.file_digest(source, "sha256").hexdigest() == CAPSULE_SHA,
                "Unexpected capsule SHA-256")
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            members = archive.namelist()
            require(len(members) == len(set(members)), "Duplicate ZIP members")
            manifest = json.loads(archive.read("manifest.json"))
            manifest_rows = manifest["reports"]
            require(len(manifest_rows) == len(inventory_rows), "Manifest-report count differs")
            expected_objects = {f"objects/{row['sha256']}.json" for row in manifest_rows}
            require(set(members) == {"manifest.json"} | expected_objects, "Unexpected ZIP object set")
            for n, (saved, indexed) in enumerate(zip(manifest_rows, inventory_rows, strict=True)):
                sha256 = saved["sha256"]
                require(saved["ordinal"] == indexed["ordinal"] == n, "Ordinal mismatch")
                require(sha256 == indexed["sha256"] and saved["filename"] == indexed["file"],
                        f"Index mismatch at ordinal {n}")
                length = indexed["bytes"]
                path = f"objects/{sha256}.json"
                require(archive.getinfo(path).file_size == length, f"Size mismatch at ordinal {n}")
                if sha256 not in digests:
                    observed, git_blob = digest_report(archive, path, length)
                    require(observed == sha256, f"SHA-256 mismatch at ordinal {n}")
                    digests[sha256] = git_blob
                git_blob = digests[sha256]
                matches = sorted(paths[git_blob])
                open_portable = [path for path in indexed["portablePaths"] if path in by_path]
                results.append(dict(
                    ordinal=n, name=saved["filename"], bytes=length, sha256=sha256,
                    gitBlob=git_blob, exactPaths=matches, indexedPortablePathsStillPresent=open_portable,
                    reviewHints=indexed["reviewHints"],
                ))

    absent = [row for row in results if not row["exactPaths"]]
    pending_hints = collections.Counter(hint for row in absent for hint in row["reviewHints"])
    pending_sizes = collections.Counter(
        "upTo16KiB" if row["bytes"] <= 16 * 1024 else
        "upTo1MiB" if row["bytes"] <= 1024 ** 2 else "above1MiB"
        for row in absent
    )
    summary = dict(
        schema="BKL046-knowledge-coverage-v656", head=head, tree=tree["sha"],
        archiveSha256=CAPSULE_SHA, uniqueReportObjects=len(digests), reportsVerified=len(results),
        originalReportBytes=sum(row["bytes"] for row in results),
        exactPublishedReports=len(results) - len(absent), pendingExactReports=len(absent),
        pendingExactBytes=sum(row["bytes"] for row in absent),
        pendingWithIndexedPortablePath=sum(bool(row["indexedPortablePathsStillPresent"]) for row in absent),
        pendingWithoutInventoryReviewHints=sum(not row["reviewHints"] for row in absent),
        pendingWithInventoryReviewHints=sum(bool(row["reviewHints"]) for row in absent),
        pendingReviewHints=dict(sorted(pending_hints.items())),
        pendingSizeBuckets=dict(sorted(pending_sizes.items())),
    )
    return {"summary": summary, "reports": results}


if __name__ == "__main__":
    capsule, inventory_path, tree_path, destination = map(Path, sys.argv[1:5])
    result = audit(capsule, json.loads(inventory_path.read_bytes()),
                   json.loads(tree_path.read_bytes()), sys.argv[5])
    with destination.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps(result["summary"]))