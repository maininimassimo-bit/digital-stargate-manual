import hashlib
import json
from pathlib import Path
import sys


LOADER = "2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea"
REPORT = "aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890"


def pinned(path, digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Different source: {path.name}")
    return raw


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    previous=archive/"BKL046-N11B-ACS-allineamento-visite-20261203"
    loader=previous/"verifica.py"
    source=pinned(loader,LOADER).decode()
    report=json.loads(pinned(previous/"riscontro.json",REPORT))
    load_images,middle=source.split("    def highpass(image,mask):",1)
    sky_field='    sky,clear=loaded["loaded"]["grids"]["N11B"]'
    _,sample_grid=middle.split(sky_field,1)
    sample_grid,_=sample_grid.split("    rows=[]",1)
    shift=report["shiftReferencePixels"]
    code=(load_images+f"    shift=np.asarray({shift!r})\n"+sky_field+sample_grid+"    return locals()\n")
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(code,str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args

    np=loaded["np"]
    visit=[loaded["predictions"][name,aligned] for name,aligned in (("01",False),("02",True))]
    records=[]
    # Shared random weights keep visit-to-visit comparisons paired.
    for prior in report["contrasts"]:
        radius=prior["radius"]
        common=loaded["common"]
        on=common&(loaded["rad"]<=radius)
        off=common&loaded["ring"]
        combined=on|off
        select=on[combined]
        coords=np.stack((loaded["rx"][combined],loaded["ry"][combined]),axis=1)
        values=np.stack([image[combined] for image in visit])
        ordered_ring=np.argsort(values[:,~select],axis=1)
        ring_values=np.take_along_axis(values[:,~select],ordered_ring,axis=1)
        observed=np.mean(values[:,select],axis=1)-np.median(values[:,~select],axis=1)
        np.testing.assert_allclose(observed,prior["bilinearShifted"],rtol=1e-10,atol=0)

        for arcsec,phase in ((0.,0.),(.2,0.),(.2,.5),(.4,0.),(.4,.5),(.8,0.),(.8,.5)):
            if arcsec:
                width=arcsec/.05
                cells=np.floor((coords-coords.min(axis=0))/width+phase).astype(int)
                _,ids=np.unique(cells,axis=0,return_inverse=True)
            else:
                ids=np.arange(len(coords))
            block_count=int(ids.max())+1
            if min(len(np.unique(ids[select])),len(np.unique(ids[~select])))<20:
                raise ValueError("Insufficient occupied blocks")
            rng=np.random.default_rng(20261203+100*radius+int(100*arcsec)+int(phase*10))
            replicates=[]
            for _ in range(24):
                weights=rng.exponential(1.,size=(64,block_count))[:,ids]
                on_weights=weights[:,select]
                center=(on_weights@values[:,select].T)/on_weights.sum(axis=1,keepdims=True)
                ring_weights=weights[:,~select]
                backgrounds=[]
                for idx in range(2):
                    cumulative=np.cumsum(ring_weights[:,ordered_ring[idx]],axis=1)
                    crossing=np.argmax(cumulative>=.5*cumulative[:,-1:],axis=1)
                    backgrounds.append(ring_values[idx,crossing])
                replicates.append(center-np.asarray(backgrounds).T)
            measured=np.concatenate(replicates,axis=0)
            paired=measured[:,1]-measured[:,0]
            records.append(dict(
                radius=radius,blockArcsec=arcsec,phase=phase,drawCount=len(paired),occupiedBlocks=block_count,
                visitQuantiles=np.quantile(measured,[.025,.5,.975],axis=0).T.tolist(),
                pairedDifferenceQuantiles=np.quantile(paired,[.025,.5,.975]).tolist(),
                pairedDifferenceStd=float(np.std(paired,ddof=1)),
                bothNegativeFraction=float(np.mean((measured<0).all(axis=1))),
                bothPositiveFraction=float(np.mean((measured>0).all(axis=1))),
            ))

    result=dict(schema="BKL046_N11B_ACS_CONTRAST_BLOCK_SENSITIVITY_V1",
                rows=records,quantileProbabilities=[.025,.5,.975],
                fullUncertaintyQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
