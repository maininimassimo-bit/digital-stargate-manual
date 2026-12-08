"""Reconstruct the exact scoped Git contents from one archive root without a network."""
from collections import Counter
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path,PurePosixPath
import sys
import zipfile


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def git_hash(kind, data):
    return sha1(f"{kind} {len(data)}\0".encode("ascii")+data).hexdigest()


def tree_id(rows):
    groups={}
    for path,mode,oid in rows:
        key,separator,tail=path.partition("/")
        if separator:
            groups.setdefault(key,[]).append((tail,mode,oid))
        else:
            assert key not in groups
            groups[key]=(mode,oid)
    entries=[]
    for name,value in groups.items():
        name=name.encode("utf-8")
        folder=isinstance(value,list)
        mode,oid=("40000",tree_id(value)) if folder else value
        entries.append((name+(b"/" if folder else b""),mode.encode()+b" "+name+b"\x00"+bytes.fromhex(oid)))
    return git_hash("tree",b"".join(v for _,v in sorted(entries)))


def location(root, path):
    key=PurePosixPath(path)
    if not key.parts or key.is_absolute() or any(p in (".","..") or "\\" in p or ":" in p for p in key.parts):
        raise ValueError(f"UNSAFE_PATH: {path}")
    return root.joinpath(*key.parts)


def main(base,archive_root,restored,result):
    prior=json.loads((base/"riscontro.json").read_bytes())
    extras=json.loads((base/"integrazioni.json").read_bytes())
    restored.mkdir()
    supplements={}
    for entry in extras:
        path=location(archive_root,entry["zip"])
        if digest(path)!=entry["sha256"]:
            raise ValueError(f"ZIP_PIN: {path}")
        with zipfile.ZipFile(path) as source:
            for leaf in source.namelist():
                if leaf.endswith("/"):
                    continue
                data=source.read(leaf)
                key=git_hash("blob",data),len(data)
                supplements.setdefault(key,(entry,leaf,data))

    trees=[]
    resolved=[]
    counters=Counter()
    for package in prior["packages"]:
        node=package["gitDirectory"].rsplit("/",1)[1]
        directory=location(restored,package["gitDirectory"])
        remote=json.loads((base/"git"/(node+".json")).read_bytes())
        if remote["sha"]!=package["gitTree"] or remote["truncated"]:
            raise ValueError(f"GIT_TREE: {node}")
        source=location(archive_root,package["zip"])
        if not package["copiesIdentical"] or digest(source)!=package["hSha256"]:
            raise ValueError(f"ZIP_PIN: {source}")
        modes={item["path"]:item["mode"] for item in remote["tree"] if item["type"]=="blob"}
        rows=[]
        with zipfile.ZipFile(source) as content:
            for file in package["blobs"]:
                key=file["gitBlob"],file["bytes"]
                leaf=file["sourceMember"]
                if leaf:
                    data=content.read(leaf)
                    if sha256(data).hexdigest()!=file["archiveMemberSha256"]:
                        raise ValueError(f"MEMBER_PIN: {leaf}")
                    counters["primaryArchive"]+=1
                else:
                    entry,leaf,data=supplements[key]
                    counters[entry["role"]]+=1
                    resolved.append(dict(path=package["gitDirectory"]+"/"+file["path"],
                                         archive=entry["zip"],member=leaf,gitBlob=key[0]))
                if (git_hash("blob",data),len(data))!=key:
                    raise ValueError(f"GIT_BLOB: {file['path']}")
                output=location(directory,file["path"])
                output.parent.mkdir(parents=True,exist_ok=True)
                with output.open("xb") as stream:
                    stream.write(data)
                rows.append((file["path"],modes[file["path"]],key[0]))
        reconstructed=tree_id(rows)
        if reconstructed!=package["gitTree"]:
            raise ValueError(f"TREE_REBUILD: {node} {reconstructed}")
        trees.append(dict(path=package["gitDirectory"],oid=reconstructed,blobs=len(rows)))
    report=dict(schema="BKL046_M8_MUSE_RECONSTRUCTION_V1",commit=prior["gitCommit"],expectedTrees=len(prior["packages"]),
                verifiedTrees=trees,blobs=sum(counters.values()),fromRole=dict(counters),supplementalFiles=resolved,
                fitsEntriesVerifiedByArchiveAudit=len(prior["fitsMembers"]),wholeMilestoneReconstructed=False)
    assert report["blobs"]==prior["publishedBlobs"]
    with result.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))