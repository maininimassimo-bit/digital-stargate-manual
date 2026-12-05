"""Audit position and spectral limits of the independent NGC 1850 alternatives."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

head=Path(sys.argv[1])
runtime=Path(sys.argv[2])
output=Path(sys.argv[3])
sys.path.insert(0,str(runtime))
from astropy.coordinates import SkyCoord

here=head/"BKL046-NGC1850-spettroscopia-indipendente-20261205"
queries=json.loads((here/"accessi.json").read_bytes())
data=(here/"m2fs-harvard.tsv").read_bytes()
if sha256(data).hexdigest()!=queries["m2fs-harvard.tsv"]["sha256"]:
    raise ValueError("Song VizieR table digest differs")
text=data.decode("utf-8")
if "#Name: J/MNRAS/504/4160/table5" not in text or "QUERY_STATUS=ERROR" in text:
    raise ValueError("No verifiable astronomy table")
rows=list(csv.DictReader([line for line in text.splitlines() if line and not line.startswith("#")],delimiter="\t"))

identity=head/"BKL046-NGC1850-WiFeS-posizione-617-corretta-20261204"
geo=json.loads((identity/"riscontro-identita-e-geometria.json").read_bytes())
if geo["gaiaSource"]!="4661271076597871488":
    raise ValueError("Unexpected Gaia source")
coord=tuple(round(value,9) for value in geo["targetIcrsDegrees"])
target=SkyCoord(*coord,unit="deg",frame="icrs")
def positions():
    for row in rows:
        if row["Cluster"].strip()!="NGC 1850":
            continue
        sky=SkyCoord(float(row["RAJ2000"]),float(row["DEJ2000"]),unit="deg",frame="fk5").icrs
        yield dict(id=row["ID"].strip(),reference=row["Refs"].strip(),
                   gaiaDr2=row["GaiaDR2"].strip() or None,separationArcsec=float(target.separation(sky).arcsec))
stars=sorted(positions(),key=lambda x:x["separationArcsec"])
if not stars or len(stars)>=200:
    raise ValueError("No verifiable bounded Song sample")
observed=[s for s in stars if "M2FS" in s["reference"]]
if not observed:
    raise ValueError("M2FS source list absent")
footprint=json.loads((identity/"riscontro-geometria.json").read_bytes())
scale=footprint["pixelScalePdfApproxArcsec"]
margins=[r["signedDistanceFromApproximateEdgesPdfPixels"]["WAGGS"]*scale for r in footprint["fits"]]
if not 14<min(margins)<max(margins)<17:
    raise ValueError("Unexpected WAGGS figure projection")
report=dict(target="Gaia EDR3 4661271076597871488 / Kamann 617",icrsDegrees=coord,
            m2fsCatalogSha256=sha256(data).hexdigest(),m2fsCatalogConeArcsec=60,
            m2fsPublishedClusterRows=len(stars),m2fsPublishedRowsWithInstrument=len(observed),
            nearestCatalogSpectroscopicStar=stars[0],nearestMagellanM2fsStar=observed[0],
            publishedRowsWithinOneArcsec=sum(s["separationArcsec"]<=1 for s in stars),
            m2fsPublishedOrderAngstrom=[5130,5192],m2fsBroadSetupAngstrom=[4058,5524],
            m2fsCoversHalpha=False,waggsPublishedFootprintOutsideArcsec=[min(margins),max(margins)],
            waggsCubeWcsUsed=False,additional2018Field1StillOpen=True,
            cdsTargetFitsHttpStatus=queries["cds-617.fits"]["status"],
            independentTargetSpectrumVerified=False)
with output.open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps(report,sort_keys=True))
