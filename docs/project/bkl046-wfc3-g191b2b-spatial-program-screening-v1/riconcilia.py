from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from math import log10
from pathlib import Path
import sys

PINS = {
    "riscontro-precedente.json": "2fe1d00e4f0e8df7bf0b426580541f3f49feafbcd8eb8b8ec38c2b97caa1fddf",
    "riscontro-visite.json": "f471e4385b40b2a67cf477d383210c4bb1c5a3679f8a862d0352adbafe3d715b",
}
SUFFIX_GROUPS = ("0234", "0678", "0abc", "0efg", "0ijk")
BANDS = ("F438W", "F606W", "F814W")


def load(root, name):
    raw = (root/name).read_bytes()
    if name in PINS and sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Changed prior report: {name}")
    return json.loads(raw)


def main():
    root, target = map(Path, sys.argv[1:])
    report = load(root,"riscontro.json")
    plan = load(root,"protocollo.json")
    first = [r for r in load(root,"riscontro-precedente.json")["rows"] if r["target"] == "G191B2B"]
    second = load(root,"riscontro-visite.json")["rows"]
    cohorts = [first,second,report["rows"]]
    visits = [{r["visit"] for r in rows} for rows in cohorts]
    catalog = load(root,"catalogo.json")
    all_visits = {v["visit"] for star in catalog["stars"] if star["target"] == "G191B2B" for v in star["visits"]}
    if set.union(*visits) != all_visits or sum(map(len,visits)) != len(all_visits):
        raise ValueError("Cohorts do not reconstruct the frozen catalog")
    if set(plan["excludedPreviouslyScreenedVisits"]) != visits[0] | visits[1]:
        raise ValueError("Previously screened visits differ")
    by_association = {}
    for r in report["rows"]:
        by_association.setdefault(r["observation"], []).append(r)
    blocks = []
    for visit in sorted(visits[2]):
        for index, suffix in enumerate(SUFFIX_GROUPS,1):
            names = [visit + suffix[0] + c + "0" for c in suffix[1:]]
            rows = {b: by_association[a] for a,b in zip(names,BANDS,strict=True)}
            if any(r["band"] != b for b,rs in rows.items() for r in rs):
                raise ValueError("Unexpected association structure")
            candidates = {b:[r for r in rs if r["state"]=="MEASURED_BOTH_RADII"] for b,rs in rows.items()}
            block = dict(visit=visit, block=index, associations=names, measuredByBand={b:len(rs) for b,rs in candidates.items()},
                         missingFLCAssociations=sum(r["state"]=="NO_PUBLIC_FLC" for rs in rows.values() for r in rs),
                         triplets=[])
            positions = {(r["chip"],tuple(r["dither"])) for rs in candidates.values() for r in rs}
            for chip,dither in sorted(positions):
                picked = {b:[r for r in rs if (r["chip"],tuple(r["dither"])) == (chip,dither)] for b,rs in candidates.items()}
                if any(len(rs)!=1 for rs in picked.values()):
                    continue
                frames = {b:rs[0] for b,rs in picked.items()}
                times = [r["startMjd"] for r in frames.values()]
                span = max(times)-min(times)
                if span>plan["maxTripletSpanDays"]:
                    continue
                growth = {b:2500*log10(r["fluxCalibratedRadii"]["10"]/r["fluxCalibratedRadii"]["5"]) for b,r in frames.items()}
                block["triplets"].append(dict(chip=chip,dither=dither,spanDays=span,files=[r["file"] for r in frames.values()],
                                              annulusColorMmag={f"{a}-{b}":growth[a]-growth[b] for a,b in combinations(BANDS,2)}))
            blocks.append(block)
    capture = load(root,"acquisizione.json")
    selected = {r["obs_id"]:r["filters"] for visit in plan["selected"] for r in visit["rows"]}
    flts = set()
    counts = Counter()
    for row in capture["records"]:
        obs = row["observation"]
        raw = (root/"source"/f"{obs}-products.json").read_bytes()
        if sha256(raw).hexdigest()!=row["productsSha256"]:
            raise ValueError(f"Changed service response: {obs}")
        products = json.loads(raw)
        if products["status"]!="COMPLETE":
            raise ValueError(f"Incomplete service response: {obs}")
        current = [p for p in products["data"] if p["project"]=="CALWF3" and p["dataRights"]=="PUBLIC"
                   and p["productType"]=="SCIENCE" and p["filters"]==selected[obs]]
        for kind in ("FLC","FLT"):
            names = {p["productFilename"] for p in current if p["productSubGroupDescription"]==kind}
            counts[f"{kind}Associations"] += bool(names)
            counts[f"{kind}Entries"] += len(names)
            if kind=="FLT":
                flts.update(names)
        if {p["productFilename"] for p in current if p["productSubGroupDescription"]=="FLC"} != {
                p["file"] for p in row["entries"]}:
            raise ValueError(f"FLC selection differs from service response: {obs}")
    if len(selected)!=150 or set(selected)!=set(by_association):
        raise ValueError("Association coverage differs")
    counts["FLTDistinct"] = len(flts)
    diagnostic = load(root,"metadati-flt.json")["files"]
    if len(diagnostic)!=6 or any(row["file"] not in flts for row in diagnostic):
        raise ValueError("Sampled FLTs are missing from the full response set")
    found = [r for block in blocks for r in block["triplets"]]
    doc = dict(scientificClosures=0,nativeExecutions=0,totalVisits=len(all_visits),
               catalogVisitCounts=list(map(len,visits)),flcCounts=[sum(r["file"] is not None for r in rows) for rows in cohorts],
               spatialBlocks=blocks,spatialBlockCount=len(blocks),spatialTriplets=len(found),
               spatialTripletsUVIS1=sum(r["chip"]==1 for r in found),
               spatialVisitDitherTriplets=sum(r["state"]=="COMPLETE" for r in report["triplets"]),
               spatialOutcomes=dict(Counter(r["state"] for r in report["rows"])),
               productCoverage=dict(counts),fltsSampled=len(diagnostic),
               fltsSampledWithoutCTE=sum(r["header"]["PCTECORR"]=="OMIT" for r in diagnostic),
               rejectedCoreWithSaturationBit=sum(r["state"]=="CORE_DQ" and r.get("coreDqOr",0)&16!=0 for r in report["rows"]))
    with target.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(doc,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in doc.items() if k!="spatialBlocks"},sort_keys=True))


if __name__ == "__main__":
    main()



