"""Estimate continuum point-source cores in pinned MUSE exposure pairs."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

out, archive, runtime, support=map(Path,sys.argv[1:])
study=archive/"BKL046-30Dor-nuclei-emissione-appaiati-20261204"/"verifica.py"
raw=study.read_bytes()
script_pin="ba872779c8913238cd86f9f51d0aaa7b9dedb1db7cd58b21e2b207e359d8fce8"
if sha256(raw).hexdigest()!=script_pin:
    raise ValueError("Pinned line map analysis differs")
code,marker,_=raw.decode("utf-8-sig").partition("\n# Centred injected profile")
if not marker:
    raise ValueError("The fixed estimator boundary differs")
context={"__name__":"muse_core_fit","__file__":str(study)}
exec(compile(code,str(study),"exec"),context)
np, fits, WCS, estimate, local, pin, series, muse_rows, catalogue_rows, gaia = (
    context[name] for name in ("np","fits","WCS","estimate","local","pin","series","muse_rows","catalogue_rows","gaia"))
sidebands=((6554.,6560.),(6575.,6581.))
pairs=(("A818","A785"),("C003","C037"))
products={}

def continuum(key):
    row=muse_rows[key]
    p=series/row["leaf"]
    if len(pin(p,row["sha256"]))!=row["bytes"]:
        raise ValueError("Pinned cube size differs")
    with fits.open(p,memmap=True) as f:
        h=f["DATA"].header
        values,variances=f["DATA"].data,f["STAT"].data
        if h["CUNIT3"].casefold() not in ("angstrom","ang") or h["CTYPE3"]!="AWAV":
            raise ValueError("Unexpected spectral reference")
        wave=h["CRVAL3"]+(np.arange(values.shape[0])+1-h["CRPIX3"])*h.get("CD3_3",h.get("CDELT3"))
        layers=[]
        for lo,hi in sidebands:
            use=(wave>=lo)&(wave<hi)
            z,v=values[use],variances[use]
            if len(z)<3:
                raise ValueError("Incomplete fixed continuum band")
            valid=np.isfinite(z).all(axis=0)&np.isfinite(v).all(axis=0)&(v>0).all(axis=0)
            layers.append(np.where(valid,np.median(z,axis=0),np.nan))
        return {name:local(key,WCS(h).celestial,image) for name,image in
                zip(("blue","red","mean"),[*layers,(layers[0]+layers[1])/2],strict=True)}

for label in (key for pair in pairs for key in pair):
    images=continuum(label)
    found={}
    for star, sky in zip(catalogue_rows,gaia,strict=True):
        focus=(images["mean"][1].world_to_pixel(sky))
        height,width=images["mean"][2].shape
        if not (0<=focus[0]<width and 0<=focus[1]<height):
            continue
        found[star["gaiaId"]]=dict(g=star["g"],
            measurements={name:estimate(image,sky) for name,image in images.items()})
    products[label]=found

def acceptable(measure):
    return measure["status"]=="accepted" and measure["peakOverOuterMAD"]>=8

def spread(vals):
    return [min(vals),median(vals),max(vals)] if vals else None

paired=[]
for a,b in pairs:
    same=sorted(set(products[a])&set(products[b]))
    records=[]
    for sid in same:
        profiles={x:products[x][sid]["measurements"] for x in (a,b)}
        if not all(acceptable(profiles[k]["mean"]) for k in (a,b)):
            continue
        wa,wb=(profiles[k]["mean"]["coreFwhmArcsec"] for k in (a,b))
        both_bands=all(acceptable(profiles[key][band]) for key in (a,b) for band in ("blue","red"))
        delta={key:profiles[key]["red"]["coreFwhmArcsec"]-profiles[key]["blue"]["coreFwhmArcsec"]
               for key in (a,b)} if both_bands else None
        records.append(dict(gaiaId=sid,firstFwhmArcsec=wa,secondFwhmArcsec=wb,
                            secondMinusFirstArcsec=wb-wa,bothSidebandsAccepted=both_bands,
                            redMinusBlueArcsec=delta))
    paired.append(dict(products=[a,b],projectedGaiaPositions=len(same),acceptedMeanBoth=len(records),
                       acceptedEachSidebandBoth=sum(r["bothSidebandsAccepted"] for r in records),
                       differenceBoundsArcsec=spread([r["secondMinusFirstArcsec"] for r in records]),records=records))
result=dict(schema="BKL046_30DOR_MUSE_PAIRED_CONTINUUM_CORE_V1",estimatorSha256=script_pin,
       bandsAngstrom=sidebands,peakToOuterMADThreshold=8,products=products,paired=paired,
       selectedGaiaSample=len(catalogue_rows),linePSFQualified=False,commonKernelQualified=False,
       nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)

