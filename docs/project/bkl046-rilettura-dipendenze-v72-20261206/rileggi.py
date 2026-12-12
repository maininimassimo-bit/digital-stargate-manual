"""Verify the latest public knowledge roots and every declared dependency anonymously."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError,URLError
from urllib.parse import quote
from urllib.request import build_opener,ProxyHandler,Request

REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="9ac7c29af112b1b4b3e98b93c244a5cc8c6a98d6"
ROOTS={
    "docs/dsg-conoscenza-bkl046-bkl051-v72-20261206/conoscenza.json":
        "9a506e959e366aa362666bf615eaa584af521157b3fd7fbd5d79ce9ee1480cba",
    "docs/project/bkl046-matrice-chiusura-riscontri-v33-20261206/matrice.json":
        "c407c3e37bdab012f0c6ef0232077ef3b86ac3019f5efb00b07a904ad60fc119",
}
PREVIOUS_RECEIPT_AT="bc10794bd93811a7de645f1b9967619c11f18495"
PREVIOUS_RECEIPT_PATH="docs/project/bkl046-rilettura-dipendenze-v69-v71-20261206/riscontro.json"
PREVIOUS_RECEIPT_SHA="195b4b4510f5da14c1a566a40c3ed5af145477de16a4a713f76620ef804e004f"
FIELDS=("path","gitBlob","sha256","length")


def fetch(commit,path):
    if not re.fullmatch(r"[a-f0-9]{40}",commit) or "\\" in path or any(
            t in ("",".","..") for t in path.split("/")):
        raise ValueError(f"{commit}:{path}")
    query=Request(f"https://raw.githubusercontent.com/{REPO}/{commit}/{quote(path,safe='/')}",
                  headers={"User-Agent":"DigitalStarGate-knowledge-public-readback"})
    for delay in (0,1,2):
        time.sleep(delay)
        try:
            with build_opener(ProxyHandler({})).open(query,timeout=16) as res:
                raw=res.read(16_777_217)
            if len(raw)>16_777_216:
                raise ValueError("Exceeded public document bound")
            return raw
        except HTTPError as exc:
            last=exc
            if exc.code in (403,404):
                break
        except (URLError,TimeoutError) as exc:
            last=exc
    raise last


def record(path,raw):
    return dict(path=path,gitBlob=sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
                sha256=sha256(raw).hexdigest(),length=len(raw))


def pins(value):
    if isinstance(value,dict):
        if all(key in value for key in FIELDS):
            yield tuple(value[key] for key in FIELDS)
        for child in value.values():
            yield from pins(child)
    elif isinstance(value,list):
        for child in value:
            yield from pins(child)


def main(out):
    out.mkdir()
    cache=out/"blobs"
    cache.mkdir()
    known_raw=fetch(PREVIOUS_RECEIPT_AT,PREVIOUS_RECEIPT_PATH)
    assert sha256(known_raw).hexdigest()==PREVIOUS_RECEIPT_SHA
    prior=json.loads(known_raw)
    lookup={tuple(r[key] for key in FIELDS):r["pathVerifiedAt"] for r in prior["declaredDependencies"]}
    assert len(lookup)==173
    roots,refs,anchors=[],set(),{}
    for path,digest in ROOTS.items():
        raw=fetch(HEAD,path)
        assert sha256(raw).hexdigest()==digest
        roots.append(record(path,raw))
        parsed=json.loads(raw)
        for key in pins(parsed):
            refs.add(key)
            anchor=parsed.get("inputHeadCommit",parsed.get("githubReadBackTip"))
            if anchor:
                anchors.setdefault(key,set()).add(anchor)
    assert tuple(roots[1][k] for k in FIELDS) in refs

    def verify(key):
        path,git_blob,digest,size=key
        locations=[HEAD,*sorted(anchors.get(key,()))]
        if key in lookup:
            locations.append(lookup[key])
        for commit in dict.fromkeys(locations):
            try:
                raw=fetch(commit,path)
            except HTTPError as exc:
                if exc.code==404:
                    continue
                raise
            actual=record(path,raw)
            if tuple(actual[k] for k in FIELDS)==key:
                return dict(actual,pathVerifiedAt=commit),raw
        raise ValueError(f"No exact public copy for {path}")

    entries=[]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for entry,payload in pool.map(verify,sorted(refs)):
            entries.append(entry)
            target=cache/entry["gitBlob"]
            if not target.exists():
                with target.open("xb") as file:
                    file.write(payload)
            assert target.read_bytes()==payload
    assert len(entries)==len(refs)
    result=dict(schema="BKL046_PUBLIC_KNOWLEDGE_V72_ANONYMOUS_READBACK_V1",snapshotCommit=HEAD,
                previouslyVerifiedDependencyReceiptSha256=PREVIOUS_RECEIPT_SHA,roots=roots,
                dependencies=len(entries),exactVerified=len(entries),
                publicSnapshotMatches=sum(r["pathVerifiedAt"]==HEAD for r in entries),
                newlyDeclaredPinsComparedToPreviousAudit=len(refs-lookup.keys()),
                dependencyBytes=sum(r["length"] for r in entries),
                scientificClosureClaimed=False,privateOriginalsQualified=False,declaredDependencies=entries)
    with (out/"riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("roots","declaredDependencies")}))


if __name__=="__main__":
    main(Path(sys.argv[1]))
