"""Locate exact absent BLU06 objects in a read-only Git object database."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def identity(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest(), path.stat().st_size


def main(work, store, output):
    old = work/"BKL051-F06-dipendenze-storiche-disponibilita-20261206"
    baseline = old/"ricostruzione/mappa-locale.json"
    prior = json.loads(baseline.read_bytes())
    needed = {(row["sha256"],row["byteLength"]):row["historicPaths"] for row in prior if not row["stagedFrom"]}
    assert len(needed)==33
    known = set()
    for folder in (old/"ricerca-archivi-mirata/supplemento",old/"supplemento-ricerca-estesa"):
        for path in folder.iterdir():
            if len(path.name)==64 and all(c in "0123456789abcdef" for c in path.name):
                key=identity(path)
                if key not in needed or key in known or key[0]!=path.name:
                    raise ValueError(f"Staged file differs: {path.name}")
                known.add(key)
    needed = {key:value for key,value in needed.items() if key not in known}
    assert len(known)==8 and len(needed)==25 and len(prior)==2749
    sizes = {size for _,size in needed}
    if not output.is_dir() or (output/"cache").exists():
        raise ValueError("Output path is not a fresh project subdirectory")
    cache = output/"cache"
    cache.mkdir()
    git = ["git",f"--git-dir={store}"]
    if subprocess.check_output(git+["rev-parse","--is-bare-repository"],text=True).strip()!="true":
        raise ValueError("Expected the dedicated bare store")
    census = subprocess.check_output(git+["cat-file","--batch-all-objects","--unordered",
                         "--batch-check=%(objectname) %(objecttype) %(objectsize)"],text=True,timeout=120)
    blobs = []
    kinds = Counter()
    for row in census.splitlines():
        oid,kind,size = row.split()
        kinds[kind] += 1
        if kind=="blob" and int(size) in sizes:
            blobs.append((oid,int(size)))
    found = {}
    with subprocess.Popen(git+["cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as reader:
        for oid,size in sorted(blobs):
            reader.stdin.write(oid.encode()+b"\n")
            reader.stdin.flush()
            if reader.stdout.readline().decode().split() != [oid,"blob",str(size)]:
                raise ValueError("Batch metadata differs")
            raw=reader.stdout.read(size)
            if len(raw)!=size or reader.stdout.read(1)!=b"\n":
                raise ValueError("Incomplete batch record")
            git_hash=hashlib.sha1(f"blob {size}\0".encode()+raw).hexdigest()
            if git_hash!=oid:
                raise ValueError("Git hash differs")
            key=(hashlib.sha256(raw).hexdigest(),size)
            if key in needed and key not in found:
                target=cache/key[0]
                with target.open("xb") as file:
                    file.write(raw)
                if identity(target)!=key:
                    raise ValueError("Staged reread differs")
                found[key]=oid
        reader.stdin.close()
        if reader.wait(timeout=30):
            raise ValueError("Git batch failed")
    recovered_aliases=sum(len(needed[key]) for key in found)
    local=[dict(sha256=k[0],length=k[1],historicPaths=needed[k],gitBlob=found.get(k)) for k in sorted(needed)]
    report=dict(schema="BKL051_BLU06_BARE_GIT_EXACT_OBJECT_SEARCH_V1", baselineMapSha256=identity(baseline)[0],
                baselineObjectsVerified=2724, soughtObjects=len(needed), gitObjectCounts=dict(sorted(kinds.items())),
                exactSizeBlobsRead=len(blobs), newExactMatches=len(found),
                stagedObjects=2724+len(found), expectedObjects=2749, remainingObjects=len(needed)-len(found),
                stagedAliases=10968+recovered_aliases, totalAliases=10995,
                nativeReplay=False, gitStoreMutation=False)
    for name,value in (("riscontro.json",report),("mappa-locale.json",local)):
        with (output/name).open("x",encoding="utf-8",newline="\n") as file:
            file.write(json.dumps(value,indent=2,allow_nan=False)+"\n")
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
