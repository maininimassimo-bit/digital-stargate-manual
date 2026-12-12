"""Read-only inventory of literal includes for the seven v602 script deltas."""
from collections import Counter
import csv
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import posixpath
import sys

install, scope_path, index_path = map(Path, sys.argv[1:])
def read(path, pin=None):
    raw=path.read_bytes()
    if pin is not None and sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

release_pin="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
with (install/"bin"/"PixInsight.exe").open("rb") as stream:
    if file_digest(stream,"sha256").hexdigest()!=release_pin:
        raise ValueError("Installed binary differs")
scope=json.loads(read(scope_path,"903a27f3cf09d29c9d4a922a2aa84ff71ba29dd54c89a8bc9b87fd5e58fd58d8"))
index=read(index_path,"478eccbf12be2e50ef457d526f5b857c69205c710c7ec1b9b2d4d2dbc5ee1f45")
known={item["requirement"].removeprefix("script_file:")
       for item in csv.DictReader(io.StringIO(index.decode("utf-8-sig"),newline=""))}
if len(known)!=368:
    raise ValueError("Expected 368 v600 script requirements")
starts=scope["unindexedEntrypoints"]
if len(starts)!=7:
    raise ValueError("Unindexed entry-point set differs")
nodes={}
literal=re.compile(r'^\s*#\s*include\s*(?:<([^>]+)>|"([^"]+)")',re.ASCII)
pragma=re.compile(r'^\s*#\s*include\b',re.ASCII)
version=re.compile(r'(?m)^\s*#\s*define\s+VERSION\s+"([^"]+)"')
src_re=re.compile(r"^[A-Za-z0-9._+/-]+$")

def crawl(rel):
    if rel in nodes:
        return
    body=read(install/rel)
    lines=body.decode("utf-8-sig").splitlines()
    info=dict(sha256=sha256(body).hexdigest(), bytes=len(body), includes=[], nonliteralIncludeLines=[])
    nodes[rel]=info
    for i,line in enumerate(lines,1):
        m=literal.match(line)
        if m is None:
            if pragma.match(line):
                info["nonliteralIncludeLines"].append(i)
            continue
        token=m[1] or m[2]
        if not src_re.fullmatch(token):
            raise ValueError(f"Unsafe include path in {rel}:{i}")
        file=PurePosixPath(token)
        if file.is_absolute():
            raise ValueError(f"Unexpected include path in {rel}:{i}")
        candidate=(PurePosixPath("include") if m[1] else PurePosixPath(rel).parent) / file
        target=posixpath.normpath(candidate.as_posix())
        if not (target.startswith(("src/scripts/","include/")) and (install/target).resolve().is_relative_to(install.resolve())):
            raise ValueError(f"Include outside installed script/include trees: {rel}:{i}")
        found=(install/target).is_file()
        info["includes"].append(dict(line=i,target=target,exists=found,kind="includeRoot" if m[1] else "local"))
        if found:
            crawl(target)

def closure(rel):
    seen=set()
    todo=[rel]
    while todo:
        path=todo.pop()
        if path not in seen:
            seen.add(path)
            todo.extend(row["target"] for row in nodes[path]["includes"] if row["exists"])
    return seen

entries=[]
for item in starts:
    rel=item["path"]
    raw=read(install/rel,item["sha256"])
    if rel in known:
        raise ValueError("v602 delta overlaps the frozen v600 index")
    crawl(rel)
    members=closure(rel)
    ver=version.search(raw.decode("utf-8-sig"))
    entries.append(dict(path=rel, version=ver[1] if ver else None,
                        reachableFiles=len(members),
                        newScriptTreeFiles=sum(m.startswith("src/scripts/") and m not in known for m in members),
                        v600IndexedScriptsInClosure=sum(m in known for m in members),
                        includesLibraryFiles=sum(m.startswith("include/") for m in members)))
unresolved=[dict(source=name,**edge) for name,info in nodes.items() for edge in info["includes"] if not edge["exists"]]
types=Counter("installedIncludeTree" if name.startswith("include/") else
              "alreadyIndexedScript" if name in known else "notIndexedScriptTreeMember" for name in nodes)
print(json.dumps(dict(schema="BKL046_V602_INSTALLED_SCRIPT_LITERAL_INCLUDE_V1",
                      installedBinarySha256=release_pin,v600IndexedScripts=len(known),
                      entries=entries,uniqueFiles=len(nodes),types=types, unresolvedLiteralIncludes=unresolved,
                      nonliteralIncludeCount=sum(len(info["nonliteralIncludeLines"]) for info in nodes.values()),
                      nodes=dict(sorted(nodes.items())), sourceExecuted=False,
                      productionRequirementIndexChanged=False,nativeExecutions=0,scientificClosures=0),
                 indent=2, allow_nan=False))