from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import median
from collections import Counter
import json,math,sys

PINS={
 "uncertainty":"182de4df0097ce682072072aa40be4b31c1a63c0e3e93026f870e5dbc0028104",
 "photometry":"f6b63c3f8fa5e7149cbcb6ba50c113d14dfd9f23515a32511d15db7a07956044",
 "epoch":"5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
}
COHORTS=(
 ("visite-11907","9e6902c9f5ac8672f851bc64524272744205a1ef408286c8baee4a8c6bde8019",
   "afa982258831b8a0b060581062ff0a28071e9d889a096df715535068dc27f3f6"),
 ("replica-epoche","cd532c4f14609939a53c36ed4763ca28d684d745d408e5d627ef5f2a55bba090",
   "9557d5bb438df263f624a95a2bdabac8822dc195080992005cf8812e7e0879d9"),
 ("11907-censimento","229491f064feec06e5cef1cc01605fa89bbb3755839af082def9bc794d10eb5b",
   "0b16f9a4700b03733e172bd6ccbc8b3e4de301404a772a223cd8a4ace06e72fe"),
)
BINS=(2,10,50)
REFS=("PFLTFILE","DFLTFILE","LFLTFILE","IMPHTTAB","DARKFILE","BIASFILE","BPIXTAB")

def sha(payload):
    return sha256(payload).hexdigest()

def pin(path,digest):
    raw=path.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f"Input fingerprint differs: {path}")
    return raw

def freeze(path,data):
    raw=(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as f:
            f.write(raw)
    return sha(raw)

def main():
    root,vol,deps,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    from astropy.io import fits
    base=json.loads(pin(vol/"BKL046-WFC3-GRW70-incertezza-v1"/"riscontro.json",PINS["uncertainty"]))
    phot=json.loads(pin(vol/"BKL046-WFC3-GRW70-riscontro-throughput-v1"/"riscontro.json",PINS["photometry"]))
    epoch=json.loads(pin(vol/"BKL046-WFC3-GRW70-correzione-epoca-v1"/"riscontro.json",PINS["epoch"]))
    spec=dict(schema="BKL046_WFC3_GRW70_DETECTOR_POSITION_CONTROLS_V1",axis="FILTER_COLOR/2",
              inputs=PINS,cohorts=COHORTS,pairedDistanceUpperLimitsPx=BINS,
              referenceKeywords=REFS,normalizedCut=3,positions="One-based physical chip coordinates from frozen centroid and signed LTV.",
              samePosition="Both filters in the color must be within the same threshold. Reference identity checked separately.",
              interpretation="Association with positions and calibration references only. No fit and no causal inference.")
    proto=freeze(root/"protocollo.json",spec)
    ctrl={}
    entries={}
    for label,capture,measurement in COHORTS:
        d=vol/f"BKL046-WFC3-GRW70-{label}-v1"
        record=json.loads(pin(d/"acquisizione.json",capture))
        frozen=json.loads(pin(d/"riscontro-centro.json",measurement))
        for r in record["records"]:
            for e in r["entries"]:
                leaf=e["file"]
                if leaf in entries:
                    raise ValueError("Overlapping inputs")
                entries[leaf]=(d/"source"/leaf,e["sha256"])
        for row in frozen["rows"]:
            leaf=row["file"]
            if leaf in ctrl:
                raise ValueError("Overlapping measured inputs")
            ctrl[leaf]=row
    positions={}
    for row in phot["transforms"]:
        leaf=row["file"]
        saved=ctrl[leaf]
        with fits.open(BytesIO(pin(*entries[leaf]))) as image:
            h=image[0].header
            chip=row["chip"]
            sci,=[e for e in image if e.name=="SCI" and e.header["CCDCHIP"]==chip]
            p=sci.header
            if (h["ROOTNAME"].lower()+"_flc.fits",h["PROPOSID"],h["FILTER"],h["EXPSTART"],chip)!=(
                    leaf,11907,row["band"],row["mjd"],saved["chip"]):
                raise ValueError(f"Exposure identity differs: {leaf}")
            sx,sy=(float(p[k]) for k in ("LTV1","LTV2"))
            if max(sx,sy)>0 or not (sx.is_integer() and sy.is_integer()) or (
                    float(p.get("LTM1_1",1))!=1 or float(p.get("LTM2_2",1))!=1):
                raise ValueError("Detector coordinates require different transform")
            x,y=saved["centerXY"]
            subarray=[sci.shape[1],sci.shape[0]]
            refs={k:h.get(k) for k in REFS}
            positions[saved["visit"],row["band"]]=dict(file=leaf,physicalCenter=[x+1-sx,y+1-sy],
                   chip=chip,dither=saved["dither"],mjd=row["mjd"],aperture=h["APERTURE"],
                   readout=h["CCDAMP"],shape=subarray,exptime=h["EXPTIME"],references=refs)
    if len(positions)!=24:
        raise ValueError("Exposure count differs")
    residuals={(r["visit"],r["radiusPx"],r["color"]):r["epochResidualMmag"]["official"] for r in epoch["rows"]}
    rows=[]
    for r in base["withinChipVisitComparisons"]:
        ids=r["visits"]
        bands=r["color"].split("-")
        ds={}
        files={}
        changed={}
        same_dither={}
        for b in bands:
            p,q=(positions[v,b] for v in ids)
            if p["chip"]!=q["chip"] or p["chip"]!=r["chip"]:
                raise ValueError("Chip mismatch in pair")
            ds[b]=math.dist(p["physicalCenter"],q["physicalCenter"])
            files[b]=[p["file"],q["file"]]
            changed[b]=[k for k in REFS if p["references"][k]!=q["references"][k]]
            same_dither[b]=p["dither"]==q["dither"]
        gap=abs(median(positions[ids[0],b]["mjd"] for b in bands)-median(positions[ids[1],b]["mjd"] for b in bands))
        d=abs(residuals[ids[0],r["radiusPx"],r["color"]]-residuals[ids[1],r["radiusPx"],r["color"]])
        if abs(d-r["deltaMmag"])>1e-10:
            raise ValueError("Residual did not replay")
        dist=max(ds.values())
        bucket=next((f"atMost{limit}px" for limit in BINS if dist<=limit),"over50px")
        rows.append(dict(r,detectorSeparationPx=ds,largestSeparationPx=dist,distanceBucket=bucket,
                         sameNominalDither=all(same_dither.values()),mjdSeparationDays=gap,
                         sameFlatReferences=not any(k in ("PFLTFILE","DFLTFILE","LFLTFILE") for ks in changed.values() for k in ks),
                         changedCalibrationReferences=changed,exposures=files))
    counts=Counter(r["distanceBucket"] for r in rows)
    exceed=Counter(r["distanceBucket"] for r in rows if r["deltaOverEstimate"]["medianSector"]>3)
    flat=Counter("identical" if r["sameFlatReferences"] else "changed" for r in rows)
    summary=dict(comparisons=len(rows),distanceCounts=counts,above3ByDistance=exceed,flatReferenceCounts=flat,
                 above3SameFlat=sum(r["sameFlatReferences"] and r["deltaOverEstimate"]["medianSector"]>3 for r in rows),
                 sameNominalDither=sum(r["sameNominalDither"] for r in rows))
    result=dict(protocolSha256=proto,summary=summary,exposures=list(positions.values()),rows=rows,
                scientificClosures=0,nativeExecutions=0)
    print(freeze(out,result),json.dumps(summary,sort_keys=True),flush=True)
if __name__=="__main__":
    main()
