import argparse
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import file_digest, sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile


REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "ac82ce06acdc8e12a3f5c65ff776365b52875276"
INVENTORY_PIN = "d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
STRUCTURES = (".zip", ".tar", ".tar.gz", ".tgz", ".gz", ".7z", ".zst")
RECORD_0647 = "460cd86e66ac48573cd7b49624f48fb212638615f2370d284843e2ab5cb1b58b"
LIMIT = 1024**3
MAX_NESTED = 96*1024**2


def api(*args):
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, timeout=160).stdout


def artifact_summary():
    pages = json.loads(api(f"repos/{REPO}/actions/artifacts?per_page=100", "--paginate", "--slurp"))
    rows = [artifact for page in pages for artifact in page["artifacts"]]
    indexed = {row["id"]: row for row in rows}
    advertised = sorted({page["total_count"] for page in pages})
    live = [row for row in indexed.values() if not row["expired"]]
    relevant = [row for row in live if re.search(r"BKL.?046|571|1[._]146|1[._]171|v1171", row["name"], re.I)]
    pages_live = [row for row in live if row["name"] == "github-pages"]
    latest = sorted(pages_live, key=lambda row: (row["created_at"], row["id"]), reverse=True)[:5]
    inspect = {row["id"]: row for row in relevant+latest}
    return {"uniqueEntriesSeen": len(indexed), "reportedTotals": advertised,
            "duplicateEntriesDuringPagination": len(rows)-len(indexed),
            "inventoryCountConsistentAcrossPages": advertised == [len(rows)] and len(indexed) == len(rows),
            "unexpiredSeen": len(live), "unexpiredPagesSnapshots": len(pages_live),
            "explicitDeliveryNameMatches": len(relevant)}, inspect


class Inspector:
    def __init__(self, targets):
        self.targets = targets
        self.checked_bytes = 0
        self.regular_members = 0
        self.matches = []
        self.skipped = []

    def leaf(self, stream, size, name, depth):
        if size < 0:
            raise ValueError("Invalid archive member length")
        self.checked_bytes += size
        self.regular_members += 1
        if self.checked_bytes > LIMIT or self.regular_members > 30_000:
            raise ValueError("Carrier expansion exceeded fixed scope")
        lower = name.lower()
        nested = lower.endswith(STRUCTURES)
        if lower.endswith((".tar", ".tar.gz", ".tgz")) and depth < 3 and size not in self.targets:
            self.container(stream, name, depth+1)
            return
        if nested and (depth >= 3 or size > MAX_NESTED):
            self.skipped.append({"member": name, "size": size, "reason": "nestedSizeOrDepth"})
            return
        if nested:
            raw = stream.read(size+1)
            if len(raw) != size:
                raise ValueError("Declared nested size differs")
            self.hash_match(raw, name)
            self.container(BytesIO(raw), name, depth+1)
        elif size in self.targets:
            digest = sha256()
            total = 0
            while block := stream.read(1024**2):
                digest.update(block)
                total += len(block)
            if total != size:
                raise ValueError("Declared member size differs")
            self.check_hash(size, digest.hexdigest(), name)

    def hash_match(self, raw, name):
        if len(raw) in self.targets:
            self.check_hash(len(raw), sha256(raw).hexdigest(), name)

    def check_hash(self, size, digest, name):
        if digest in self.targets[size]:
            self.matches.append({"ordinal": self.targets[size][digest], "sha256": digest, "member": name})

    def container(self, stream, name, depth=0):
        lower = name.lower()
        if lower.endswith(".zip"):
            with ZipFile(stream) as archive:
                seen = set()
                for entry in archive.infolist():
                    if entry.is_dir():
                        continue
                    if entry.filename in seen:
                        raise ValueError("Duplicate archive member")
                    seen.add(entry.filename)
                    with archive.open(entry) as member:
                        self.leaf(member, entry.file_size, name+"!"+entry.filename, depth)
        elif lower.endswith((".tar", ".tar.gz", ".tgz")):
            with tarfile.open(fileobj=stream, mode="r|*") as archive:
                for entry in archive:
                    if entry.isfile():
                        with archive.extractfile(entry) as member:
                            self.leaf(member, entry.size, name+"!"+entry.name, depth)
        elif lower.endswith(".gz"):
            with gzip.GzipFile(fileobj=stream) as compressed:
                content = compressed.read(MAX_NESTED+1)
            if len(content) > MAX_NESTED:
                self.skipped.append({"member": name, "reason": "gzipExpansionExceeded"})
            else:
                self.leaf(BytesIO(content), len(content), name[:-3], depth)
        else:
            self.skipped.append({"member": name, "reason": "unsupportedContainer"})

    def report(self):
        return {"regularMembers": self.regular_members, "expandedBytes": self.checked_bytes,
                "skipped": self.skipped, "matches": self.matches}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capsule", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with ZipFile(args.capsule) as package:
        manifest = package.read("inventory.json")
    if sha256(manifest).hexdigest() != INVENTORY_PIN:
        raise ValueError("Frozen inventory differs")
    remaining = [row for row in json.loads(manifest)["reports"] if not row["exactPaths"] and row["sha256"] != RECORD_0647]
    if len(remaining) != 35:
        raise ValueError("Unexpected residual count")
    targets = {}
    for row in remaining:
        targets.setdefault(row["bytes"], {})[row["sha256"]] = row["ordinal"]

    repo = json.loads(api(f"repos/{REPO}"))
    if repo["private"]:
        raise ValueError("Unexpected repository visibility")
    base = json.loads(api(f"repos/{REPO}/branches/{repo['default_branch']}"))["commit"]["sha"]
    trees = {}
    archives = {}
    for commit in sorted({HEAD, base}):
        listing = json.loads(api(f"repos/{REPO}/git/trees/{commit}?recursive=1"))
        if listing["truncated"]:
            raise ValueError("Partial Git tree")
        hits = [row for row in listing["tree"] if row["type"] == "blob" and row["path"].casefold().endswith(STRUCTURES)]
        trees[commit] = len(hits)
        for item in hits:
            archives.setdefault(item["sha"], item)

    def inspect_git(item):
        payload = json.loads(api(f"repos/{REPO}/git/blobs/{item['sha']}"))
        raw = base64.b64decode(payload["content"])
        oid = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        if len(raw) != item["size"] or oid != item["sha"]:
            raise ValueError("Public Git blob download differs")
        inspector = Inspector(targets)
        inspector.container(BytesIO(raw), item["path"])
        return {"path": item["path"], "gitBlob": oid, "archiveSha256": sha256(raw).hexdigest(), **inspector.report()}

    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = pool.submit(artifact_summary)
        git_results = list(pool.map(inspect_git, archives.values()))
        scope, artifacts = pending.result()

    action_results = []
    with TemporaryDirectory(prefix="bkl046-github-recovery-") as work:
        for identifier, meta in artifacts.items():
            path = Path(work) / f"{identifier}.zip"
            with path.open("xb") as file:
                subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{identifier}/zip"],
                               check=True, stdout=file, stderr=subprocess.PIPE, timeout=160)
            with path.open("rb") as file:
                digest = file_digest(file, "sha256").hexdigest()
            if path.stat().st_size != meta["size_in_bytes"] or "sha256:"+digest != meta["digest"]:
                raise ValueError("Workflow artifact download differs")
            inspector = Inspector(targets)
            with path.open("rb") as stream:
                inspector.container(stream, f"{meta['name']}-{identifier}.zip")
            action_results.append({"artifactId": identifier, "archiveSha256": digest, **inspector.report()})
    result = {
        "schema": "BKL046_GITHUB_ARCHIVE_CARRIER_RECOVERY_V1",
        "inventorySha256": INVENTORY_PIN,
        "candidateOriginals": len(remaining),
        "treeArchiveCounts": trees,
        "gitArchives": git_results,
        "actionsInventory": scope,
        "actionsArchives": action_results,
        "exactOrdinalsRecovered": sorted({match["ordinal"] for carrier in (git_results+action_results)
                                          for match in carrier["matches"]}),
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
