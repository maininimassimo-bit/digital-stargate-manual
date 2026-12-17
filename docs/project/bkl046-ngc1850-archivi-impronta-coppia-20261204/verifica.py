"""Read the preserved ESO footprints and test the known STIS slit geometrically."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import hypot
from pathlib import Path
from xml.etree import ElementTree
import sys

root, work = map(Path, sys.argv[1:])
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.coordinates import SkyCoord, SkyOffsetFrame

def checked(path, expected=None):
    raw = path.read_bytes()
    if expected is not None and sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw

def table(raw):
    return list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))

pin = "63d4042defdc0a6e365842e8b3b06eded35085aa5e08077ca3077648d4bcc44d"
pair = json.loads(checked(root/"BKL046-NGC1850-WiFeS-copertura-coppia-20261204"/"riscontro.json",pin))
coords = {"617":pair["coords"]["4661271076597871488"]["icrsGaia2016"],
          "61":pair["coords"]["4661271072268077952"]["icrsGaia2016"]}
eso_pin = "ca25f1747b40db2fa4a398e20268061b229d2992643cb5cd93148d571b8d58ed"
eso = {name:table(checked(work/f"eso-{name}.csv",eso_pin)) for name in coords}
if eso["61"] != eso["617"] or len({r["obs_publisher_did"] for r in eso["617"]}) != 20:
    raise ValueError("ESO footprint comparability differs")
instruments = sorted({row["instrument_name"] for row in eso["617"]})

mast_pin = "4a52e40e928be60993b6846fcc152f2a5a6e41c21381c4ab2fe56d224921e083"
mast = table(checked(root/"BKL046-NGC1850-spettro-risorsa-CDS-v2-20261204"/"mast-tap-both-bands.csv",mast_pin))
if len(mast)!=1 or mast[0]["obs_id"]!="obb642tmq":
    raise ValueError("Known STIS record differs")
kind,*tokens = mast[0]["s_region"].split()
if kind!="POLYGON":
    raise ValueError("STIS footprint is not a polygon")
geometry = list(map(float,tokens))
vertices = SkyCoord(geometry[::2],geometry[1::2],unit="deg")

def test(origin, vertices):
    offset = vertices.transform_to(SkyOffsetFrame(origin=origin))
    polygon = list(zip(offset.lon.wrap_at("180d").arcsec,offset.lat.arcsec,strict=True))
    crossings,distances = [],[]
    for (x,y),(u,v) in zip(polygon,polygon[1:]+polygon[:1],strict=True):
        if (y>0)!=(v>0):
            crossings.append(x-y*(u-x)/(v-y))
        dx,dy=u-x,v-y
        norm=dx*dx+dy*dy
        t=min(1.,max(0.,-(x*dx+y*dy)/norm)) if norm else 0
        distances.append(hypot(x+t*dx,y+t*dy))
    return dict(inside=bool(sum(bool(x>0) for x in crossings)%2), nearestEdgeArcsec=min(distances))

slit_center = SkyCoord(float(mast[0]["s_ra"]),float(mast[0]["s_dec"]),unit="deg")
stis = {name:test(SkyCoord(*position,unit="deg"), vertices) for name,position in coords.items()}
control = test(slit_center, vertices)
if not control["inside"]:
    raise ValueError("Independent polygon test fails for reported slit center")
broad_pin = "f1d7f2656b0be8ec1302c7cedfc9fe0e15cd247d4ecd6e1213871bdc1c3b5ab4"
document = ElementTree.fromstring(checked(work/"mast-centri-estesi-risposta.txt",broad_pin))
statuses = [x.get("value") for x in document.findall(".//{*}INFO") if x.get("name")=="QUERY_STATUS"]
fields = [x.get("name") for x in document.findall(".//{*}FIELD")]
broad_rows = [dict(zip(fields,[cell.text for cell in x],strict=True)) for x in document.findall(".//{*}TR")]
if statuses != ["OK"] or len(broad_rows) != 127:
    raise ValueError("Expanded query status or row count differs")
positive, nearest, hits = [], {}, {}
for name, position in {**coords, "positiveStis":[slit_center.ra.deg, slit_center.dec.deg]}.items():
    origin = SkyCoord(*position,unit="deg")
    geometry_results = []
    for row in broad_rows:
        kind,*tokens = row["s_region"].split()
        vals = list(map(float,tokens))
        if kind == "POLYGON":
            geometry_results.append((row,test(origin,SkyCoord(vals[::2],vals[1::2],unit="deg"))))
        elif kind == "CIRCLE":
            ra,dec,radius = vals
            gap = float(origin.separation(SkyCoord(ra,dec,unit="deg")).arcsec) - radius*3600
            geometry_results.append((row,dict(inside=gap<0,nearestEdgeArcsec=abs(gap))))
        else:
            raise ValueError(f"Unknown MAST geometry: {kind}")
    if name == "positiveStis":
        positive = [row["obs_id"] for row,result in geometry_results if result["inside"]]
        continue
    hits[name] = [row for row,result in geometry_results if result["inside"]]
    nearest[name] = [dict(obsId=row["obs_id"],instrument=row["instrument_name"],**result)
                     for row,result in sorted(geometry_results,key=lambda item:item[1]["nearestEdgeArcsec"])[:3]]
if "obb642tmq" not in positive:
    raise ValueError("Known STIS false negative in expanded test")
broad_result = dict(rowCount=len(broad_rows), sha256=broad_pin, positiveControlRecovered=True,
                    sourceHits=hits, nearestReportedEdges=nearest)
audit = dict(schema="BKL046_NGC1850_PRESERVED_ARCHIVE_FOOTPRINTS_V1",coords=coords,
             esoBothPositions=dict(rowCount=20,instruments=instruments,csvSha256=eso_pin),
             mastPreservedSlit=dict(observation="obb642tmq",sourceFootprints=stis,
                                   positiveCenter=control,csvSha256=mast_pin),
             mastExpandedCenterSearch=broad_result, generalMastFootprintQueryCompleted=False, independentSpectrumVerified=False,
             nativeRuns=0, scientificClosures=0)
print(json.dumps(audit,indent=2,sort_keys=True,allow_nan=False))


