"""Audit UVES red coverage using assigned OzPoz fibres and archived slit dimensions."""
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.coordinates import SkyCoord
from astropy.io import fits

positions=root.parent/"BKL046-NGC1850-WiFeS-copertura-coppia-20261204/riscontro.json"
pos=positions.read_bytes()
pin=hashlib.sha256(pos).hexdigest()
if pin!="63d4042defdc0a6e365842e8b3b06eded35085aa5e08077ca3077648d4bcc44d":
    raise ValueError("Coordinates evidence differs")
coords=json.loads(pos)["coords"]
targets={id:[SkyCoord(*coords[num][field],unit="deg") for field in ("icrsGaia2016","icrsPropagated")]
         for id,num in (("617","4661271076597871488"),("61","4661271072268077952"))}
def read_table(name):
    with (root/name).open(newline="",encoding="utf-8-sig") as file:
        return {r["dp_id"]:r for r in csv.DictReader(file)}

raw_table=read_table("eso-grezzi-box-dettagli.csv")
uves_table=read_table("eso-uves-configurazioni-valide.csv")
templates=read_table("uves-giraffe-identita-template.csv")
archive=json.loads((root/"uves-ozpoz-censimento.json").read_bytes())
if len(archive)!=24 or len({r["pairedUves"] for r in archive})!=24:
    raise ValueError("Fibre set differs")

fibre=[]
for rec in sorted(archive,key=lambda r:r["pairedUves"]):
    u=templates[rec["pairedUves"]]
    g=templates[rec["id"]]
    if any(u[k]!=g[k] for k in ("prog_id","target","ob_id","tpl_start")) or not 0<=rec["pairTimestampSeparationSeconds"]<=120:
        raise ValueError("Raw pair identities differ")
    info={"uves":u["dp_id"],"giraffe":g["dp_id"],"program":u["prog_id"],
          "obId":u["ob_id"],"templateStart":u["tpl_start"],"releaseDate":u["release_date"],
          "pairTimestampSeparationSeconds":rec["pairTimestampSeparationSeconds"]}
    if "error" in rec:
        info.update(status="table not accessible",error=rec["error"])
        fibre.append(info)
        continue
    binary=(root/rec["file"]).read_bytes()
    if hashlib.sha256(binary).hexdigest()!=rec["sha256"]:
        raise ValueError("Fibre table digest differs")
    with fits.open(BytesIO(binary),memmap=False) as ff:
        primary=ff[0].header
        table=ff["OzPoz_table"].data
        if str(primary["HIERARCH ESO OBS ID"])!=u["ob_id"]:
            raise ValueError("Observed OB differs from archive")
        selected=[r for r in table if r["TYPE"].strip()=="U" and r["IN_TOL"].strip()=="T"]
        if not selected:
            raise ValueError("Missing simultaneous UVES fibre assignments")
        ra,dec=([r[key] for r in selected] for key in ("RA","DEC"))
        centres=[SkyCoord(ra,dec,unit="deg",frame=frame).icrs for frame in ("icrs","fk5")]
        nearest={}
        for id,points in targets.items():
            ds=points[0].separation(centres[1]).arcsec
            i=int(ds.argmin())
            distance=min(float(t.separation(c).arcsec.min()) for t in points for c in centres)
            nearest[id]={"minDistanceArcsec":distance,"nominalFibreTarget":selected[i]["OBJECT"].strip(),
                         "withinNominalFibreRadius":distance<=.5}
    info.update(status="verified table",fitsSha256=rec["sha256"],fibreCount=len(selected),nearest=nearest)
    fibre.append(info)

slits=[]
for key,rec in sorted(uves_table.items()):
    if rec["dp_tech"]!="ECHELLE" or float(rec["grat_wlen"])<550.:
        continue
    if not rec["slit_len"] or not rec["slit_wid"]:
        raise ValueError(f"No aperture dimensions at {key}")
    row=raw_table[key]
    centres=[]
    for fields in (("ra","dec"),("ra_pnt","dec_pnt")):
        if all(row[k] for k in fields):
            centres.extend(SkyCoord(*[float(row[k]) for k in fields],unit="deg",frame=frame).icrs for frame in ("icrs","fk5"))
    if not centres:
        raise ValueError("No slit center")
    half=.5*(float(rec["slit_len"])**2+float(rec["slit_wid"])**2)**.5
    minima={id:min(float(t.separation(c).arcsec) for t in points for c in centres) for id,points in targets.items()}
    slits.append({"uves":key,"targetLabel":rec["target"],"program":rec["prog_id"],"centralNm":float(rec["grat_wlen"]),
                  "slitArcsec":[float(rec["slit_len"]),float(rec["slit_wid"])],
                  "slitHalfDiagonalArcsec":half,"centerDistanceMinArcsec":minima,
                  "lowerBoundFromNominalSlitArcsec":{key:value-half for key,value in minima.items()}})
known=[r for r in fibre if r["status"]=="verified table"]
summary={"verifiedFibreFrames":len(known),"unavailableFibreFrames":len(fibre)-len(known),"singleSlitFrames":len(slits),
         "availableFibreMinArcsec":{id:min(r["nearest"][id]["minDistanceArcsec"] for r in known) for id in targets},
         "singleSlitMinBoundArcsec":{id:min(r["lowerBoundFromNominalSlitArcsec"][id] for r in slits) for id in targets}}
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Nominal geometry of UVES candidates within the archived ESO perimetre; fibre status limited to accessible OzPoz tables",
               "coordinateSha256":pin,"summary":summary,"fibre":fibre,"singleSlit":slits},f,indent=2,sort_keys=True)
    f.write("\n")
print(json.dumps(summary,sort_keys=True))

