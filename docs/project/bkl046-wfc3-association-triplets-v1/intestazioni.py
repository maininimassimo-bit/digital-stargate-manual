from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from runpy import run_path
import json,sys

REPEAT="844102a3a6bca726c53e2d9b8dc06f82f0917108ac496bf0b049224011152181"
HEADER="bd62113df233b1f84a5585ecfd2d54f216b4653bc28d8c390b991cf7a7b4f3a3"
DIRECT_CATALOG="44ea20f567d142875a2fd1e3ba12c7796aa0b282ca9f26350fbc48a09571be9a"
BANDS=("F438W","F606W","F814W")

def main():
    root,previous,brief,census,dept,out=map(Path,sys.argv[1:7])
    offline="offline" in sys.argv[7:]
    repeated=run_path(str(previous/"analizza.py"))
    sha,save=repeated["sha"],repeated["save"]
    if sha(previous/"analizza.py")!=REPEAT or sha(brief/"intestazioni.py")!=HEADER or sha(census/"seleziona.py")!=DIRECT_CATALOG:
        raise ValueError("Input helper changed")
    sys.path.insert(0,str(dept))
    from astropy.io import fits
    header=run_path(str(brief/"intestazioni.py"))
    sources=run_path(str(census/"seleziona.py"))
    raw=root/"prodotti.json"
    groups=json.loads(raw.read_bytes())["groups"]
    groups={key:g for key,g in groups.items() if g["minimumCountReached"]}
    by_group,_,_,_=sources["read_pages"](census/"annuali")
    indexed={r["obs_id"]:r for group in by_group.values() for rows in group.values() for r in rows}
    window=.16
    eligible={}
    notes={}
    for key,g in groups.items():
        ids=sorted(set(g["listedFlc"]+g["direct"]))
        known=[indexed[o] for o in ids if o in indexed and indexed[o]["t_exptime"]>=35]
        unknown=[o for o in ids if o not in indexed]
        if len(known)+len(unknown)<9 or any(sum(x["filters"]==band for x in known)+len(unknown)<3 for band in BANDS):
            notes[key]="TOO_FEW_DURATION_OR_FILTER_CANDIDATES"
            continue
        eligible[key]=sorted([r["obs_id"] for r in known]+unknown)
    ids=sorted(set().union(*eligible.values()))
    (root/"headers").mkdir(exist_ok=True)
    def inspect(obs):
        if offline and not any((root/"headers"/(obs+s)).is_file() for s in (".bin",".missing.json")):
            raise FileNotFoundError(obs)
        return header["inspect"](header["fetch"](root,obs),fits)
    print(f"Groups with any possible three-by-three coverage: {len(eligible)}; exposures: {len(ids)}",flush=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        records={r["obs"]:r for r in pool.map(inspect,ids)}
    result={}
    for key,rows in eligible.items():
        g=groups[key]
        valid=[]
        veto=Counter()
        for id in rows:
            data=records[id]
            if data["status"]!=206:
                veto["MISSING_FLC"]+=1
                continue
            h=data["header"]
            if (h["PROPOSID"],h["INSTRUME"],h["DETECTOR"])!=(g["program"],"WFC3","UVIS"):
                raise ValueError(f"Exposure identity mismatch: {id}")
            reason=(
                ("OUTSIDE_FILTERS", h["FILTER"] not in BANDS),
                ("SHORT", h["EXPTIME"]<35),
                ("NOT_STARE", h["SCAN_TYP"]!="N"),
                ("NON_NORMAL", h["EXPFLAG"]!="NORMAL"),
                ("CALIBRATION", (h["PCTECORR"],h["FLUXCORR"])!=("COMPLETE","COMPLETE")),
                ("MISSING_APERTURE", h["RA_APER"] is None or h["DEC_APER"] is None),
            )
            if any(rejected for _,rejected in reason):
                veto.update(k for k,rejected in reason if rejected)
            else:
                valid.append(dict(obs_id=id,filters=h["FILTER"],t_exptime=h["EXPTIME"],t_min=h["EXPSTART"],
                                  s_ra=h["RA_APER"],s_dec=h["DEC_APER"]))
        selected=None
        for epoch in sorted({r["t_min"] for r in valid}):
            neighborhood=sorted((r for r in valid if epoch<=r["t_min"]<=epoch+window),key=lambda r:(r["t_min"],r["obs_id"]))
            tally=Counter((r["filters"],r["t_exptime"]) for r in neighborhood)
            options=[sorted(t for (b,t),n in tally.items() if b==band and n>=3) for band in BANDS]
            durations=[dict(zip(BANDS,choice,strict=True)) for choice in product(*options)]
            selected=repeated["candidate"](neighborhood,sources["distance"],durations)
            if selected:
                break
        result[key]=dict(program=g["program"],target=g["target"],visit=g["visit"],checked=len(rows),
                         vetted=len(valid),vetoes=veto,selected=selected)
    passed=[k for k,r in result.items() if r["selected"]]
    save(out,dict(productReport=sha(raw),protocol=sha(root/"protocollo.json"),headerHelper=HEADER,
                  consideredGroups=len(groups),headerGroups=len(eligible),metadataVetoes=notes,
                  records=records,groups=result,qualifiedHeaderGroups=passed,scientificClosures=0))
    print(json.dumps(dict(groups=len(groups),headerGroups=len(eligible),files=len(records),passed=passed),sort_keys=True),flush=True)

if __name__=="__main__":
    main()
