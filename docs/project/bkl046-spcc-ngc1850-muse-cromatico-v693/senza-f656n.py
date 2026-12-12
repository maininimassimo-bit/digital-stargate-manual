"""Test visit and instrument colour differences after cancellation of F656N."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys

PINS={
    "lines":"e5137ad1bc54d14526f775698bffe39ca45adb4286e2b63201cf56c97dc035a3",
    "visit":"52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d",
    "psf":"01c4af50bf7f3ca25a5b094df4d3e0c6e44cfbb0de36297828d5b1dd5e6a4b4a",
    "hst":"ebf96f13ec2cdcd99cff5c8076ae3134526d0ddbf7b9805e6bd5ba45a89112a0",
    "catalog":"9b99a6e835dc3a09b3caac0ac508c920045d3976f1318a70ca54d90cdf5c56c4",
}


def pinned(path,name):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def by_epoch(report):
    target=report["star"]
    ref=report["reference"]
    visits=report["rawFluxCounts"]
    output={}
    for product,stars in visits.items():
        if product==ref:
            continue
        models={}
        for model in stars[target]:
            def individual(sid):
                first=stars[sid][model]
                last=visits[ref][sid][model]
                return {
                    band:math.log(first[band]["full"]/last[band]["full"])
                    for band in ("F502N","F656N","F673N")
                }
            a=individual(target)
            controls=[individual(sid) for sid in stars if sid!=target]
            if len(controls)!=5:
                raise ValueError("Unexpected control panel")
            d={band:a[band]-statistics.mean(c[band] for c in controls) for band in a}
            blue=d["F502N"]-d["F656N"]
            red=d["F673N"]-d["F656N"]
            independent=d["F673N"]-d["F502N"]
            if abs(independent-(red-blue))>1e-14:
                raise ValueError("F656N cancellation failed")
            models[model]=dict(f673OverF502=math.expm1(independent),f673OverF656=math.expm1(red),
                               f502OverF656=math.expm1(blue))
        output[product]=models
    return output


def quotient(a,b):
    if a.keys()!=b.keys():
        raise ValueError("Unmatched configurations")
    return {k:a[k]/b[k] for k in a}


def between_instruments(hst,visits,combined):
    red,blue=hst["F673N"],hst["F502N"]
    h=quotient(red["hst"],blue["hst"])
    g=red["gaia"]/blue["gaia"]
    result={}
    for label,table,key in (("singleVisit",visits,"pairByModel"),("combined",combined,"psf")):
        m=quotient(table["F673N"][key],table["F502N"][key])
        extrema=[x/y-1 for x in h.values() for y in m.values()]
        result[label]=dict(muse=m,hstOverMuseMinusOne=[min(extrema),max(extrema)])
    return dict(hst=h,gaia=g,**result)


def catalog(path,target):
    text=pinned(path,"catalog").decode()
    data=text[text.index("_r\trecno"):].splitlines()
    rows=[row for row in csv.DictReader(io.StringIO("\n".join(data)),delimiter="\t")
          if (row.get("GaiaEDR3") or "").strip()==target]
    row,=rows
    if row["sp"].strip()!="*":
        raise ValueError("No spectral flag")
    return dict(id=int(row["Id"]),table="J/MNRAS/518/1505/ngc1850",
                distanceArcsec=float(row["_r"]),gaia=row["GaiaEDR3"].strip(),
                position=[float(row["RAJ2000"]),float(row["DEJ2000"])],
                f656n=float(row["F656n"]),f656nSigma=float(row["e_F656n"]),
                spectrumFlag=row["sp"].strip())


def main(root,work):
    data={
        key:json.loads(pinned(root/f"BKL046-SPCC-NGC1850-MUSE-{leaf}/riscontro.json",key))
        for key,leaf in (("lines","righe-v689"),("visit","colori-epoca-v687"),
                         ("psf","PSF-v685"),("hst","rapporti-v684"))
    }
    rec=catalog(work/"catalogo-kamann.tsv",data["lines"]["star"])
    print(json.dumps(dict(schema="BKL046-MUSE-F673N-F502N-v693",pins=PINS,
                          targetCatalog=rec,reference=data["lines"]["reference"],
                          epochs=by_epoch(data["lines"]),
                          instruments=between_instruments(data["hst"]["comparisons"],
                              data["visit"]["comparison"],data["psf"]["comparison"]),
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
