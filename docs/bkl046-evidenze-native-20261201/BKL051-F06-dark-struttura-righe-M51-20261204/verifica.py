"""Check whether an October bias row pattern recurs in independent September darks."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
WORK=HERE.parent
DARK=WORK/"BKL051-F06-dark-abbinati-settembre-M51-20261204"
BIAS=WORK/"BKL051-F06-bias-anomalo-M51-20261204"
PINS={"darkCode":"00307d090fbab4e3e1c5a78fcf3df1281b5a1ee93aaffbfb8da04d775a234206",
      "darkReport":"7797116fa5195d6543194c58433363f62028dbb15d299f15f6b3c5bc52d63ab5",
      "biasCode":"ed14a0b9b02bd86c86bebb1ff98f0027df0c95d16072acd19f61b98049ad948c",
      "biasReport":"758780ff6b855949307e7ca856e1a351560335b0511afd1366fef0520ca6298d"}
PHASES=((0,0),(0,32),(32,0),(32,32))
EDGE=64

def read(file,key):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw

def row_offsets(frame):
    row=frame.mean(axis=1)
    return row-row.mean()

def block_ratio(frame,np):
    ratios=[]
    for a,b in PHASES:
        h,w=(frame.shape[0]-a)//EDGE,(frame.shape[1]-b)//EDGE
        crop=frame[a:a+h*EDGE,b:b+w*EDGE]
        pooled=crop.reshape(h,EDGE,w,EDGE).mean(axis=(1,3),dtype=np.float64)
        ratios.append(float(np.var(pooled,ddof=1)*EDGE**2/np.var(crop,ddof=1)))
    return ratios

def measure(frame,template,np):
    row=row_offsets(frame)
    scale=float(np.sqrt(row@row)*np.sqrt(template@template))
    if not scale>0:
        raise ValueError("Degenerate row profile")
    energy=float(row@row)
    result=dict(rowProfileRmsAdu=float(np.std(row,ddof=1)),
                matchedBiasProfileAmplitude=float((row@template)/(template@template)),
                matchedBiasProfileCorrelation=float((row@template)/scale),
                rowFractionVariance=float((frame.shape[1]*energy)/np.sum((frame-frame.mean())**2)),
                top64MedianAdu=float(np.median(row[:64])),
                bottom64MedianAdu=float(np.median(row[-64:])),
                block64VarianceRatios=block_ratio(frame,np))
    return result

def get_bias_profile(scratch):
    source=read(BIAS/"verifica.py","biasCode").decode("utf-8-sig")
    boundary='    reference=[key for key in sorted(selected) if key not in PAIR]'
    if source.count(boundary)!=1:
        raise ValueError("Pinned bias read boundary changed")
    source=source.replace(boundary,
        '    save_profile(row_profile(full[PAIR[0]].astype(np.float64)-full[PAIR[1]]))\n    return\n'+boundary)
    out=[]
    argv=sys.argv
    try:
        sys.argv=[str(BIAS/"verifica.py"),str(scratch)]
        exec(compile(source,str(BIAS/"verifica.py"),"exec"),
             {"__name__":"__main__","__file__":str(BIAS/"verifica.py"),"save_profile":out.append,"row_profile":row_offsets})
    finally:
        sys.argv=argv
    [profile]=out
    archived=json.loads(read(BIAS/"riscontro.json","biasReport"))["excursionPairDetails"]
    if abs(float(__import__("numpy").median(profile[:64]))-archived["rowOffsetsFirst64MedianAdu"])>1e-10:
        raise ValueError("Archived bias profile changed")
    return profile

def main():
    report=Path(sys.argv[1])
    template=get_bias_profile(report)
    src=runpy.run_path(str(DARK/"verifica.py"))
    assert read(DARK/"verifica.py","darkCode")
    expected=json.loads(read(DARK/"riscontro.json","darkReport"))["byFilter"]
    records=[json.loads(line) for line in src["pinned"](src["INVENTORY"],"inventory").splitlines() if line.strip()]
    options=[r for r in records if all(r["keywords"].get(k)==[v] for k,v in src["CAMERA"].items())]
    if len(options)!=20:
        raise ValueError("Original September dark count differs")
    from decimal import Decimal
    import numpy as np
    groups=[]
    for group in expected:
        exposure=Decimal(group["exposureSeconds"])
        files=sorted((r for r in options if Decimal(r["keywords"]["EXPTIME"][0])==exposure),
                     key=lambda r:r["keywords"]["DATE-OBS"][0])
        if len(files)!=5:
            raise ValueError("Frozen group differs")
        frames=[]
        for row,prior in zip(files,group["sourceFrames"],strict=True):
            image,pin=src["decode"](row,np)
            if pin!=prior["sha256"] or row["headerSha256"]!=prior["headerSha256"]:
                raise ValueError("Archived frame digest differs")
            frames.append(image)
        pairs=[]
        for i,j in combinations(range(5),2):
            d=frames[i].astype(np.float64)-frames[j]
            pairs.append(dict(pair=[f"D{i+1}",f"D{j+1}"],disjointMainDesign=(i,j) in ((0,1),(2,3)),
                              **measure(d,template,np)))
        by_frame=[]
        for i,frame in enumerate(frames):
            ref=np.median(np.stack([other for j,other in enumerate(frames) if j!=i]),axis=0)
            by_frame.append(dict(frame=f"D{i+1}",**measure(frame-ref,template,np)))
        groups.append(dict(filter=group["filter"],exposureSeconds=group["exposureSeconds"],
                           frameHashes=[item["sha256"] for item in group["sourceFrames"]],pairs=pairs,byFrame=by_frame))
    result=dict(schema="BKL051_F06_M51_DARK_COMPARISON_OCTOBER_BIAS_PROFILE_V1",pins=PINS,
                originalDarkFrames=20,independentDarkPairs=8,allPairCombinations=40,groups=groups,
                sameCameraSerialAttested=False,transferQualified=False,physicalCauseEstablished=False,
                nativeExecutions=0,scientificClosures=0)
    payload=json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(payload)

if __name__=="__main__":
    main()
