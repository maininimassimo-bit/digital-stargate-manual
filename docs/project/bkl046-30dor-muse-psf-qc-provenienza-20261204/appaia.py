"""Match ESO QC source positions using full-spatial, narrow spectral cutouts."""
from hashlib import sha256
import json
from math import hypot, sqrt
from pathlib import Path
from statistics import median
import sys

out,runtime = map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord,SkyOffsetFrame
from astropy.io import fits
from astropy.wcs import WCS

here=Path(__file__).parent
manifest_pin="93d7521145f94730c37eba31a64a0cb88fe5ae913e236c044c4959b8aea4d651"
qc_pin="8c781ef8b773ef9c245a344589c9027a89ab6127ddc1eddc13724c650c08c87f"
def checked(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content

qc=json.loads(checked(here/"riscontro.json",qc_pin))["cubes"]
manifest=json.loads(checked(here/"piano-qc"/"acquisizione.json",manifest_pin))
focus=SkyCoord(84.64284925734249,-69.10196717518609,unit="deg")
origin=SkyOffsetFrame(origin=focus)
catalog={}
for record in manifest:
    label=record["label"]
    path=here/"piano-qc"/record["leaf"]
    if len(checked(path,record["sha256"]))!=record["bytes"]:
        raise ValueError("Pinned QC plane size differs")
    with fits.open(path,memmap=True) as hdus:
        h=hdus["DATA"].header
        k=qc[label]["header"]["ESO QC EXPCOMB LAMBDA"]
        if h["CUNIT3"].casefold()!="angstrom" or h["CTYPE3"]!="AWAV":
            raise ValueError("Unexpected QC plane units")
        step=h.get("CD3_3",h.get("CDELT3"))
        wave=h["CRVAL3"]+(np.arange(h["NAXIS3"])+1-h["CRPIX3"])*step
        if not (wave.min()<=k<=wave.max()):
            raise ValueError("Published QC wavelength outside cutout")
        w=WCS(h,naxis=2)
        rows=[x for x in qc[label]["sources"] if x["valid"]]
        xy=np.array([(row["x"],row["y"]) for row in rows])
        if (np.max(xy[:,0])>=h["NAXIS1"] or np.max(xy[:,1])>=h["NAXIS2"]):
            raise ValueError("QC position outside full cutout")
        sky={}
        for pixel_origin in (0,1):
            geo=w.all_pix2world(xy,pixel_origin)
            offsets=SkyCoord(geo[:,0],geo[:,1],unit="deg").transform_to(origin)
            sky[pixel_origin]=np.column_stack((offsets.lon.wrap_at("180d").arcsec,offsets.lat.arcsec))
    catalog[label]=rows,sky

def paired(a,b,pixel_origin,shift=(0.,0.)):
    first,pa=catalog[a]
    second,pb=catalog[b]
    x,y=pa[pixel_origin],pb[pixel_origin]+shift
    dist=np.linalg.norm(x[:,None,:]-y[None,:,:],axis=-1)
    output=[]
    for i,j in enumerate(dist.argmin(axis=1)):
        gap=dist[i,j]
        if gap>.35 or dist[:,j].argmin()!=i:
            continue
        if min(np.partition(dist[i],1)[1],np.partition(dist[:,j],1)[1])<.60:
            continue
        p,q=first[i],second[j]
        wide=lambda row:sqrt(row["xFwhmArcsec"]*row["yFwhmArcsec"])
        wp,wq=wide(p),wide(q)
        output.append(dict(sourceQcIndex=[p["index"],q["index"]],separationArcsec=float(gap),
                           focusDistanceArcsec=float(hypot(*((x[i]+y[j])/2))),
                           geometricFwhmArcsec=[wp,wq],differenceSecondMinusFirstArcsec=wq-wp))
    return output

def describe(rows):
    if not rows:
        return None
    d=[x["differenceSecondMinusFirstArcsec"] for x in rows]
    return dict(count=len(rows),median=median(d),minimum=min(d),maximum=max(d))

results=[]
for a,b in (("A818","A785"),("C003","C037")):
    physical=paired(a,b,0)
    alternate=paired(a,b,1)
    if [x["sourceQcIndex"] for x in physical]!=[x["sourceQcIndex"] for x in alternate]:
        raise ValueError("Pair identity depends on unknown coordinate origin")
    bounds={}
    for radius in (13,30):
        first=[x["sourceQcIndex"] for x in physical if x["focusDistanceArcsec"]<=radius]
        second=[x["sourceQcIndex"] for x in alternate if x["focusDistanceArcsec"]<=radius]
        bounds[str(radius)]=dict(originCounts=[len(first),len(second)],sameIdSet=first==second,
                                 measurement=describe([x for x in physical if x["sourceQcIndex"] in first]))
    controls=[len(paired(a,b,0,shift)) for shift in ((5.,0.),(-5.,0.),(0.,5.),(0.,-5.))]
    results.append(dict(labels=[a,b],bothCoordinateOriginsReproducePairIds=True,
                        allPairs=describe(physical),nearFocus=bounds,
                        shiftedPairCounts=controls,rows=physical))
result=dict(schema="BKL046_30DOR_MUSE_PAIRED_QC_WIDTHS_V1",manifestSha256=manifest_pin,qcSha256=qc_pin,
            matchRadiusArcsec=.35,secondBestMinimumArcsec=.60,observations=results,
            linePSFQualified=False,commonKernelQualified=False,scientificClosures=0,nativeExecutions=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
