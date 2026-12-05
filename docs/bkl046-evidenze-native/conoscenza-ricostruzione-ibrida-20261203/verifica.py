"""Verify the frozen historical knowledge objects from a clean Git object store and the residual archive."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import zipfile

INVENTORY = "d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
ARCHIVE = "55b726972c4072cfc1e4890f0e17c7d6554c5271252693e7d9cb64674bd39490"
MANIFEST = "c9cb97bf2cb576db67dfab10d32792ae367d3f66468ff8e3ea4f3f3e72d1fcb5"
REVISION = "274e36e7516bb35cbb7ef0811463f8ea3a609870"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def read_segment(stream, size, row):
    body = hashlib.sha256()
    blob = hashlib.sha1(f"blob {size}\0".encode("ascii"))
    remaining = size
    while remaining:
        block = stream.read(min(remaining,1024*1024))
        require(block, f"TRUNCATED:{row['ordinal']}")
        body.update(block)
        blob.update(block)
        remaining-=len(block)
    expected = row["bytes"],row["sha256"],row["gitBlob"]
    require((size,body.hexdigest(),blob.hexdigest()) == expected,f"OBJECT_DIFFERS:{row['ordinal']}")


def git_paths(directory):
    raw=sp.check_output(["git","-C",str(directory),"ls-tree","-r","-z",REVISION])
    lookup={}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        meta,path=entry.split(b"\t",1)
        mode,kind,oid=meta.decode("ascii").split()
        if kind=="blob" and mode in ("100644","100755"):
            lookup[path.decode("utf-8")]=oid
    return lookup


def add_remote(store, paths, rows, ledger):
    with sp.Popen(["git","-C",str(store),"cat-file","--batch"],stdin=sp.PIPE,stdout=sp.PIPE) as git:
        try:
            for row in rows:
                oid=row["gitBlob"]
                require(any(paths.get(p)==oid for p in row["exactPaths"]),f"PATH_MISSING:{row['ordinal']}")
                git.stdin.write((oid+"\n").encode("ascii"))
                git.stdin.flush()
                header=git.stdout.readline().decode("ascii").split()
                require(len(header)==3 and header[:2]==[oid,"blob"],f"BLOB_MISSING:{row['ordinal']}")
                read_segment(git.stdout,int(header[2]),row)
                require(git.stdout.read(1)==b"\n","BLOB_FRAME")
                ledger[row["ordinal"]] = (row["sha256"],"github")
        finally:
            git.stdin.close()
        require(git.wait(timeout=10)==0,"GIT_BATCH_EXIT")


def add_residual(archive, rows, ledger):
    require(file_hash(archive)==ARCHIVE,"RESIDUAL_ARCHIVE_DIGEST")
    with zipfile.ZipFile(archive) as package:
        raw = package.read("manifest.json")
        require(hashlib.sha256(raw).hexdigest()==MANIFEST,"RESIDUAL_MANIFEST_DIGEST")
        manifest=json.loads(raw)
        expected = {row["ordinal"]:row for row in manifest["reports"]}
        require(len(expected)==len(rows)==len(manifest["reports"])==36,"RESIDUAL_SCOPE")
        require(manifest["coverageSha256"]==INVENTORY,"RESIDUAL_INVENTORY_LINK")
        members=sorted(["manifest.json",*(entry["member"] for entry in expected.values())])
        require(sorted(package.namelist())==members,"RESIDUAL_MEMBERS")
        for row in rows:
            entry=expected[row["ordinal"]]
            require(entry["member"]==f"objects/{row['sha256']}.json","RESIDUAL_NAME")
            size=package.getinfo(entry["member"]).file_size
            with package.open(entry["member"]) as item:
                read_segment(item,size,row)
                require(item.read(1)==b"","RESIDUAL_FRAME")
            ledger[row["ordinal"]] = (row["sha256"],"local")


def main(store, inventory, archive, output):
    raw=inventory.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==INVENTORY,"INVENTORY_PIN")
    rows=json.loads(raw)["reports"]
    require(sorted(r["ordinal"] for r in rows)==list(range(708)) and
            len({r["gitBlob"] for r in rows})==len({r["sha256"] for r in rows})==708,"INVENTORY_SCOPE")
    remote=[row for row in rows if row["exactPaths"]]
    local=[row for row in rows if not row["exactPaths"]]
    require(len(remote)==672,"REMOTE_ORIGINAL_SCOPE")
    ledger={}
    add_remote(store,git_paths(store),remote,ledger)
    add_residual(archive,local,ledger)
    require(len(ledger)==len(rows),"INCOMPLETE_ORIGINALS")
    index = "".join(f"{i:04d} {digest} {source}\n" for i,(digest,source) in sorted(ledger.items()))
    result={"schema":"BKL046_HISTORICAL_ORIGINALS_HYBRID_READBACK_V1","head":REVISION,
            "inventorySha256":INVENTORY,"localArchiveSha256":ARCHIVE,
            "verifiedOriginalObjects":dict(Counter(source for _,source in ledger.values())),
            "githubVerifiedBytes":sum(row["bytes"] for row in remote),
            "localOnlyVerifiedBytes":sum(row["bytes"] for row in local),
            "orderedReadbackLedgerSha256":hashlib.sha256(index.encode("ascii")).hexdigest(),
            "completeFromGitHubAlone":False,"redistributedLocalOriginals":False,
            "scientificClosures":0}
    with output.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
