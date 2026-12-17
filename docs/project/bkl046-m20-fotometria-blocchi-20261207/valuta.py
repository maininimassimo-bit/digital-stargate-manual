"""Characterize M20 inter-epoch rank stability using paired spatial blocks."""

from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


BASE="BKL046-M20-Fotometria-Interepoca-20261207"
DRIVER="e361e9b9215502551c69f3cc957f33702d351e6fda379af9b9fb9523fd83646c"
REPORT="1ccd8d1a9aaf66e87c1ebbcefbd62f42dcfc6e1fb5bbff50d513b783de999b41"
LABELS=("NB659","ZTF2018","ZTF2019","SHASSA")
DRAWS=1024
SEED=460328


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, digest):
    raw=Path(path).read_bytes()
    need(sha256(raw).hexdigest()==digest,str(path))
    return raw


def verify_blocks(np, values, pixels, groups, sink):
    pairs=tuple(combinations(range(4),2))
    names=["/".join((LABELS[a],LABELS[b])) for a,b in pairs]+["NB659/ZTF_2019_minus_2018"]

    def score(data):
        ranked=[]
        for column in data.T:
            _, index, multiplicity=np.unique(column,return_inverse=True,return_counts=True)
            ranked.append((np.cumsum(multiplicity)-(multiplicity+1)/2)[index])
        correlation=np.corrcoef(ranked)
        return np.array([correlation[a,b] for a,b in pairs]+[correlation[0,2]-correlation[0,1]])

    def serialize(values):
        return {key:float(v) for key,v in zip(names,values,strict=True)}

    need(values.shape==(250,4) and pixels.shape==(250,2) and len(groups)==len(pixels)
         and np.isfinite(values).all(),"Expected held sample")
    baseline=score(values)
    rng=np.random.default_rng(SEED)
    by_size={}
    for width in (4,8,12):
        grid_specs={}
        for dx,dy in ((0,0),(width//2,0),(0,width//2),(width//2,width//2)):
            _, block=np.unique((pixels+np.array((dx,dy)))//width,axis=0,return_inverse=True)
            members=[np.flatnonzero(block==i) for i in range(int(block.max())+1)]
            size=len(members)
            origin=f"{dx},{dy}"
            if size<6:
                grid_specs[origin]=dict(blocks=size,status="INSUFFICIENT_BLOCKS")
                continue
            omit=np.array([score(values[block!=i]) for i in range(size)])
            boot=[]
            for draw in rng.integers(0,size,size=(DRAWS,size)):
                sample=np.concatenate([members[i] for i in draw])
                boot.append(score(values[sample]))
            boot=np.array(boot)
            need(np.isfinite(boot).all(),"Degenerate block replicate")
            quantiles=np.percentile(boot,[2.5,50,97.5],axis=0)
            grid_specs[origin]=dict(blocks=size,status="COMPUTED",
                minPixels=min(map(len,members)), maxPixels=max(map(len,members)),
                bootstrap2_5=serialize(quantiles[0]),bootstrapMedian=serialize(quantiles[1]),
                bootstrap97_5=serialize(quantiles[2]),deleteBlockMin=serialize(omit.min(axis=0)),
                deleteBlockMax=serialize(omit.max(axis=0)))
        by_size[str(width)]=grid_specs
    sink.update(pairedPixels=len(pixels), baseline=serialize(baseline),
                heldResidualSha256=sha256(values.astype("<f8",copy=False).tobytes()).hexdigest(),
                skyPixelAndQuadrantSha256=sha256(np.column_stack((pixels,groups)).astype("<i8").tobytes()).hexdigest(),
                blocks=by_size, heldResiduals=[dict(pixel=pixel.tolist(),quadrant=int(group),residuals=seq.tolist())
                    for pixel,group,seq in zip(pixels,groups,values,strict=True)])


def main(root,work,assets,archive):
    base=root/BASE
    source=pinned(base/"confronta.py",DRIVER).decode("utf8")
    previous=json.loads(pinned(base/"riscontro.json",REPORT))
    hook="        report[mode]=dict(folds=folds,models=scores)"
    need(source.count(hook)==1,"Changed original fit interface")
    snippet=("        if mode=='MAGZP_relative_background':\n"
             "            verify_blocks(np,residuals['plane+r+i'],pixels,groups,sink)\n")
    sink={}
    context=dict(__name__="m20_residual_blocks",verify_blocks=verify_blocks,sink=sink)
    exec(compile(source.replace(hook,snippet+hook),str(base/"confronta.py"),"exec"),context)
    replay=context["main"](root,work,assets,archive)
    need(replay==previous and sink["pairedPixels"]==250,"Original annual stack was not reproduced")
    return dict(schema="BKL046_M20_4ARCSEC_INTEREPOCH_BLOCK_STABILITY_V1",
                inputDriverSha256=DRIVER,inputReportSha256=REPORT,baselineReproduced=True,
                bands=list(LABELS),seed=SEED,replicatesPerOrigin=DRAWS,
                angularTargetFwhmArcsec=4,model="held plane+r+i, MAGZP and within-epoch background offsets",
                resamplingRefitsModels=False,confidenceAcrossFieldsEstablished=False,
                scientificClosures=0,nativeExecutions=0,result=sink)


if __name__=="__main__":
    report=main(*(Path(arg) for arg in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")