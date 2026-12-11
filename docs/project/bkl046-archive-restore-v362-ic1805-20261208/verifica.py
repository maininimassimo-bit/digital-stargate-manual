"""Reconstruct the archived Git blobs and trees for a pinned GitHub range."""
import gzip
from collections import defaultdict
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path,PurePosixPath
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def object_id(kind, raw):
    return sha1(f"{kind} {len(raw)}\0".encode()+raw).hexdigest()


def validate_path(path):
    assert isinstance(path,str) and "\\" not in path and not path.startswith("/")
    assert all(part not in ("",".","..") and ":" not in part for part in path.split("/"))
    return PurePosixPath(path)


def tree_hashes(entries):
    children=defaultdict(list)
    for path in entries:
        leaf=validate_path(path)
        parent="" if str(leaf.parent)=="." else str(leaf.parent)
        children[parent].append(path)
    tree_ids={}

    def encode(parent):
        files=children[parent]
        serialized=[]
        for path in sorted(files,key=lambda k: (PurePosixPath(k).name+
                          ("/" if entries[k]["type"]=="tree" else "")).encode()):
            record=entries[path]
            is_dir=record["type"]=="tree"
            assert record["mode"]==("040000" if is_dir else "100644")
            mode="40000" if is_dir else "100644"
            child=encode(path) if is_dir else record["sha"]
            assert child==record["sha"]
            serialized.append(mode.encode()+b" "+PurePosixPath(path).name.encode()+b"\0"+bytes.fromhex(child))
        ident=object_id("tree",b"".join(serialized))
        tree_ids[parent]=ident
        return ident

    encode("")
    return tree_ids


def audit_folder(root, folder, workspace):
    path=root/folder["zip"]
    with path.open("rb") as stream:
        archive_sha=file_digest(stream,"sha256").hexdigest()
    entries=folder["entries"]
    expected={row["path"]:row for row in entries}
    assert len(entries)==len(expected)
    actual={}
    shapes={}
    with ZipFile(path) as archive:
        members={}
        for item in archive.infolist():
            name=item.filename.rstrip("/")
            validate_path(name)
            assert name.casefold() not in members and not stat.S_ISLNK(item.external_attr>>16)
            members[name.casefold()]=item
        for rel,row in expected.items():
            if row["type"]=="tree":
                actual[rel]=dict(row)
                continue
            assert row["type"]=="blob" and row["mode"]=="100644"
            item=members[rel.casefold()]
            assert item.filename==rel and not item.is_dir() and item.file_size==row["size"]
            data=archive.read(item)
            ident=object_id("blob",data)
            assert ident==row["sha"]
            shapes[rel]=dict(blob=ident,sha256=sha256(data).hexdigest(),bytes=len(data))
            actual[rel]=dict(row,sha=ident)
        for rel in shapes:
            if rel.endswith(".json.gz") and rel[:-3] in shapes:
                report=json.loads(archive.read(rel[:-3]))
                if "detailSha256" in report:
                    assert sha256(gzip.decompress(archive.read(rel))).hexdigest()==report["detailSha256"]
        if folder["name"]=="bkl046-rendiconto-v363":
            with TemporaryDirectory(prefix="v363-proof-",dir=workspace) as temp:
                temp=Path(temp)
                for item in members.values():
                    if item.is_dir():
                        continue
                    target=temp/validate_path(item.filename)
                    target.parent.mkdir(parents=True,exist_ok=True)
                    with target.open("xb") as writer:
                        writer.write(archive.read(item))
                confirm=temp/"rigenerati"
                subprocess.run([sys.executable,"-I","-S","-B",str(temp/"consolida.py"),str(temp),str(confirm)],
                               check=True)
                for item in ("conoscenza-v363.json","rendiconto-v363.json"):
                    assert (confirm/item).read_bytes()==archive.read("finali/"+item)
    reconstructed=tree_hashes(actual)
    assert reconstructed[""]==folder["tree"]
    return dict(name=folder["name"],archive=folder["zip"],archiveSha256=archive_sha,
                gitTree=reconstructed[""],nestedTreeCount=len(reconstructed)-1,members=shapes)


def main(h,k,output):
    local=Path(__file__).parent
    remote=(local/"fonti"/"remoto.json").read_bytes()
    assert sha256(remote).hexdigest()=="8e061ffb1db766fcd4cd80e8853cba158ff4f307359597d0bd50f259174947be"
    contract=json.loads(remote)
    assert contract["schema"]=="BKL046_GITHUB_ARCHIVE_RESTORE_CONTRACT_V1"
    assert len(contract["commits"])==11 and contract["commits"][-1]==contract["head"]
    compare={f["filename"]:f["sha"] for f in contract["compareFiles"] if f["status"]=="added"}
    assert len(compare)==len(contract["compareFiles"])==61
    snapshot=[]
    for root in (h,k):
        folders=[audit_folder(root,folder,local) for folder in contract["folders"]]
        reconstructed={f"docs/project/{folder['name']}/{leaf}":pin["blob"]
                        for folder in folders for leaf,pin in folder["members"].items()}
        assert len(folders)==11 and reconstructed==compare
        snapshot.append(folders)
    assert snapshot[0]==snapshot[1]
    result=dict(schema="BKL046_GITHUB_ARCHIVE_RESTORE_RESULT_V1", baseline=contract["baseline"],
        head=contract["head"],commitCount=len(contract["commits"]),blobCount=len(compare),
        reconstructedTreeCount=sum(1+row["nestedTreeCount"] for row in snapshot[0]),sourceVolumes=["H","K"],
        knowledgeAndLedgerV363ReplayedFromBoth=True,sourceContractSha256=sha256(remote).hexdigest(),
        fullyVerifiedMilestoneTransfer=False,scientificClosures=0,nativeExecutions=0,folders=snapshot[0])
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))