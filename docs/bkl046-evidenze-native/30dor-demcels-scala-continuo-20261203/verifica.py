from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    prior=archive/"BKL046-30Dor-DeMCELS-continuo-appaiato-20261203"
    loader=prior/"confronta.py"
    raw=loader.read_bytes()
    if sha256(raw).hexdigest()!="00f7eeb7bec707f21f04ad6f4e0e53024c37161712495910ce6c37d46c6a6b20":
        raise ValueError("Different fixed comparison")
    head,found,_=raw.decode().partition("    results=[]")
    if not found:
        raise ValueError("Comparison loader boundary absent")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(head+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args
    np=loaded["np"]
    rad,clear,flags=loaded["rad"],loaded["clear"],loaded["flags"]
    tiles,pc_names=loaded["tiles"],loaded["pc_names"]
    observations,raw_maps=loaded["observations"],loaded["raw_maps"]
    resolution=loaded["loaded"]["state"]["resolution"]
    x,y=[resolution[key].ravel() for key in ("xx","yy")]
    quadrant=(x>=0).astype(int)+2*(y>=0).astype(int)
    reference=(prior/"riscontro.json").read_bytes()
    if sha256(reference).hexdigest()!="c13b833137be31c4f46f3bce1198c2e7742e07d29b438646ebB4ef678e8001c4".lower():
        raise ValueError("Different reference contrasts")
    rows=json.loads(reference)["rows"]
    result=[]
    for row in rows:
        a,c=row["pair"]
        signals=rad<=row["radius"]
        ring=(rad>=6)&(rad<=8)
        actual={k:observations[k] for k in (*pc_names,*tiles,*row["wfc3"])}
        base=clear&(flags[a]|flags[c])&np.logical_and.reduce([np.isfinite(v) for v in actual.values()])
        common=base&np.logical_and.reduce([np.isfinite(v) for v in raw_maps.values()])
        support_fractions=[float((t&common).sum()/t.sum()) for t in (signals,ring)]
        if not row["passes"] or support_fractions!=row["support"]:
            raise ValueError("Frozen masks differ")
        ap,off=signals&common,ring&common
        for tile in tiles:
            raw_n=raw_maps[tile,"N662"]
            broad=raw_maps[tile,"r"]
            measured=actual[tile]
            target=raw_n-measured
            expected=float(np.mean(measured[ap])-np.median(measured[off]))
            if not np.isclose(expected,row["products"][tile]["continuumSubtracted"]["medianRing"],rtol=0,atol=1e-10):
                raise ValueError("Frozen contrast differs")
            for held in range(4):
                train,test=off&(quadrant!=held),off&(quadrant==held)
                if min(train.sum(),test.sum())<8:
                    raise ValueError("Insufficient annulus training or holdout")
                center=float(np.mean(broad[train]))
                features={"offset":np.ones(len(rad)),"r":broad-center,"x":x,"y":y}
                for model,cols in (("r+offset",("offset","r")),("r+plane",("offset","r","x","y"))):
                    design=np.column_stack([features[k] for k in cols])
                    coeff,_,rank,_=np.linalg.lstsq(design[train],target[train],rcond=None)
                    if rank!=len(cols):
                        raise ValueError("Rank-deficient continuum model")
                    estimate=design@coeff
                    modified=raw_n-estimate
                    contrast=float(np.mean(modified[ap])-np.median(modified[off]))
                    error=target[test]-estimate[test]
                    result.append(dict(pair=row["pair"],radius=row["radius"],wfc3=row["wfc3"],tile=tile,
                                       model=model,heldQuadrant=held,train=int(train.sum()),test=int(test.sum()),
                                       rSlope=float(coeff[1]),holdoutBias=float(np.median(error)),
                                       holdoutP90=float(np.quantile(np.abs(error),.9)),reconstructionContrast=contrast,
                                       publishedContrast=expected))
    report=dict(schema="BKL046_30DOR_DEMCELS_CONTINUUM_HOLDOUT_V1",rows=result,
                referenceSha256=sha256(reference).hexdigest(),apertureExcludedFromTraining=True,
                defaultUnit="published image units",psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for tile in tiles:
        for model in ("r+offset","r+plane"):
            group=[r for r in result if r["tile"]==tile and r["model"]==model]
            print(tile,model,len(group),sum(r["reconstructionContrast"]<0 for r in group),
                  [float(x) for x in np.quantile([r["holdoutP90"] for r in group],[0,.5,1])],
                  [min(r["rSlope"] for r in group),max(r["rSlope"] for r in group)])


if __name__=="__main__":
    main()
