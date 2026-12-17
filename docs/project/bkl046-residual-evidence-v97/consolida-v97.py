from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile,ZIP_DEFLATED
import json,sys

REPO="maininimassimo-bit/digital-stargate-manual"
COVERAGE=dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,scientificAxesOpen=25,
              scientificFamiliesOpen=7,scientificClosures=0)
HEAD="792ec2b16b9af18dd60b0a4c5330f84d8154362b"
PRIOR_LEDGER="c26bacdb89f869b4e6a09f1a5bb0ddc72a274dd75cde96c9d27ace059c9926cb"
PRIOR_KNOWLEDGE="906787933ab75c2c7670cff092a1ad0075832cb51359b9b466b5a6d489fcffbe"
LOCATOR="a4a9a6e50e67dde0a38251685e08a3bdd04aaa6ad5a07e45eac82cb222adb7dc"
VERSION="65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d"
SOURCES={
    "historicalFlat": ("4a9855733bed771f60630bda9d5753962dd02ed1","bkl046-wfc3-grw70-historical-flat-replacement-v1/riscontro.json","GRW70-riflat-v1"),
    "pairedProducts": ("339d9b3720ff365dc6243da318579e87dc1d6ddc","bkl046-wfc3-grw70-flt-flc-paired-v1/riscontro.json","GRW70-CTE-paired-v1"),
    "growthGRW70": ("ce5c041f9c6d9d3f9940678f715790420e81ebab","bkl046-wfc3-grw70-aperture-growth-v1/riscontro.json","GRW70-aperture-growth-v1"),
    "growthUVIS1": (HEAD,"bkl046-wfc3-gd153-aperture-growth-v1/riscontro.json","GD153-aperture-growth-v1"),
}
ANCHORS={
    "baseline1171": (HEAD,"BKL-046-KNOWLEDGE-DELIVERY-v1.171.json",LOCATOR),
    "ledgerV96": ("251ccf503dd8488e326dfe992ea29534947f8540","bkl046-residual-evidence-v96/rendiconto-v96.json",PRIOR_LEDGER),
    "knowledgeV96": ("251ccf503dd8488e326dfe992ea29534947f8540","bkl046-residual-evidence-v96/conoscenza-v96.json",PRIOR_KNOWLEDGE),
}
def sha(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

def put(path,raw):
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)

def acquire(key,oid,path,capture,offline):
    leaf=capture/(key+".json")
    if leaf.exists() and offline:
        record=json.loads(leaf.read_bytes())
    elif offline:
        raise FileNotFoundError(leaf)
    else:
        meta=json.loads(check_output(["gh","api",f"repos/{REPO}/contents/docs/project/{path}?ref={oid}"]))
        if meta["path"]!="docs/project/"+path:
            raise ValueError("Git path differs")
        blob=meta if meta.get("encoding")=="base64" else json.loads(check_output(
            ["gh","api",f"repos/{REPO}/git/blobs/{meta['sha']}"]))
        record=dict(commit=oid,path=path,gitBlob=meta["sha"],content=blob["content"].replace("\n",""))
        put(leaf,encode(record))
    if (record["commit"],record["path"])!=(oid,path):
        raise ValueError(f"Captured path differs: {key}")
    raw=b64decode(record["content"],validate=True)
    blob_id=sha1(f"blob {len(raw)}\0".encode()+raw,usedforsecurity=False).hexdigest()
    if blob_id!=record["gitBlob"]:
        raise ValueError(f"Git blob digest differs: {key}")
    return raw,dict(commit=oid,path="docs/project/"+path,sha256=sha(raw),gitBlob=blob_id)

def archive_source(volume,mirror,key,source,raw):
    leaf="BKL046-WFC3-"+source
    archive=leaf+".zip"
    root=volume/leaf
    member=SOURCES[key][1].split("/")[-1]
    local=root/archive
    remote=mirror/("DSG-Shared-"+leaf)/archive
    content=local.read_bytes()
    notice=json.loads((root/"custodia.json").read_bytes())
    if notice["sha256"]!=sha(content) or content!=remote.read_bytes():
        raise ValueError(f"Custody differs: {key}")
    with ZipFile(local) as z:
        if z.namelist().count(member)!=1 or z.read(member)!=raw:
            raise ValueError(f"Local report differs from GitHub: {key}")
    return sha(content)

def main():
    root,volume,h=map(Path,sys.argv[1:4])
    flag=sys.argv[4]
    if flag not in ("online","offline"):
        raise ValueError("Mode must be online or offline")
    capture=root/"git"
    capture.mkdir(exist_ok=True)
    jobs={**ANCHORS,**SOURCES}
    with ThreadPoolExecutor(max_workers=4) as pool:
        captures=dict(zip(jobs,pool.map(lambda row:acquire(row[0],*row[1][:2],capture,flag=="offline"),jobs.items()),strict=True))
    for k,(_,_,pin) in ANCHORS.items():
        if sha(captures[k][0])!=pin:
            raise ValueError(f"Historical anchor differs: {k}")
    locator=json.loads(captures["baseline1171"][0])
    if locator["version"]!="1.171" or locator["knowledge"]["sha256"]!=VERSION or locator["knowledge"]["bytes"]!=3030957683:
        raise ValueError("Published locator identifies another baseline")
    source_pins={}
    docs={}
    for key,(_,_,label) in SOURCES.items():
        raw,info=captures[key]
        docs[key]=json.loads(raw)
        source_pins[key]=dict(info,archiveSha256=archive_source(volume,h,key,label,raw))
        if docs[key].get("scientificClosures")!=0:
            raise ValueError(f"Prior closure state differs: {key}")
    past=json.loads(captures["ledgerV96"][0])
    if past["coverage"]!=COVERAGE or len(past["axes"])!=25 or len(past["ownerCriteria"])!=19:
        raise ValueError("Residual coverage changed")
    if not all(a["open"] for a in past["axes"]) or not all(
            a["status"]=="NOT_YET_SATISFIED" for a in past["ownerCriteria"]):
        raise ValueError("Historical closure state changed")
    if past["knowledgeSha256"]!=PRIOR_KNOWLEDGE or past["finalKnowledgeAccepted"] or past["completeGithubTransferVerified"]:
        raise ValueError("Historical knowledge or delivery state differs")

    flat=docs["historicalFlat"]["summary"]
    products=docs["pairedProducts"]
    growth=docs["growthGRW70"]["summary"]
    matched=docs["growthUVIS1"]["summary"]
    if flat["pairs"]!=products["summary"]["pairs"] or growth["comparisons"]*2!=flat["pairs"]:
        raise ValueError("Pair coverage differs")
    flat_keys={(r["chip"],tuple(r["visits"]),r["color"],r["radiusPx"]) for r in docs["historicalFlat"]["pairs"]}
    product_keys={(r["chip"],tuple(r["visits"]),r["color"],r["radiusPx"]) for r in products["pairs"]}
    growth_keys={(r["chip"],tuple(r["visits"]),r["color"],radius)
                 for r in docs["growthGRW70"]["comparisons"] for radius in (5,10)}
    if len(flat_keys)!=96 or flat_keys!=product_keys or flat_keys!=growth_keys:
        raise ValueError("Exact pair identities differ")
    uvis1=[r for r in docs["growthGRW70"]["comparisons"] if r["chip"]==1]
    if uvis1!=docs["growthUVIS1"]["grwChip1"] or matched["grwVisitPairs"]!=1 or len(matched["gdPhysicalVisits"])!=2:
        raise ValueError("Matched detector evidence differs")
    previous=json.loads(captures["knowledgeV96"][0])
    if previous["baseDeliverySha256"]!=VERSION or previous["scientificClosures"]!=0:
        raise ValueError("Knowledge lineage differs")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V97",baseVersion="1.171",baseDeliverySha256=VERSION,
                   baseLocatorSha256=LOCATOR,parentSha256=PRIOR_KNOWLEDGE,scientificClosures=0,
                   finalKnowledgeAccepted=False,sourcePins=source_pins,
                   findings=dict(historicalFlat=flat,pairedProducts=products["summary"],
                                 growthGRW70=growth,growthUVIS1=matched),
                   remaining="Independent UVIS1 visit pairs, full scientific validation, native authorization and admission, and full corpus transfer.")
    kn=encode(knowledge)
    ledger=dict(past,schema="BKL046_RESIDUAL_EVIDENCE_V97_ADDENDUM",previousLedgerSha256=PRIOR_LEDGER,
                knowledgeSha256=sha(kn),axes=[dict(row,additionalEvidenceV97=list(source_pins)
                    if row["id"]=="FILTER_COLOR/2" else []) for row in past["axes"]],
                ownerCriteria=[dict(row,additionalEvidenceV97=["knowledgeAddendumV97"] if row["id"] in (
                    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03","OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04") else [])
                    for row in past["ownerCriteria"]],
                additionalSourcePinsV97=source_pins,anchoredSourcesV97={k:captures[k][1] for k in ANCHORS})
    if sum(bool(row["additionalEvidenceV97"]) for row in ledger["axes"])!=1:
        raise ValueError("Missing unique FILTER_COLOR/2 axis")
    put(root/"conoscenza-v97.json",kn)
    put(root/"rendiconto-v97.json",encode(ledger))
    entries={n:(root/n).read_bytes() for n in ("README.md","consolida-v97.py","conoscenza-v97.json","rendiconto-v97.json")}
    entries.update({p.relative_to(root).as_posix():p.read_bytes() for p in sorted(capture.glob("*.json"))})
    archive=root/"BKL046-rendiconto-v97.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as z:
            for n,data in entries.items():
                z.writestr(n,data)
    raw=archive.read_bytes()
    mirror=h/"DSG-Shared-BKL046-rendiconto-v97"
    mirror.mkdir(exist_ok=True)
    put(mirror/archive.name,raw)
    for path in (archive,mirror/archive.name):
        with ZipFile(path) as z:
            if z.namelist()!=list(entries) or any(z.read(n)!=data for n,data in entries.items()):
                raise ValueError(f"Replayed archive members differ: {path}")
    put(root/"custodia.json",encode(dict(archive=archive.name,sha256=sha(raw),verifiedCopies=2,
                                         members={n:sha(b) for n,b in entries.items()})))
    print(json.dumps(dict(mode=flag,closureScope=COVERAGE,verifiedSources=len(source_pins),archiveSha256=sha(raw)),sort_keys=True),flush=True)
if __name__=="__main__":
    main()

