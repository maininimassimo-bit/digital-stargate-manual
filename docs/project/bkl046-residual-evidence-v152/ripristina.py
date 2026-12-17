"""Reconstruct the public GitHub inputs in a new directory and run v151."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
from subprocess import check_output
import sys


def api(path):
    return json.loads(check_output(["gh", "api", "repos/" + REPO + "/" + path]))


def acquire(tree, mirror, local_dir, remote_dir, file):
    remote_path = f"docs/project/{remote_dir}/{file}"
    entry = tree[remote_path]
    blob = api("git/blobs/" + entry["sha"])
    assert blob["encoding"] == "base64" and blob["sha"] == entry["sha"]
    raw = base64.b64decode(blob["content"])
    assert len(raw) == entry["size"] == blob["size"]
    object_header = f"blob {len(raw)}\x00".encode()
    assert sha1(object_header + raw).hexdigest() == entry["sha"]
    target = mirror / local_dir / file
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(raw)
    return dict(path=remote_path, localPath=f"{local_dir}/{file}", gitBlob=entry["sha"],
                sha256=sha256(raw).hexdigest(), bytes=len(raw))


def main():
    root, mirror = map(Path, sys.argv[1:])
    manifest = json.loads((root / "protocollo.json").read_bytes())
    mirror.mkdir()
    anchor = manifest["anchor"]
    history = {}
    for oid, parent in manifest["parents"].items():
        commit = api("commits/" + oid)
        assert commit["sha"] == oid and [row["sha"] for row in commit["parents"]] == [parent]
        assert commit["commit"]["verification"]["verified"] is True
        history[oid] = parent
    tree = api(f"git/trees/{anchor}?recursive=1")
    assert not tree["truncated"]
    by_path = {record["path"]: record for record in tree["tree"] if record["type"] == "blob"}
    jobs = [(local, spec["path"], name) for local, spec in manifest["githubFiles"].items()
            for name in spec["files"]]
    with ThreadPoolExecutor(max_workers=5) as pool:
        recovered = list(pool.map(lambda args: acquire(by_path, mirror, *args), jobs))
    last = mirror / manifest["latestFolder"]
    for name, sha in manifest["v151Pins"].items():
        assert sha256((last / name).read_bytes()).hexdigest() == sha
    out = mirror / "replay-v151.json"
    check_output([sys.executable, "-I", "-S", "-B", str(last / "misura.py"), str(last), str(mirror), str(out)])
    assert out.read_bytes() == (last / "riepilogo.json").read_bytes()
    for v in range(149, 152):
        current = mirror / manifest["knowledgeFolders"][str(v)]
        previous = mirror / manifest["knowledgeFolders"][str(v - 1)]
        knowledge = json.loads((current / f"conoscenza-v{v}.json").read_bytes())
        ledger = json.loads((current / f"rendiconto-v{v}.json").read_bytes())
        assert knowledge["parentSha256"] == sha256((previous / f"conoscenza-v{v-1}.json").read_bytes()).hexdigest()
        assert ledger["previousLedgerSha256"] == sha256((previous / f"rendiconto-v{v-1}.json").read_bytes()).hexdigest()
        assert ledger["knowledgeSha256"] == sha256((current / f"conoscenza-v{v}.json").read_bytes()).hexdigest()
        assert knowledge["reportSha256"] == sha256((current / "riepilogo.json").read_bytes()).hexdigest()
    result = dict(anchor=anchor, signedAncestry=history, verifiedGitHubObjects=recovered,
                  knowledgeLinksVerified=3, ledgerLinksVerified=3,
                  reportSha256=sha256(out.read_bytes()).hexdigest(), githubOnlyV151Replay=True,
                  externalV150ReplayQualified=False, restrictedArchiveTransferVerified=False,
                  scientificClosures=0)
    target = mirror / "rilettura-pubblica.json"
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(dict(files=len(recovered), verifiedLinks=6, replaySha256=result["reportSha256"])))


REPO = "maininimassimo-bit/digital-stargate-manual"
if __name__ == "__main__":
    main()
