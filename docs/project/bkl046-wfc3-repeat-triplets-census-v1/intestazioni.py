from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path
from runpy import run_path
import json,sys

from analizza import save,sha

CENSUS="0f88496b4d3c517c801d36c21df0a574aa574f66808cbc6035b4a60d751764ed"
HEADER="bd62113df233b1f84a5585ecfd2d54f216b4653bc28d8c390b991cf7a7b4f3a3"

def main():
    root,helper,dep,target=map(Path,sys.argv[1:5])
    offline=len(sys.argv)>5 and sys.argv[5]=="offline"
    if sha(helper)!=HEADER or sha(root/"riscontro.json")!=CENSUS:
        raise ValueError("Pinned catalog or header reader differs")
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    source=run_path(str(helper))
    candidates=json.loads((root/"riscontro.json").read_bytes())["candidates"]
    (root/"headers").mkdir(exist_ok=True)
    ids=sorted({r["obs_id"] for group in candidates for r in group["exposures"]})
    def collect(obs):
        if offline and not any((root/"headers"/(obs+ext)).is_file() for ext in (".bin",".missing.json")):
            raise FileNotFoundError(obs)
        return source["inspect"](source["fetch"](root,obs),fits)
    with ThreadPoolExecutor(max_workers=12) as pool:
        rows={row["obs"]:row for row in pool.map(collect,ids)}
    groups=[]
    totals=Counter()
    for group in candidates:
        modes=Counter()
        veto=Counter()
        apertures=[]
        for ref in group["exposures"]:
            obs=ref["obs_id"]
            row=rows[obs]
            if row["status"]!=206:
                veto["MISSING_PRODUCT"]+=1
                continue
            h=row["header"]
            if (h["PROPOSID"],h["FILTER"],h["INSTRUME"],h["DETECTOR"])!=(group["program"],ref["filters"],"WFC3","UVIS"):
                raise ValueError(f"Acquired identity differs: {obs}")
            modes[str(h["SCAN_TYP"])]+=1
            if h["SCAN_TYP"]!="N": veto["NOT_STARE"]+=1
            if h["EXPFLAG"]!="NORMAL": veto["NON_NORMAL"]+=1
            if (h["PCTECORR"],h["FLUXCORR"])!=("COMPLETE","COMPLETE"): veto["CALIBRATION_STATE"]+=1
            if abs(h["EXPSTART"]-ref["t_min"])>1/86400 or abs(h["EXPTIME"]-ref["t_exptime"])>1e-4:
                veto["TIME_OR_DURATION_DIFFERS"]+=1
            if h["RA_APER"] is None or h["DEC_APER"] is None:
                veto["APERTURE_COORDINATES_UNAVAILABLE"]+=1
            else:
                apertures.append(h)
        diameter=max((source["distance"](a,b) for a,b in combinations(apertures,2)),default=0)
        if diameter>30: veto["POINTING_DIAMETER"]+=1
        totals.update(veto)
        groups.append(dict(program=group["program"],target=group["target"],visit=group["visit"],
                           modes=modes,vetoes=veto,apertureDiameterArcsec=diameter,eligible=not veto))
    status=Counter(str(row["status"]) for row in rows.values())
    save(target,dict(catalogSha256=CENSUS,headerReaderSha256=HEADER,records=rows,groups=groups,
                     statusCounts=status,vetoes=totals,eligibleVisits=sum(g["eligible"] for g in groups)))
    print(json.dumps(dict(products=status,vetoes=totals,eligible=[g["visit"] for g in groups if g["eligible"]]),sort_keys=True),flush=True)

if __name__=="__main__":
    main()
