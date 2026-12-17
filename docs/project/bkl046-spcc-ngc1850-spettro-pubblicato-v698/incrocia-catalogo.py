"""Cross-check HST neighbours against a separately reduced stellar catalogue."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

CATALOG="9b99a6e835dc3a09b3caac0ac508c920045d3976f1318a70ca54d90cdf5c56c4"
HST="8eeeec9f8ade1b010dc6a03f1744b2a8bfdaae8839ca10afc6d4f40237e7e7cf"
TARGET="4661271076597871488"
MATCH=.09


def pinned(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def catalogue(path,pin,source):
    text=pinned(path,pin).decode()
    lines=text[text.index("_r\trecno"):].splitlines()
    rows=[]
    for row in csv.DictReader(io.StringIO("\n".join(lines)),delimiter="\t"):
        if (row.get("Id") or "").strip().isdigit():
            rows.append(row)
    target,=[row for row in rows if row["GaiaEDR3"].strip()==source]
    return rows,target


def nearest(offset,rows,origin):
    ra=float(origin["RAJ2000"])
    dec=float(origin["DEJ2000"])
    return min((math.hypot((float(row["RAJ2000"])-ra)*3600*math.cos(math.radians(dec))-offset[0],
                           (float(row["DEJ2000"])-dec)*3600-offset[1]),int(row["Id"]),row)
               for row in rows if row is not origin)


def describe(record,target,dist):
    mag=(record.get("F656n") or "").strip()
    if not mag:
        photometry=None
    else:
        m=float(mag)
        tm=float(target["F656n"])
        err=math.hypot(float(record["e_F656n"]),float(target["e_F656n"]))
        flux=10**(-.4*(m-tm))
        photometry=dict(mag=m,relativeFlux=flux,
                        diagonalRelativeFluxSigma=.4*math.log(10)*flux*err)
    return dict(id=int(record["Id"]), matchSeparationArcsec=dist,
                spectrumFlag=(record.get("sp") or "").strip()=="*",
                photometry=photometry)


def compare(images,rows,target):
    matches=[]
    for entry in images["crossBandMatches"]:
        if entry["filters"]!=["F502N","F673N"]:
            continue
        a,b=entry["first"]["offsetArcsec"],entry["second"]["offsetArcsec"]
        offset=[(x+y)/2 for x,y in zip(a,b,strict=True)]
        d, _, rec=nearest(offset,rows,target)
        band656=[s for s in images["images"]["F656N"]["candidates"]
                 if math.dist(s["offsetArcsec"],offset)<=MATCH]
        if len(band656)>1:
            raise ValueError("Ambiguous F656N match")
        matches.append(dict(radiusArcsec=math.hypot(*offset), offsetArcsec=offset,
                            independentCatalogue=describe(rec,target,d) if d<=MATCH else None,
                            hstF656NApertureRatio=band656[0]["relativeToTargetAperture"] if band656 else None))
    event,=[s for s in images["images"]["F656N"]["candidates"] if s["relativeToTargetAperture"]>1]
    d, _, rec=nearest(event["offsetArcsec"],rows,target)
    return sorted(matches,key=lambda x:x["radiusArcsec"]), dict(
        offsetArcsec=event["offsetArcsec"],hstApertureRatio=event["relativeToTargetAperture"],
        nearestCatalog=describe(rec,target,d),matchWithinTolerance=d<=MATCH)


def compare_pair(root,work,target):
    _,ref=catalogue(work/"catalogo-seconda-stella.tsv",
                    "8cb5ae9451b9957fd76d8731273148f5423919460e15328444e1ba3dc1ce8093",
                    "4661271072268077952")
    m=describe(target,ref,0)["photometry"]
    p=root/"BKL046-SPCC-WFC3-conteggi-v667/riscontro.json"
    hst=json.loads(pinned(p,"2f1d3530cdb745aaea3554b26b4235b2543c02ee6dec77c98626d9fe7c880bcd"))
    ngc,=[f for f in hst["fields"] if f["field"]=="ngc1850"]
    a,b=(ngc["measurements"][sid]["F656N"] for sid in ("4661271072268077952",TARGET))
    return dict(authorIds=[int(target["Id"]),int(ref["Id"])],catalogueRatio=m["relativeFlux"],
                catalogueDiagonalSigma=m["diagonalRelativeFluxSigma"],
                aperture3Pixels=b["rateElectronsPerSecond"]/a["rateElectronsPerSecond"],
                aperture5Pixels=b["largeApertureElectronsPerSecond"]/a["largeApertureElectronsPerSecond"])


def main(root,work):
    path=root/"BKL046-SPCC-NGC1850-MUSE-cromatico-v693/catalogo-kamann.tsv"
    rows,target=catalogue(path,CATALOG,TARGET)
    hst_path=root/"BKL046-SPCC-NGC1850-HST-vicine-v691/riscontro.json"
    hst=json.loads(pinned(hst_path,HST))
    neighbours,event=compare(hst,rows,target)
    metadata=pinned(work/"catalogo-relazione617.html",
                    "425372e59fae5770a40b56ffbbdffda80e99b600ea7fe6028e9ca0431c8dfdcc")
    file="ngc1850id000000617.fits"
    if file.encode() not in metadata or b"recno=338" not in metadata:
        raise ValueError("Spectrum metadata disagree")
    print(json.dumps(dict(schema="BKL046-NGC1850-catalogue-neighbours-v698",
                          sourceCountInCone=len(rows),target=describe(target,target,0),
                          toleranceArcsec=MATCH,neighbours=neighbours,
                          isolatedHstF656NPeak=event,pairPhotometry=compare_pair(root,work,target),
                          authorSpectrum=dict(file=file,cdsRow=338,bytesVerified=False),
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
