"""Reproduce the public readback using anonymous raw GitHub downloads in an empty directory."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import build_opener, ProxyHandler, Request

REPO = "maininimassimo-bit/digital-stargate-manual"
RECEIPT_COMMIT = "17ee7533ce46497a2376c89f1e88f48f6abb2344"
RECEIPT_PATH = "docs/project/bkl046-rilettura-dipendenze-v59-v68-20261206/riscontro.json"
RECEIPT_SHA256 = "39a99cb3eab3aeb20a2cb8fe7849f4fd270912b0f80472524335e85b16ee79bd"
FIELDS = ("path", "gitBlob", "sha256", "length")


def download(commit, path):
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts) or "\\" in path:
        raise ValueError(path)
    url = f"https://raw.githubusercontent.com/{REPO}/{commit}/{quote(path, safe='/')}"
    request = Request(url, headers={"User-Agent": "DigitalStarGate-public-readback"})
    for delay in (0, 1, 3):
        time.sleep(delay)
        try:
            with build_opener(ProxyHandler({})).open(request, timeout=20) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError) as error:
            last_error = error
    raise last_error


def pin(entry):
    return tuple(entry[field] for field in FIELDS)


def pins(document):
    if isinstance(document, dict):
        if all(field in document for field in FIELDS):
            yield pin(document)
        for value in document.values():
            yield from pins(value)
    elif isinstance(document, list):
        for value in document:
            yield from pins(value)


def reread(commit, entry):
    path, blob, digest, length = pin(entry)
    raw = download(commit, path)
    actual_blob = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if (actual_blob, sha256(raw).hexdigest(), len(raw)) != (blob, digest, length):
        raise ValueError(f"Pin differs for {commit}:{path}")
    return raw


def main(directory):
    directory.mkdir()
    raw = download(RECEIPT_COMMIT, RECEIPT_PATH)
    if sha256(raw).hexdigest() != RECEIPT_SHA256:
        raise ValueError("Published receipt SHA-256 differs")
    receipt = json.loads(raw)
    root_commit = receipt["snapshotCommit"]
    discovered = set()
    for entry in receipt["roots"]:
        discovered.update(pins(json.loads(reread(root_commit, entry))))

    recorded = {pin(entry) for entry in receipt["declaredDependencies"]}
    if discovered != recorded or len(recorded) != 167 or len(receipt["roots"]) != 18:
        raise ValueError("Independently discovered dependencies differ")

    def verify(entry):
        return len(reread(entry["pathVerifiedAt"], entry))

    with ThreadPoolExecutor(max_workers=8) as pool:
        sizes = list(pool.map(verify, receipt["declaredDependencies"]))
    result = {
        "schema": "BKL046_PUBLIC_KNOWLEDGE_ANONYMOUS_REPLAY_V1",
        "receiptCommit": RECEIPT_COMMIT,
        "receiptSha256": RECEIPT_SHA256,
        "snapshotCommit": root_commit,
        "rootDocuments": len(receipt["roots"]),
        "independentlyDiscoveredPins": len(discovered),
        "dependenciesVerified": len(sizes),
        "dependencyBytes": sum(sizes),
        "scientificClosureClaimed": False,
    }
    output = json.dumps(result, indent=2) + "\n"
    (directory / "riproduzione.json").write_text(output, encoding="utf-8", newline="\n")
    print(output, end="")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
