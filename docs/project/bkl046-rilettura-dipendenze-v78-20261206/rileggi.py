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
HEAD="a9b65b1b6e673e5d6316f85a5f9e3cce107142b1"
ROOTS={
    "docs/dsg-conoscenza-bkl046-bkl051-v78-20261206/conoscenza.json":
        "71192b61291c65f7e5ae25e025d89af104576816d0b1fcbb30dbc05c3a4ec48f",
    "docs/project/bkl046-matrice-chiusura-riscontri-v39-20261206/matrice.json":
        "084db9e2f7640cbe9d1f1acd36130e3438f67302cf56eaf52ecdb8bd105f4b51",
}
PREVIOUS_RECEIPT_AT="d19e61a360972d66b21dd2453b9172b8a2697198"
PREVIOUS_RECEIPT_PATH="docs/project/bkl046-rilettura-dipendenze-v77-20261206/riscontro.json"
PREVIOUS_RECEIPT_SHA="a8d17cdb110a89382e6c723f0d4b89e70480bf8835c3180c1dba7c73249f34bd"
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
    assert len(lookup)==218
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
    result=dict(schema="BKL046_PUBLIC_KNOWLEDGE_V78_ANONYMOUS_READBACK_V1",snapshotCommit=HEAD,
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


