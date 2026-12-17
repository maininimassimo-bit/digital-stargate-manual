"""Measure sensitivity of the paired WFC3 centers to diagonal FITS ERR."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
import warnings


def load(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin,path
    return json.loads(raw)


def draws(np,sci,err,dq,meta,spec,count,rng):
    x,y=meta["projection"]
    near=spec["peakSearchPx"]
    cx,cy=round(x),round(y)
    pad=near+4
    ys,xs=np.mgrid[cy-pad:cy+pad+1,cx-pad:cx+pad+1]
    data=np.asarray(sci[ys,xs],dtype=float)
    noise=np.asarray(err[ys,xs],dtype=float)
    flags=dq[ys,xs]
    good=np.isfinite(data)&np.isfinite(noise)&(noise>0)&(flags==0)
    search=(np.hypot(xs-x,ys-y)<=near)&(np.abs(xs-cx)<=near)&(np.abs(ys-cy)<=near)
    assert np.isfinite(data[search]).all()
    y0,x0=np.unravel_index(np.argmax(np.where(search,data,-np.inf)),data.shape)
    assert [int(xs[y0,x0]),int(ys[y0,x0])]==meta["peak"]
    perturbed=data+rng.standard_normal((count,*data.shape))*np.where(np.isfinite(noise)&(noise>0),noise,0)
    chosen=np.argmax(np.where(search,perturbed,-np.inf).reshape(count,-1),axis=1)
    original=np.ravel_multi_index((y0,x0),data.shape)
    changed=int(np.count_nonzero(chosen!=original))
    offsets=np.arange(-4,5)
    dist=np.maximum(abs(offsets[:,None]),abs(offsets[None,:]))
    core=dist<=1
    one=np.arange(-1,2)

    def moments(source,flat):
        col,row=np.unravel_index(flat,data.shape)
        window=np.s_[col-4:col+5,row-4:row+5]
        valid=good[window]
        sky=valid&(dist>=3)
        if not valid[dist<=2].all() or sky.sum()<35:
            return np.full((len(source),2),np.nan)
        matrix=source[:,window[0],window[1]]
        baseline=np.median(matrix[:,sky],axis=1)
        electron=matrix[:,core]-baseline[:,None]
        snr=electron.sum(axis=1)/np.linalg.norm(noise[window][core])
        positive=np.maximum(electron,0).reshape(-1,3,3)
        denom=positive.sum(axis=(1,2))
        allowed=(matrix[:,4,4]<spec["maximumSaturationElectrons"]) & (snr>=spec["minimumPatchSNR"]) & (denom>0)
        result=np.full((len(source),2),np.nan)
        result[allowed,0]=xs[col,row]+(positive[allowed]*one[None,None,:]).sum(axis=(1,2))/denom[allowed]
        result[allowed,1]=ys[col,row]+(positive[allowed]*one[None,:,None]).sum(axis=(1,2))/denom[allowed]
        return result

    nominal=moments(data[None,:,:],original)[0]
    assert np.max(abs(nominal-meta["center"]))<1e-10
    fixed=moments(perturbed,original)
    reselected=np.full_like(fixed,np.nan)
    for candidate in np.unique(chosen):
        selected=chosen==candidate
        reselected[selected]=moments(perturbed[selected],candidate)
    return dict(fixed=fixed,reselected=reselected,changed=changed)


def main(root,base,paired,volume,deps,plan_pin):
    sys.path.insert(0,str(deps))
    import astropy
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np

    assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan=load(root/"protocollo.json",plan_pin)
    frozen=load(base/"riepilogo.json",plan["centers"])
    earlier=load(paired/"riepilogo.json",plan["paired"])
    spec=load(base/"protocollo.json",frozen["protocolSha256"])
    fields={(r["observation"],r["chip"]):{x["sourceId"]:x for x in r["rows"] if "heldout" in x}
            for r in frozen["fields"]}
    short,long=spec["observations"]
    frames,perturb={},{}
    rng=np.random.Generator(np.random.PCG64(plan["seed"]))
    count=plan["replicates"]
    for location,digest in spec["acquisitions"].items():
        capture=load(volume/location/"acquisizione.json",digest)
        for item in capture["records"]:
            obs=item["observation"]
            if obs not in (short,long):
                continue
            entry,=item["entries"]
            file=volume/location/"source"/entry["file"]
            with file.open("rb") as stream:
                assert file_digest(stream,"sha256").hexdigest()==entry["sha256"]
            with fits.open(file,memmap=False) as f:
                assert (f[0].header["ROOTNAME"].lower(),f[0].header["FILTER"])==(obs,"F606W")
                for sci in (ext for ext in f if ext.name=="SCI"):
                    chip=sci.header["CCDCHIP"]
                    frames[obs,chip]=WCS(sci.header,f).celestial
                    references=fields[obs,chip]
                    errors,flags=(f[name,sci.ver].data for name in ("ERR","DQ"))
                    image=sci.data
                    old,=[row for row in earlier["byChip"] if row["chip"]==chip]
                    perturb[obs,chip]={p["sourceId"]:draws(np,image,errors,flags,references[p["sourceId"]],spec,count,rng)
                                       for p in old["rows"]}
    assert len(frames)==len(perturb)==4

    def median(values):
        return float(np.median(values))

    report=[]
    for group in earlier["byChip"]:
        chip=group["chip"]
        left,right=(frames[exposure,chip] for exposure in (short,long))

        def transport(xy):
            return np.array(left.world_to_pixel_values(*right.pixel_to_world_values(*xy.T))).T

        pairs=[]
        for before in group["rows"]:
            source=before["sourceId"]
            a,b=(perturb[obs,chip][source] for obs in (short,long))
            nominal=np.array(before["differentialXY"])
            observed=float(np.linalg.norm(nominal))
            item=dict(sourceId=source,observed=observed,reselectedPeakChanges=[a["changed"],b["changed"]])
            for mode in ("fixed","reselected"):
                valid=np.all(np.isfinite(a[mode]),axis=1)&np.all(np.isfinite(b[mode]),axis=1)
                n=int(valid.sum())
                item[mode]=dict(valid=n)
                if n<128:
                    continue
                deltas=transport(b[mode][valid])-a[mode][valid]-nominal
                scores=np.linalg.norm(deltas,axis=1)
                item[mode].update(p90=float(np.quantile(scores,.9)),
                                  exceedObserved=int((scores>=observed).sum()),aboveQuarter=int((scores>.25).sum()))
            pairs.append(item)
        statistics={}
        for mode in ("fixed","reselected"):
            admitted=[item for item in pairs if "p90" in item[mode]]
            tail=[item for item in admitted if item["observed"]>.25]
            statistics[mode]=dict(eligible=len(admitted),medianPredictiveP90=median([r[mode]["p90"] for r in admitted]),
                                  observedInsideOwnP90=sum(r["observed"]<=r[mode]["p90"] for r in admitted),
                                  observedLarge=len(tail),observedLargeInsideOwnP90=sum(r["observed"]<=r[mode]["p90"] for r in tail))
        report.append(dict(chip=chip,pairs=len(pairs),statistics=statistics,rows=pairs))
    assert sum(row["pairs"] for row in report)==424
    result=dict(schema=plan["schema"],protocolSha256=plan_pin,realizations=count,byChip=report,
                conditionalNoiseSensitivityOnly=True,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/"riepilogo.json").open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:6]),sys.argv[6])
