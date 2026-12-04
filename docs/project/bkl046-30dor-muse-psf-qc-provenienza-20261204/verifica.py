"""Read ESO source-by-source XC/Y widths and input exposure provenance."""
from hashlib import sha256
import json
from math import hypot, isfinite, sqrt
from pathlib import Path
import re
from statistics import median
import sys

out, root, runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

prior=root/"BKL046-30Dor-MUSE-ritagli-replica-20261203"
expanded=root/"BKL046-30Dor-MUSE-PSF-continuo-appaiata-20261204"/"campo-esteso"
pins={"original":"a515b5849f63efe30c099d5742453e6d931dcd6e0c16628b11c80bf98efd9e1a",
      "expanded":"a0ab1c2474105059e1b89c01e6c5ab68365bfa0c2ebcf71a52494a280cc958ec"}
fields=("EXPTIME","TEXPTIME","MJD-OBS","ESO QC EXPCOMB LAMBDA","ESO QC EXPCOMB NDET",
        "ESO QC EXPCOMB FWHM NVALID","ESO QC EXPCOMB FWHM MEDIAN","ESO QC EXPCOMB FWHM MAD",
        "ESO TEL AMBI FWHM START","ESO TEL AMBI FWHM END","ESO TEL IA FWHM","ESO OCS SGS FWHM AVG")

def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw

def summary(values):
    med=median(values)
    return dict(min=min(values),median=med,max=max(values),medianAbsoluteDeviation=median(abs(x-med) for x in values))

def parse(directory,record):
    path=directory/record["leaf"]
    if len(checked(path,record["sha256"]))!=record["bytes"]:
        raise ValueError("File size differs")
    h=fits.getheader(path)
    cards={key:h[key] for key in fields if key in h}
    raw={int(key[4:]):h[key] for key in h if re.fullmatch(r"PROV[1-9]\d*",key)}
    idx={int(match[1]) for key in h if (match:=re.fullmatch(r"ESO QC EXPCOMB FWHM([1-9]\d*) X",key))}
    if set(raw)!=set(range(1,len(raw)+1)) or not raw or len(set(raw.values()))!=len(raw):
        raise ValueError("Incomplete or duplicate science provenance")
    if idx!=set(range(1,int(cards["ESO QC EXPCOMB NDET"])+1)):
        raise ValueError("Number of QC widths differs from source roster")
    sources=[]
    for i in sorted(idx):
        x,y=(float(h[f"ESO QC EXPCOMB FWHM{i} {axis}"]) for axis in ("X","Y"))
        cx,cy=(float(h[f"ESO QC EXPCOMB POS{i} {axis}"]) for axis in ("X","Y"))
        if not all(map(isfinite,(x,y,cx,cy))):
            raise ValueError("Nonfinite QC")
        good=min(x,y)>0
        if good and min(cx,cy)<0:
            raise ValueError("A valid width has no measured position")
        sources.append(dict(index=i,xFwhmArcsec=x,yFwhmArcsec=y,x=cx,y=cy,valid=good))
    valid=[s for s in sources if s["valid"]]
    if len(valid)!=int(cards["ESO QC EXPCOMB FWHM NVALID"]):
        raise ValueError("Reported count of valid widths differs")
    widths=[sqrt(d["xFwhmArcsec"]*d["yFwhmArcsec"]) for d in valid]
    return dict(provenance=list(raw.values()),header=cards,sources=sources,
                geometricMeanFwhmArcsec=summary(widths) if widths else None,
                combinedXYFwhmArcsec=summary([s[tag] for tag in ("xFwhmArcsec","yFwhmArcsec") for s in valid])
                                    if widths else None,
                insideSyntheticWidthRange=sum(.8<=x<=1.6 for x in widths))

initial=json.loads(checked(prior/"acquisizione.json",pins["original"]))
extra=json.loads(checked(expanded/"acquisizione.json",pins["expanded"]))
cubes={x["label"]:parse(prior,x) for x in initial}
for row in extra:
    if parse(expanded,row)!=cubes[row["label"]]:
        raise ValueError("Header QC or provenance changed during cutout")
pairs=[]
for a,b in (("A818","A785"),("C003","C037"),("C987","C057")):
    p,q=cubes[a],cubes[b]
    shared=sorted(set(p["provenance"])&set(q["provenance"]))
    pairs.append(dict(labels=[a,b],inputCounts=[len(p["provenance"]),len(q["provenance"])],
                      sharedRawExposures=shared,
                      lengthSeconds=[p["header"]["EXPTIME"],q["header"]["EXPTIME"]],
                      qcWavelengthAngstrom=[p["header"]["ESO QC EXPCOMB LAMBDA"],q["header"]["ESO QC EXPCOMB LAMBDA"]],
                      geometricFwhmMediansArcsec=[p["geometricMeanFwhmArcsec"]["median"],
                                                  q["geometricMeanFwhmArcsec"]["median"]]))
audit=dict(schema="BKL046_30DOR_MUSE_QC_WIDTHS_AND_PROVENANCE_V1",pins=pins,cubes=cubes,pairs=pairs,
           expandedPreservesQcFor=sorted(row["label"] for row in extra),linePSFQualified=False,
           commonKernelQualified=False,nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(audit,indent=2,sort_keys=True,allow_nan=False),file=f)

