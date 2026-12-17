from collections import Counter, defaultdict
from gzip import GzipFile
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from zipfile import BadZipFile, ZipFile

here = Path(__file__).parent
root = here.parent
bare = sys.argv[1]
pins = {
    "refs.txt": "b053492ad15b518a51d41e2c0716c35ba87b9b6ee54c1cb9d655d5de5f389519",
    "metadati.txt": "b136434f95a5ceb5b4915ed272464a8a7455d79a55e77aa64a162f4f529e9036",
    "release.json": "57a06667c089650f51950ca7ec06ad06c81edc2732751710857e8081426d07be",
    "bundle": "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60",
}
limit = 96*1024**2
bundle = (root / "DSG-Shared-BKL046-v1146-report-bytes-0de09c8607a6"
          / "BKL046-v1146-report-source-bytes.zip")


def read(name):
    raw = (here / name).read_bytes()
    if sha256(raw).hexdigest() != pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def unique_pairs(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON keys")
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs)


def signature(value):
    if isinstance(value, dict):
        return ("object", frozenset(value))
    if isinstance(value, list):
        return ("array", len(value))
    return ("scalar", type(value).__name__)


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                             allow_nan=False).encode()).hexdigest()


with bundle.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != pins["bundle"]:
        raise ValueError("Historical bundle differs")
index = defaultdict(lambda: defaultdict(list))
with ZipFile(bundle) as archive:
    manifest = json.loads(archive.read("manifest.json"))
    objects = manifest["objects"]
    if len(objects) != 708:
        raise ValueError("Historical inventory differs")
    for sha, length in sorted(objects.items()):
        raw = archive.read(f"objects/{sha}.json")
        if len(raw) != length or sha256(raw).hexdigest() != sha:
            raise ValueError("Historical bytes differ")
        loaded = decode(raw)
        index[signature(loaded)][canonical(loaded)].append(sha)
        del loaded, raw

refs = dict(row.rsplit(" ", 1)[::-1] for row in read("refs.txt").decode().splitlines())
expected_refs = subprocess.check_output(["git", "--git-dir", bare, "for-each-ref",
                                        "--format=%(objectname) %(refname)"]).decode().splitlines()
if expected_refs != [f"{oid} {ref}" for ref, oid in refs.items()]:
    raise ValueError("Local repository no longer matches pinned snapshot")
meta = [row.split(" ") for row in read("metadati.txt").decode().splitlines()]
blobs = sorted((oid, int(size)) for oid, kind, size in meta if kind == "blob")
if len(set(oid for oid, _ in blobs)) != len(blobs) or max(size for _, size in blobs) > limit:
    raise ValueError("Invalid reachable blob inventory")

counts = Counter()
matches = []
limitations = []


def inspect_json(value, where):
    stack = [(value, True)]
    while stack:
        node, root_node = stack.pop()
        keys = index.get(signature(node))
        if keys is not None:
            try:
                digest = canonical(node)
            except ValueError:
                counts["nonFiniteCandidateNodes"] += 1
            else:
                for sha in keys.get(digest, []):
                    matches.append({"historicalSha256": sha, "blob": where[0],
                                    "archiveMemberDepth": where[1], "jsonRoot": root_node})
        if isinstance(node, dict):
            stack.extend((v, False) for v in node.values() if isinstance(v, (dict, list)))
        elif isinstance(node, list):
            stack.extend((v, False) for v in node if isinstance(v, (dict, list)))


def scan(raw, oid, depth=0):
    parsed = raw.lstrip()
    if parsed.startswith(b"version https://git-lfs.github.com/spec/v1"):
        counts["lfsPointers"] += 1
        return
    archive_format = ("zip" if raw.startswith((b"PK\x03\x04", b"PK\x05\x06")) else
                      "gzip" if raw.startswith(b"\x1f\x8b") else
                      "tar" if raw[257:262] == b"ustar" else None)
    if archive_format:
        counts[archive_format] += 1
        if depth >= 2:
            limitations.append({"blob": oid, "cause": "archive nesting limit"})
            return
        try:
            if archive_format == "gzip":
                with GzipFile(fileobj=BytesIO(raw), mode="rb") as container:
                    child = container.read(limit+1)
                if len(child) > limit:
                    limitations.append({"blob": oid, "cause": "decompressed size limit"})
                else:
                    scan(child, oid, depth+1)
            elif archive_format == "zip":
                with ZipFile(BytesIO(raw)) as archive:
                    children = [m for m in archive.infolist() if not m.is_dir()]
                    if sum(m.file_size for m in children) > limit:
                        limitations.append({"blob": oid, "cause": "ZIP expanded size limit"})
                    else:
                        for member in children:
                            scan(archive.read(member), oid, depth+1)
            else:
                with tarfile.open(fileobj=BytesIO(raw), mode="r:") as archive:
                    for member in archive:
                        if not member.isfile():
                            continue
                        with archive.extractfile(member) as stream:
                            scan(stream.read(limit+1), oid, depth+1)
        except (OSError, EOFError, RuntimeError, BadZipFile, tarfile.TarError, ValueError):
            limitations.append({"blob": oid, "cause": "container unreadable"})
        return
    if not parsed.startswith((b"{", b"[", b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff", b"\x00")):
        return
    try:
        value = decode(raw)
    except (UnicodeError, ValueError, RecursionError):
        counts["nonJsonOrInvalidCandidate"] += 1
        return
    counts["jsonDocuments" if depth == 0 else "jsonDocumentsInContainers"] += 1
    inspect_json(value, (oid, depth))


with subprocess.Popen(["git", "--git-dir", bare, "cat-file", "--batch"],
                      stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
    for oid, size in blobs:
        git.stdin.write((oid + "\n").encode())
        git.stdin.flush()
        head = git.stdout.readline().decode().strip()
        if head != f"{oid} blob {size}":
            raise ValueError("Git blob metadata differs")
        raw = git.stdout.read(size)
        if len(raw) != size or git.stdout.read(1) != b"\n":
            raise ValueError("Truncated Git blob")
        scan(raw, oid)
    git.stdin.close()
    if git.wait():
        raise ValueError("Git byte stream failed")

releases = json.loads(read("release.json"))
print(json.dumps({
    "schema": "BKL046_V1146_STRUCTURAL_JSON_GIT_HISTORY_V1",
    "repo": "maininimassimo-bit/digital-stargate-manual", "pins": pins,
    "historicalReports": len(objects), "snapshotRefs": len(refs),
    "blobsInspected": len(blobs), "blobBytes": sum(size for _, size in blobs),
    "scanCounts": counts, "candidateMatches": matches, "boundedContainerLimitations": limitations,
    "publishedReleases": len([r for r in releases if not r["draft"]]),
    "registeredReleaseAssets": sum(len(r["assets"]) for r in releases if not r["draft"]),
    "redistributionRightsEstablished": False, "completeGitHubTransfer": False, "scientificClosures": 0,
}, indent=2, sort_keys=True, allow_nan=False))
