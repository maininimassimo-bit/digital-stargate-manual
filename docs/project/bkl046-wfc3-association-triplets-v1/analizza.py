from collections import defaultdict,Counter
from itertools import product,combinations
from pathlib import Path
from runpy import run_path
import json,sys
from zipfile import ZipFile
from hashlib import sha256

def main():
    root,source,previous=map(Path,sys.argv[1:])
    prior=run_path(str(previous/"analizza.py"))
    read=prior["sha"]
    save=prior["save"]
    if read(previous/"analizza.py")!="844102a3a6bca726c53e2d9b8dc06f82f0917108ac496bf0b049224011152181":
        raise ValueError("Previous catalog helper differs")
    reader=source/"seleziona.py"
    archive=source/"BKL046-WFC3-censimento-archivio-v1.zip"
    if read(reader)!=prior["SOURCE"] or read(archive)!=prior["ZIP"]:
        raise ValueError("Catalog differs")
    tools=run_path(str(reader))
    annual=source/"annuali"
    groups,pages,counts,_=tools["read_pages"](annual)
    with ZipFile(archive) as z:
        names={Path(n).name:n for n in z.namelist()}
        for year in pages.values():
            for page in year:
                for name,pin in page["fingerprints"].items():
                    if sha256(z.read(names[name])).hexdigest()!=pin:
                        raise ValueError(f"Catalog page differs {name}")
    spec=dict(schema="BKL046_WFC3_ASSOCIATION_TRIPLETS_V1",catalog=prior["ZIP"],
              maxParentStartSpanDays=.16,maxParentPointingDiameterArcsec=30,
              exclusions=[11450,11502],bands=prior["BANDS"],
              minimumChildDurationSeconds=35,childCountPerBand=3,
              selection="Three band preliminary parent groups per program, target and visit, at least one association. Product expansion follows.")
    save(root/"protocollo.json",spec)
    candidates={}
    audit=Counter()
    for (program,target),bands in sorted(groups.items()):
        if program in spec["exclusions"] or not set(prior["BANDS"]).issubset(bands):
            continue
        visits=defaultdict(lambda:defaultdict(list))
        for band,rows in bands.items():
            for row in rows:
                sid=row["obs_id"]
                if sid.endswith("0") or sid.endswith("q") and row["t_exptime"]>=35:
                    visits[sid[:6]][band].append(row)
        for visit,selected in sorted(visits.items()):
            if not set(prior["BANDS"]).issubset(selected):
                continue
            audit["threeBandVisits"]+=1
            saved={}
            for choice in product(*(selected[b] for b in prior["BANDS"])):
                if not any(r["obs_id"].endswith("0") for r in choice):
                    continue
                times=[r["t_min"] for r in choice]
                if max(times)-min(times)>.16 or any(tools["distance"](a,b)>30 for a,b in combinations(choice,2)):
                    continue
                for r in choice:
                    saved[r["obs_id"]]={k:r[k] for k in ("obsid","obs_id","filters","t_min","t_max","t_exptime","s_ra","s_dec")}
            if saved:
                candidates[f"{program}/{target}/{visit}"]=dict(program=program,target=target,visit=visit,
                                                               parents=[v for _,v in sorted(saved.items())])
    audit["candidateVisits"]=len(candidates)
    audit["associations"]=len({str(r["obsid"]) for v in candidates.values() for r in v["parents"] if r["obs_id"].endswith("0")})
    save(root/"preselezione.json",dict(protocolSha256=read(root/"protocollo.json"),counts=audit,candidates=candidates))
    print(json.dumps(dict(counts=audit,programs=Counter(v["program"] for v in candidates.values()))),flush=True)
if __name__=="__main__":
    main()
