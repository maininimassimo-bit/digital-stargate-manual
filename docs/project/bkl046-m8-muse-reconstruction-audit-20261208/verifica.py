"""Audit reconstruction of pinned M8 Git blobs and public FITS from two local archives."""
from collections import defaultdict
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path,PurePosixPath
import sys
import zipfile


def hash_file(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def members(path):
    output={}
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            name=PurePosixPath(info.filename)
            if info.filename in output or name.is_absolute() or ".." in name.parts or "\\" in info.filename:
                raise ValueError(f"ZIP_PATH: {info.filename}")
            git=sha1(f"blob {info.file_size}\0".encode("ascii"))
            strong=sha256()
            count=0
            with archive.open(info) as stream:
                for data in iter(lambda:stream.read(2**20),b""):
                    count+=len(data)
                    git.update(data)
                    strong.update(data)
            if count!=info.file_size:
                raise ValueError(f"ZIP_SIZE: {info.filename}")
            output[info.filename]=dict(bytes=count,sha256=strong.hexdigest(),gitBlob=git.hexdigest())
    return output


def main(base,first,second,output):
    mapping=json.loads((base/"mappa.json").read_bytes())
    git=json.loads((base/"indice-git.json").read_bytes())
    indexed={node["path"]:node for node in git["leaves"]}
    if indexed.keys()!=mapping.keys():
        raise ValueError("GIT_SCOPE")
    packages=[]
    fit_index=[]
    for node,path in sorted(mapping.items()):
        h,k=first/path,second/path
        pack=dict(gitDirectory=f"docs/project/{node}",gitTree=indexed[node]["sha"],zip=path,
                  hPresent=h.is_file(),kPresent=k.is_file())
        if pack["hPresent"]:
            pack["hSha256"]=hash_file(h)
        if pack["kPresent"]:
            pack["kSha256"]=hash_file(k)
        both=pack["hPresent"] and pack["kPresent"] and pack["hSha256"]==pack["kSha256"]
        pack["copiesIdentical"]=both
        product=json.loads((base/"git"/(node+".json")).read_bytes())
        if product["sha"]!=indexed[node]["sha"] or product["truncated"]:
            raise ValueError(f"GIT_TREE: {node}")
        source=h if pack["hPresent"] else k
        archived=members(source) if source.is_file() else {}
        by_git=defaultdict(list)
        for key,value in archived.items():
            by_git[(value["gitBlob"],value["bytes"])].append(key)
            if key.lower().endswith((".fits",".fit",".fz",".fits.gz")):
                fit_index.append(dict(zip=path,entry=key,bothCopiesVerified=both,**value))
        expected=[item for item in product["tree"] if item["type"]=="blob"]
        files=[]
        for item in expected:
            name=item["path"]
            candidates=by_git[(item["sha"],item["size"])]
            match=(name if name in candidates else min(candidates) if candidates else None)
            files.append(dict(path=name,gitBlob=item["sha"],bytes=item["size"],sourceMember=match,
                              archiveMemberSha256=archived[match]["sha256"] if match else None))
        pack["blobs"]=files
        packages.append(pack)
    total=sum(len(p["blobs"]) for p in packages)
    covered=sum(f["sourceMember"] is not None for p in packages for f in p["blobs"])
    result=dict(schema="BKL046_M8_MUSE_RECONSTRUCTION_AUDIT_V1",gitCommit=git["commit"],repository=git["repository"],
                projectTree=git["projectTree"],pairedArchives=len(packages),
                identicalArchivePairs=sum(p["copiesIdentical"] for p in packages),publishedBlobs=total,
                archivedBlobMatches=covered,unmatchedBlobs=total-covered,publishedContentCompleteInBothCopies=(
                    total==covered and all(p["copiesIdentical"] for p in packages)),
                allScientificSourcesClaimed=False,scientificClosures=0,packages=packages,fitsMembers=fit_index)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))