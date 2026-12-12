"""Measure aperture-scale variance and pixel permutation controls on original F06 pairs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
ORIGINAL=HERE.parent/"BKL051-F06-persistenza-pixel-M51-20261204"/"verifica.py"
PIN="c0ee051c38d2c40d7329456668a5135d88d09b5cb7b256fc7c6ed8d5d2537c83"
SHAPES=((1,8),(8,1),(1,32),(32,1),(2,2),(4,4),(8,8),(16,16),(32,32),(64,64))
SEEDS=(9343,11677)

def phases(h,w):
    return sorted({(0,0),(h//2,0),(0,w//2),(h//2,w//2)})

def integral(frame,np):
    table=np.zeros((frame.shape[0]+1,frame.shape[1]+1),dtype=np.float64)
    table[1:,1:]=frame.cumsum(axis=0,dtype=np.float64).cumsum(axis=1,dtype=np.float64)
    return table

def measure(area,bh,bw,np):
    sums,squares=area
    out=[]
    for a,b in phases(bh,bw):
        height=(sums.shape[0]-1-a)//bh
        width=(sums.shape[1]-1-b)//bw
        if height*width<500:
            raise ValueError("Too few nonoverlapping apertures")
        ys=a+np.arange(height+1)*bh
        xs=b+np.arange(width+1)*bw
        grid=sums[np.ix_(ys,xs)]
        blocks=grid[1:,1:]-grid[:-1,1:]-grid[1:,:-1]+grid[:-1,:-1]
        sq=squares[ys[-1],xs[-1]]-squares[a,xs[-1]]-squares[ys[-1],b]+squares[a,b]
        total=grid[-1,-1]-grid[-1,0]-grid[0,-1]+grid[0,0]
        pixels=height*width*bh*bw
        pixel=float((sq-total*total/pixels)/(pixels-1))
        aperture=float(np.var(blocks,ddof=1,dtype=np.float64))
        if not (pixel>0 and np.isfinite(aperture)):
            raise ValueError("Invalid pairwise noise estimate")
        out.append(dict(offset=[a,b],blocks=height*width,ratio=aperture/(pixel*bh*bw),
                        semivariancePerPixelAdu2=pixel/2))
    return out


def pair_report(name,keys,difference,index,np):
    shuffled=[]
    for k in SEEDS:
        rng=np.random.default_rng(k+index)
        copy=difference.ravel().copy()
        rng.shuffle(copy)
        shuffled.append(copy.reshape(difference.shape))
    areas=[(integral(item,np),integral(item*item,np)) for item in (difference,*shuffled)]
    data={}
    for h,w in SHAPES:
        obs=measure(areas[0],h,w,np)
        bench=[measure(control,h,w,np) for control in areas[1:]]
        data[f"{h}x{w}"]=dict(observed=obs,permuted=bench)
    return dict(group=name,inputs=keys,byShape=data)

def main():
    report=Path(sys.argv[1]).resolve()
    raw=ORIGINAL.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Frozen earlier XISF reader harness differs")
    text=raw.decode("utf-8-sig")
    before='    out={}\n    all_seen=set()'
    into='            moment=(difference*difference*.5).astype(np.float32)'
    tail='    data=dict(schema="BKL051_F06_M51_DISJOINT_PAIR_PIXEL_TAIL_V1"'
    if any(text.count(mark)!=1 for mark in (before,into,tail)):
        raise ValueError("Fixed XISF harness boundary differs")
    text=text.replace(before,'    out={}\n    variance_pairs=[]\n    all_seen=set()')
    text=text.replace(into,'            variance_pairs.append(pair_report(name,keys,difference,len(variance_pairs),np))\n'+into)
    text=text.replace(tail,'    write_variance_results(report,variance_pairs,np,len(all_seen),groups)\n    return\n'+tail)
    sys.argv=[str(ORIGINAL),str(report)]
    exec(compile(text,str(ORIGINAL),"exec"),{"__name__":"__main__","__file__":str(ORIGINAL),
         "pair_report":pair_report,"write_variance_results":write_variance_results})

def write_variance_results(report,rows,np,count,groups):
    if count!=60 or len(rows)!=30:
        raise ValueError("Incomplete frozen population")
    summaries={}
    for group,metadata in groups.items():
        subset=[row for row in rows if row["group"]==group]
        measures={}
        for shape in subset[0]["byShape"]:
            observed=[p["ratio"] for row in subset for p in row["byShape"][shape]["observed"]]
            permuted=[p["ratio"] for row in subset for ctl in row["byShape"][shape]["permuted"] for p in ctl]
            measures[shape]=dict(observedMedian=float(np.median(observed)),observedMin=float(min(observed)),
                                 observedMax=float(max(observed)),permutedMedian=float(np.median(permuted)),
                                 permutedMin=float(min(permuted)),permutedMax=float(max(permuted)))
        summaries[group]=dict(filter=metadata["filter"],kind=metadata["frameKind"],measures=measures)
    result=dict(schema="BKL051_F06_M51_APERTURE_VARIANCE_V1",pinnedFrameReaderHarnessSha256=PIN,frameCount=count,
                framePairs=rows,summary=summaries,shapes=SHAPES,permutationSeeds=SEEDS,
                phaseCountsAreNotIndependent=True, scienceCalibrationsQualified=False,
                nativeExecutions=0,scientificClosures=0)
    encoded=json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)

if __name__=="__main__":
    main()
