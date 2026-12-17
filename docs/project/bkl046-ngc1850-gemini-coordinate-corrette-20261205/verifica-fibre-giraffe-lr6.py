"""Check the nominal sky locations of all LR6 science fibres for the two stars."""
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.coordinates import SkyCoord
from astropy.io import fits

positions=root.parent/"BKL046-NGC1850-WiFeS-copertura-coppia-20261204/riscontro.json"
pos=positions.read_bytes()
sha=hashlib.sha256(pos).hexdigest()
if sha!="63d4042defdc0a6e365842e8b3b06eded35085aa5e08077ca3077648d4bcc44d":
    raise ValueError("Coordinates evidence differs")
coords=json.loads(pos)["coords"]
targets={id:SkyCoord(*coords[num]["icrsGaia2016"],unit="deg") for id,num in
         (("617","4661271076597871488"),("61","4661271072268077952"))}
second={id:SkyCoord(*coords[num]["icrsPropagated"],unit="deg") for id,num in
        (("617","4661271076597871488"),("61","4661271072268077952"))}
census=root/"giraffe-lr6-censimento.json"
items=json.loads(census.read_bytes())
if len(items)!=17 or len({r["id"] for r in items})!=17:
    raise ValueError("Incomplete LR6 census")
results=[]
for rec in sorted(items,key=lambda r:r["id"]):
    data=(root/rec["file"]).read_bytes()
    if hashlib.sha256(data).hexdigest()!=rec["sha256"]:
        raise ValueError(f"{rec['id']}: archive bytes mismatch")
    with fits.open(BytesIO(data),memmap=False) as ff:
        primary=ff[0].header
        ext=ff["OzPoz_table"]
        tab=ext.data
        if [ext.columns[k].unit for k in ("RA","DEC")]!=["degrees","degrees"]:
            raise ValueError("Wrong fibre coordinate units")
        if primary["HIERARCH ESO INS FILT NAME"].strip() not in ("LR6","LR06"):
            raise ValueError(f"Wrong order filter: {rec['id']}")
        frame=ff["FLAMES FIBRE Table"].data
        if len(frame)!=1252:
            raise ValueError("Incomplete fibre setup")
        ifu=rec["slit"].startswith("IFU")
        groups={"giraffe":("I" if ifu else "M")}
        if not ifu:
            groups["simultaneousUvesAssignments"]="U"
        by_instrument={}
        for name,kind in groups.items():
            selected=[row for row in tab if row["TYPE"].strip()==kind and row["IN_TOL"].strip()=="T"]
            if not selected:
                raise ValueError(f"No {kind} assignments in tolerance: {rec['id']}")
            ra=[r["RA"] for r in selected]
            dec=[r["DEC"] for r in selected]
            frames=[SkyCoord(ra,dec,unit="deg",frame="fk5").icrs,SkyCoord(ra,dec,unit="deg",frame="icrs")]
            comparison={}
            for id,target in targets.items():
                reference=target.separation(frames[0]).arcsec
                closest=int(reference.argmin())
                row=selected[closest]
                range_min=min(float(t.separation(c).arcsec.min()) for t in (target,second[id]) for c in frames)
                comparison[id]={"minArcsecFk5Reference":float(reference[closest]),"minArcsecFrameCoordinateSensitivity":range_min,
                                "nearestFibreTarget":row["OBJECT"].strip(),"nearestButton":int(row["BUTTON"]),
                                "withinNominalFootprint":range_min <= (1.81 if ifu else (.6 if kind=="M" else .5))}
            by_instrument[name]={"assignmentsInTolerance":len(selected),"nearest":comparison}
    results.append({"id":rec["id"],"program":rec["program"],"slit":rec["slit"],
                    "fitsSha256":rec["sha256"],"typeCounts":dict(Counter(row["TYPE"].strip() for row in tab)),
                    "distances":by_instrument})

summary={}
for group in sorted({kind for r in results for kind in r["distances"]}):
    subset=[r for r in results if group in r["distances"]]
    summary[group]={"frames":len(subset),"minimaArcsec":{id:min(r["distances"][group]["nearest"][id]["minArcsecFrameCoordinateSensitivity"] for r in subset)
                                                         for id in targets},
                    "candidateCoveredFrames":{id:sum(r["distances"][group]["nearest"][id]["withinNominalFootprint"] for r in subset) for id in targets}}
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Nominal fibre assignments for the 17 documented LR6 exposures; the UVES comparison covers only simultaneous entries present in retained OzPoz tables",
               "coordinateSha256":sha,"censusSha256":hashlib.sha256(census.read_bytes()).hexdigest(),
               "setting":"LR6 643.8-718.4 nm nominal","summary":summary,"results":results},f,indent=2,sort_keys=True)
    f.write("\n")
print(json.dumps(summary,sort_keys=True))
