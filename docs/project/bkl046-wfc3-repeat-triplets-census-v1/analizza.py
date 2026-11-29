from collections import Counter,defaultdict
from hashlib import file_digest
from pathlib import Path
import json,sys
from runpy import run_path

BANDS=("F438W","F606W","F814W")
SOURCE="44ea20f567d142875a2fd1e3ba12c7796aa0b282ca9f26350fbc48a09571be9a"
ZIP="61763f1847e029ab2349f36cb457b5fe874f52108ba00c4b759e935bc221ff9d"

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def save(path,payload):
    raw=(json.dumps(payload,indent=2,sort_keys=True)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path.name}")
        return
    with path.open("xb") as f:
        f.write(raw)

def candidate(cluster,distance,seconds):
    for duration in seconds:
        groups=[[r for r in cluster if r["filters"]==band and r["t_exptime"]==duration[band]] for band in BANDS]
        def visit(pool,selected,needed):
            if not any(needed):
                return selected
            band_idx=next(i for i,n in enumerate(needed) if n)
            if len(pool[band_idx])<needed[band_idx]:
                return None
            left=needed.copy()
            left[band_idx]-=1
            for idx,row in enumerate(pool[band_idx]):
                filtered=[[other for other in (items[idx+1:] if j==band_idx else items)
                           if distance(row,other)<=30]
                          for j,items in enumerate(pool)]
                if all(len(items)>=n for items,n in zip(filtered,left,strict=True)):
                    found=visit(filtered,selected+[row],left)
                    if found:
                        return found
            return None
        found=visit(groups,[],[3,3,3])
        if found:
            return found
    return None

def main():
    output,origin,report=map(Path,sys.argv[1:])
    source=origin/"seleziona.py"
    archive=origin/"BKL046-WFC3-censimento-archivio-v1.zip"
    if sha(source)!=SOURCE or sha(archive)!=ZIP:
        raise ValueError("Catalog pins differ")
    catalog=run_path(str(source))
    folder=origin/"annuali"
    if not any(folder.glob("2009-*.json")):
        folder=origin
    data,pages,counts,_=catalog["read_pages"](folder)
    if min(pages)!=2009 or max(pages)!=2025 or len(pages)!=17 or counts["catalogRows"]!=47302:
        raise ValueError(f"Catalog span differs: {sorted(pages)}, {counts}")
    pinned={str(y):p for y,p in pages.items()}
    from zipfile import ZipFile
    with ZipFile(archive) as captured:
        members={Path(n).name:n for n in captured.namelist()}
        if any(sha(folder/name)!=pin or name not in members or
               __import__("hashlib").sha256(captured.read(members[name])).hexdigest()!=pin
               for entries in pages.values() for page in entries
               for name,pin in page["fingerprints"].items()):
            raise ValueError("Catalog replay differs from archive")
    protocol=dict(schema="BKL046_WFC3_THREE_REPEATS_CATALOG_V1",catalogArchive=ZIP,catalogLoader=SOURCE,
                  sourceYears=[2009,2025],bands=BANDS,minimumExposureSeconds=35,maximumStartSpanDays=.16,
                  pointingDiameterArcsec=30,minimumUniqueExposuresPerBand=3,
                  perBandDurationsMustMatch=True,excludedPrograms=[11450,11502],
                  observations="Directly indexed public exposures, grouped by program, target and visit.",
                  scope="Candidate selection before FITS inspection. First passing set per visit.")
    save(output/"protocollo.json",protocol)
    distance=catalog["distance"]
    result=[]
    attr=("obsid","obs_id","filters","t_min","t_exptime","s_ra","s_dec")
    visited=Counter()
    for (program,target),rows in sorted(data.items()):
        if program in protocol["excludedPrograms"] or not set(BANDS).issubset(rows):
            continue
        visits=defaultdict(dict)
        for band in BANDS:
            for row in rows[band]:
                sid=row["obs_id"]
                if sid.endswith("q") and row["t_exptime"]>=35:
                    visits[sid[:6]][sid]=row
        for visit,items in sorted(visits.items()):
            exposures=sorted(items.values(),key=lambda a:(a["t_min"],a["obs_id"]))
            visited["visitsWithAnyEligibleExposure"]+=1
            for anchor in exposures:
                group=[r for r in exposures if anchor["t_min"]<=r["t_min"]<=anchor["t_min"]+.16]
                tally=Counter((r["filters"],r["t_exptime"]) for r in group)
                choices=[sorted(t for (b,t),n in tally.items() if b==band and n>=3) for band in BANDS]
                if not all(choices):
                    continue
                from itertools import product,combinations
                durations=[dict(zip(BANDS,x,strict=True)) for x in product(*choices)]
                durations.sort(key=lambda d:tuple(d[b] for b in BANDS),reverse=True)
                found=candidate(group,distance,durations)
                if found is None:
                    continue
                result.append(dict(program=program,target=target,visit=visit,exposures=[{k:r[k] for k in attr} for r in found],
                                   spanDays=max(r["t_min"] for r in found)-min(r["t_min"] for r in found),
                                   maxPointingArcsec=max(distance(a,b) for a,b in combinations(found,2))))
                break
    save(report,dict(protocolSha256=sha(output/"protocollo.json"),counts=counts,visits=visited,
                     candidates=result,scientificClosures=0))
    print(json.dumps(dict(counts=visited,candidates=[(r["program"],r["target"],r["visit"]) for r in result]),ensure_ascii=True))
if __name__=="__main__":
    main()
