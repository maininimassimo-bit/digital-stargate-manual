"""Compare nested PSF shape grids on 22 previously frozen WFC3 masks."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import sys

PLAN="6c12b7cec73292320fc2d51855ef8bc5bfac6268966da86549777f2097df6ba0"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    assert pin(raw)==expected,path
    return raw


def main(root,deps,held,exposures,model):
    sys.path.insert(0,str(deps))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,utils
    from numpy.polynomial.legendre import leggauss

    p=json.loads(read(root/"protocollo.json",PLAN))
    old=json.loads(read(held/"protocollo.json",p["heldoutProtocolSha256"]))
    receipt=json.loads(read(held/"riscontro.json",p["heldoutReceiptSha256"]))
    inputs=json.loads(read(exposures/"protocollo.json",old["priorProtocol"]))
    catalog={row["file"]:row for row in json.loads(read(exposures/"riscontro.json",old["receipt"]))["rows"]}
    scoped={"__name__":"pinned_elliptic_source"}
    exec(compile(read(model,p["modelCodeSha256"]),str(model),"exec"),scoped)
    fractions=scoped["fractions"]
    radius=old["radiusPx"]
    centers=np.arange(-radius,radius+1)
    offsets=[x/4 for x in p["integerSeedOffsetQuarterPixels"]]
    shapes=[(1,0),*product(p["aspects"],p["angles"])]
    cells=[(f,w,q,a,x,y) for f,w,(q,a),x,y in product(p["families"],p["widths"],shapes,offsets,offsets)]
    grids={}
    for order in p["quadratureOrders"]:
        nodes,weights=leggauss(order)
        grids[order]=(centers[:,None]+nodes[None,:]/2,weights)
    coarse,fine=p["quadratureOrders"]
    errors=[]
    for fam,q,angle,dx,dy in product(p["families"],(.7,1.),(0,45),(-.5,0,.25),(-.5,0,.25)):
        args=(fam,p["widths"][0],q,angle,dx,dy)
        sharp=np.max(np.abs(fractions(*args,grids[coarse])-fractions(*args,grids[fine])))
        errors.append(float(sharp))
    assert max(errors)<2e-7
    all_models=np.array([fractions(*cell,grids[coarse]) for cell in cells])
    assert len(cells)==4050
    baseline=np.array([i for i,cell in enumerate(cells) if cell[2]==1])
    saved={}

    def data(name):
        if name not in saved:
            row=catalog[name]
            assert row["state"]=="REJECTED_CORE_DQ"
            with fits.open(BytesIO(read(exposures/name,inputs["inputs"][name])),memmap=False) as h:
                science=h["SCI",1]
                assert science.header["CCDCHIP"]==row["chip"]
                dq=h["DQ",1].data.copy()
                cx,cy=np.rint(row["wcsSeed"]).astype(int)
                yy,xx=np.mgrid[cy-radius:cy+radius+1,cx-radius:cx+radius+1]
                assert min(xx.min(),yy.min())>=0 and xx.max()<dq.shape[1] and yy.max()<dq.shape[0]
                clean=((xx-cx)**2+(yy-cy)**2<=radius**2)&(dq[yy,xx]==0)&np.isfinite(science.data[yy,xx])
                x,y=xx[clean],yy[clean]
                value=science.data[y,x].astype(float)
                noise=h["ERR",1].data[y,x].astype(float)
                core=(abs(x-cx)<=3)&(abs(y-cy)<=3)
                saved[name]=dict(dq=dq,x=x,y=y,value=value,noise=noise,core=core,pixels=np.flatnonzero(clean),
                                 wcs=WCS(science.header,h),cx=int(cx),cy=int(cy))
        return saved[name]

    def fit(models,values,noise,train):
        design=models[:,train]
        weights=1/noise[train]**2
        wy=weights*values[train]
        total=weights.sum()
        sw=design@weights
        ss=(design*design)@weights-sw*sw/total
        cov=design@wy-sw*wy.sum()/total
        assert (ss>0).all()
        power=np.maximum(cov,0)**2/ss
        best=int(np.argmax(power))
        assert power[best]>0
        amp=cov[best]/ss[best]
        bg=(wy.sum()-amp*sw[best])/total
        return best,amp,bg,amp*models[best]+bg

    output=[]
    detail=[]
    for row in receipt["rows"]:
        if row["state"]!="SCORED":
            continue
        name,peer_name=row["file"],row["peer"]
        target,peer=data(name),data(peer_name)
        x,y=utils.pixel_to_pixel(target["wcs"],peer["wcs"],target["x"],target["y"])
        assert np.isfinite(x+y).all()
        u,v=np.rint(x).astype(int),np.rint(y).astype(int)
        assert min(u.min(),v.min())>=0 and u.max()<peer["dq"].shape[1] and v.max()<peer["dq"].shape[0]
        withhold=target["core"]&(peer["dq"][v,u]!=0)
        original_train=~withhold
        assert int(withhold.sum())==row["heldoutCoreCount"] and int(original_train.sum())==row["trainCount"]
        err_good=np.isfinite(target["noise"])&(target["noise"]>0)
        train=original_train&err_good
        assert int(train.sum())>=old["minValidSamples"]
        values=target["value"]
        peak=values[target["core"]].max()
        assert peak>0
        models=all_models[:,target["pixels"]]
        aggregate=dict(file=name,peer=peer_name,visit=row["visit"],band=row["band"],chip=row["chip"],
                       testCount=int(withhold.sum()),trainingCount=int(train.sum()),
                       errExcluded=int((original_train&~err_good).sum()))
        diagnostics=dict(file=name,measuredOverPeak=(values[withhold]/peak).tolist())
        for mode,ids in (("circular",baseline),("elliptic",np.arange(len(cells)))):
            winner,flux,bg,prediction=fit(models[ids],values,target["noise"],train)
            chosen=int(ids[winner])
            errors=(prediction[withhold]-values[withhold])/peak
            aggregate[mode]=dict(rmse=float(np.sqrt(np.mean(errors**2))),signedMean=float(np.mean(errors)))
            diagnostics[mode]=dict(candidate=chosen,profile=list(cells[chosen]),scale=float(flux),background=float(bg),
                                   predictedOverPeak=(prediction[withhold]/peak).tolist())
        output.append(aggregate)
        detail.append(diagnostics)
    assert len(output)==22 and len({row["file"] for row in output})==22
    def dump(path,object):
        raw=(json.dumps(object,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
        with path.open("xb") as stream:
            stream.write(raw)
        return pin(raw)
    details=dump(root/"predizioni.json",detail)
    grouped=defaultdict(list)
    for row in output:
        grouped[row["band"]].append(row)
    summary={band:dict(n=len(rows),ellipticLower=sum(r["elliptic"]["rmse"]<r["circular"]["rmse"]-1e-12 for r in rows),
                       circularMedian=float(np.median([r["circular"]["rmse"] for r in rows])),
                       ellipticMedian=float(np.median([r["elliptic"]["rmse"] for r in rows]))) for band,rows in grouped.items()}
    report=dict(schema=p["schema"],protocolSha256=PLAN,detailsSha256=details,rows=output,byBand=summary,
                observedExposures=len(output),visitCount=len({r["visit"] for r in output}),
                maximumQuadratureProbeError=max(errors),newImagesAcquired=0,nativeExecutions=0,
                measuredAbsoluteFluxTruth=False,measuredAbsoluteCentroidTruth=False,scientificClosure=False)
    print(dump(root/"riepilogo.json",report),summary)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
