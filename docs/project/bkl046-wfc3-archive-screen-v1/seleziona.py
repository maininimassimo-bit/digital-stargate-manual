from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from hashlib import file_digest
from itertools import product
import json, math, re, sys
from pathlib import Path

BANDS = ("F438W", "F606W", "F814W")
READ = re.compile(r"([0-9]{4})-([0-9]+)\.json")
ROOT = re.compile(r"i[a-z0-9]{8}")
TIME = 0.05
POINTING = 30

def distance(a,b):
    ra1,de1,ra2,de2=map(math.radians,(a["s_ra"],a["s_dec"],b["s_ra"],b["s_dec"]))
    h=math.sin((de1-de2)/2)**2+math.cos(de1)*math.cos(de2)*math.sin((ra1-ra2)/2)**2
    return 7200*math.degrees(math.asin(math.sqrt(min(1,h))))

def latitude(row):
    ra,dec,ap,dp=map(math.radians,(row["s_ra"],row["s_dec"],192.85948,27.12825))
    return math.degrees(math.asin(math.sin(dec)*math.sin(dp)+math.cos(dec)*math.cos(dp)*math.cos(ra-ap)))

def fingerprint(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def read_pages(root):
    groups = defaultdict(lambda: defaultdict(list))
    pages = defaultdict(list)
    programs = Counter()
    all_ids = set()
    counts = Counter()
    for path in sorted(root.glob("*.json")):
        match = READ.fullmatch(path.name)
        if not match:
            continue
        year,page = map(int,match.groups())
        data=json.loads(path.read_bytes())
        if data["status"]!="COMPLETE" or data["paging"]["page"]!=page:
            raise ValueError(f"Invalid snapshot {path.name}")
        paths = (path,path.with_suffix(".request.json"))
        pages[year].append(dict(number=page, declaredPages=data["paging"]["pagesFiltered"],
                                declaredRows=data["paging"]["rowsFiltered"], actualRows=len(data["data"]),
                                fingerprints={p.name:fingerprint(p) for p in paths}))
        for row in data["data"]:
            if row["obsid"] in all_ids:
                counts["repeatedIdAcrossPages"]+=1
                continue
            all_ids.add(row["obsid"])
            counts["catalogRows"]+=1
            if not ROOT.fullmatch(row["obs_id"] or ""):
                continue
            if row["instrument_name"]!="WFC3/UVIS" or row["dataproduct_type"]!="image" or row["dataRights"]!="PUBLIC":
                raise ValueError(f"Catalog selection mismatch: {path.name}")
            if row["filters"] not in BANDS or not row["proposal_id"] or not row["target_name"] or row["project"]!="HST":
                continue
            if any(row[k] is None for k in ("s_ra","s_dec","t_min","t_max","t_exptime")) or row["t_min"]>row["t_max"]:
                counts["missingGeometryOrTime"]+=1
                continue
            counts["exactNativeRows"]+=1
            key=(int(row["proposal_id"]),row["target_name"])
            groups[key][row["filters"]].append(row)
            programs[key[0]]+=1
    for entries in pages.values():
        if (len(entries)!=max(1,entries[0]["declaredPages"]) or
                sum(x["actualRows"] for x in entries)!=entries[0]["declaredRows"]):
            raise ValueError("Snapshot coverage differs")
    return groups, pages, counts, programs

def exact_triplets(by_band):
    # Associations need product expansion. This pass identifies directly indexed exposures.
    direct = {k: sorted((r for r in by_band[k] if not r["obs_id"].endswith("0")),key=lambda r:r["t_min"]) for k in BANDS}
    times = {k: [r["t_min"] for r in direct[k]] for k in BANDS}
    for a in direct[BANDS[0]]:
        t=a["t_min"]
        nearby = [direct[k][bisect_left(times[k],t-TIME):bisect_right(times[k],t+TIME)] for k in BANDS[1:]]
        for b,c in product(*nearby):
            span=max(t,b["t_min"],c["t_min"])-min(t,b["t_min"],c["t_min"])
            if span>TIME:
                continue
            separation=max(distance(a,b),distance(a,c),distance(b,c))
            if separation<=POINTING:
                yield dict(maxSeparationArcsec=separation, spanDays=span,
                           absGalacticLatitudeDeg=abs(latitude(b)), rows=[a,b,c])

def main():
    root=Path(sys.argv[1])
    groups, pages, counts, programs = read_pages(root)
    if set(pages)!=set(range(2009,2026)):
        raise ValueError("The 2009-2025 archive snapshot is incomplete")
    counts["groups"]=len(groups)
    counts["programs"]=len(programs)
    candidates=[]
    for (program,target), bands in sorted(groups.items()):
        best = sorted(exact_triplets(bands),key=lambda r:(r["spanDays"],r["maxSeparationArcsec"],
                                                         [a["obs_id"] for a in r["rows"]]))
        if best:
            candidates.append(dict(program=program,target=target, count=len(best), triplets=best[:3]))
    result=dict(counts=counts,pages=pages,rules=dict(bands=BANDS,maxTimeSpanDays=TIME,maxSeparationArcsec=POINTING,
                directNativeRowsOnly=True,groupedByProgramAndTarget=True),groupsWithCandidate=candidates)
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(counts=counts, candidateGroups=len(candidates), combinations=sum(g["count"] for g in candidates))))

if __name__ == "__main__":
    main()

