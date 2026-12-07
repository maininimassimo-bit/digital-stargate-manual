"""Compare paired held-prediction errors by resampling spatially grouped bins."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
PIN="7a0e37bf234eace65df60305f5b4458109ce35c08be5ee0f900d4416088d5d3c"
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np


def rank(x):
    _,index,counts=np.unique(x,return_inverse=True,return_counts=True)
    return (np.cumsum(counts)-(counts+1)/2)[index]


def score(y,a,b):
    if min(np.std(y),np.std(a),np.std(b))==0:
        return None
    r=[np.corrcoef(rank(y),rank(m))[0,1] for m in (a,b)]
    rms=[np.sqrt(np.mean((m-y)**2)) for m in (a,b)]
    return [float(r[1]-r[0]),float(rms[1]-rms[0])]


def main(output):
    raw=(HERE/"riscontro.json").read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Held predictions have changed")
    source=json.loads(raw)
    apertures=source["pairedApertures"]
    names=list(apertures)
    records=[row for cube in names for row in apertures[cube]]
    groups=np.array([i for i,cube in enumerate(names) for _ in apertures[cube]])
    target=np.array([r["nb659Adu"] for r in records])
    features=np.array([r["predictors"] for r in records])
    pixels=np.array([[r["row"]//20,r["column"]//20] for r in records])
    sky=np.array([[r["ra"],r["dec"]] for r in records])
    sky=(sky-[270.9057,-24.3816])*[3600*np.cos(np.deg2rad(-24.3816)),3600]
    distance=np.linalg.norm(sky[:,None,:]-sky[None,:,:],axis=2)
    result={}
    for i,cube in enumerate(names):
        held=groups==i
        train=(~held)&(np.min(distance[:,held],axis=1)>=8.)
        stats=source["folds"][cube]
        if stats["heldBins"]!=int(held.sum()) or stats["trainBins"]!=int(train.sum()):
            raise ValueError("Held and training sample changed")
        p=(sky-sky[train].mean(axis=0))/sky[train].std(axis=0)
        f=(features-features[train].mean(axis=0))/features[train].std(axis=0)
        common=np.column_stack((np.ones(len(records)),p,f[:,0]))
        fitted=[]
        for k,name in ((1,"halpha"),(2,"tripletB")):
            design=np.column_stack((common,f[:,k]))
            coeff=np.linalg.lstsq(design[train],target[train],rcond=None)[0]
            fitted.append(design[held]@coeff)
            corr=np.corrcoef(rank(target[held]),rank(fitted[-1]))[0,1]
            rms=np.sqrt(np.mean((fitted[-1]-target[held])**2))
            if not (abs(corr-stats["models"][name]["spearman"])<1e-13
                    and abs(rms-stats["models"][name]["rmsAdu"])<1e-8):
                raise ValueError("Original held prediction is not reproduced")
        y=target[held]
        xy=pixels[held]
        baseline=score(y,*fitted)
        grids={}
        for width in (2,4,6):
            grids[str(width)]={}
            for dx,dy in ((0,0),(width//2,0),(0,width//2),(width//2,width//2)):
                origin=f"{dx},{dy}"
                _,block=np.unique((xy+[dx,dy])//width,axis=0,return_inverse=True)
                members=[np.flatnonzero(block==j) for j in range(int(block.max())+1)]
                if len(members)<6:
                    grids[str(width)][origin]=dict(status="INSUFFICIENT_BLOCKS",blocks=len(members))
                    continue
                rng=np.random.default_rng(4606523+100*i+width+10*dx+dy)
                distribution=[]
                for draw in rng.integers(0,len(members),size=(1024,len(members))):
                    indexes=np.concatenate([members[j] for j in draw])
                    value=score(y[indexes],*(p[indexes] for p in fitted))
                    if value is not None:
                        distribution.append(value)
                if len(distribution)<1000:
                    raise ValueError("Too many degenerate block estimates")
                grids[str(width)][origin]=dict(status="COMPUTED",blocks=len(members),
                    usableReplicates=len(distribution),q025Q50Q975=np.percentile(distribution,[2.5,50,97.5],axis=0).tolist())
        result[cube]=dict(heldBins=int(held.sum()),baseline=baseline,grids=grids)
    report=dict(schema="BKL046_M8_MUSE_VPHAS_HELD_BLOCK_STABILITY_V1",sourceSha256=PIN,draws=1024,
                columns=["tripletMinusHalphaSpearman","tripletMinusHalphaRmsAdu"],
                widthsNativeBins=[2,4,6],nominalBinWidthArcsec=4,resamplingRefitsModels=False,
                absoluteDiffuseCalibrationAccepted=False,nativeExecutions=0,scientificClosures=0,byCube=result)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
