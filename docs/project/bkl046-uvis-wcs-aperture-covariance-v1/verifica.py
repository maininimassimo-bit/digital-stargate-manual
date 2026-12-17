from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
locations={
 "Omega":(Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2"),Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1\registered"),"candidate-"),
 "NGC2808":(Path(r"O:\BKL046-NGC2808-F814W-UVIS-dq256-v1"),Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1\flc"),""),
}
lib=run_path(str(locations["NGC2808"][0]/"controlli-indipendenti.py"))
np,fits,WCS=(lib[k] for k in ("np","fits","WCS"))

def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle,"sha256").hexdigest()

def pinned(path,pin):
    assert digest(path)==pin,path
    return path

def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))

def load(stack,key,rules):
    lab,source,prefix=locations[key]
    inputs=read(pinned(lab/"inputs.json",rules["inputsSha256"]))
    receipt=read(pinned(lab/"esito-guest.json",rules["masksReceiptSha256"]))
    frames={}
    for root,entry in inputs["frames"].items():
        if entry["durationClass"]!="long":
            continue
        image=stack.enter_context(fits.open(pinned(source/entry["file"],entry["sha256"]),memmap=False))
        for ext in (1,2):
            leaf=f"{prefix}{root}_sci{ext}_crmask.fits"
            mask=fits.getdata(pinned(lab/"export"/leaf,receipt["manifest"][leaf]))
            sci=image["SCI",ext]
            dq=np.asarray(image["DQ",ext].data,dtype=np.uint16)
            error=np.asarray(image["ERR",ext].data)
            assert sci.shape==dq.shape==mask.shape==error.shape and set(np.unique(mask))=={0,1}
            valid=(mask==1)&np.isin(dq&0xEFFF,[0,64])&np.isfinite(error)&(error>0)
            frames[root,ext]=dict(valid=valid,error=error,wcs=WCS(sci.header,fobj=image),seconds=entry["seconds"])
    assert len(frames)==4
    return frames

def projected(frame,twin,xx,yy):
    sky=frame["wcs"].all_pix2world(np.column_stack((xx,yy)),0)
    xy=twin["wcs"].all_world2pix(sky,0,quiet=True)
    h,w=twin["valid"].shape
    finite=np.isfinite(xy).all(axis=1)
    return xy,finite&(xy[:,0]>=0)&(xy[:,0]<w-1)&(xy[:,1]>=0)&(xy[:,1]<h-1)

def masks_and_weights(frame,twins,x,y,dx,dy):
    xx,yy=x+dx,y+dy
    projected_to=[projected(frame,twin,xx,yy) for twin in twins]
    centers=[i for i,(_,ok) in enumerate(projected_to) if bool(ok[(dx==0)&(dy==0)].item())]
    if len(centers)!=1:
        return None
    i,=centers
    twin=twins[i]
    xy,valid=projected_to[i]
    valid &= ~projected_to[1-i][1]
    safe=np.where(valid[:,None],xy,0)
    x0,y0=np.floor(safe).astype(int).T
    u,v=(safe-np.column_stack((x0,y0))).T
    iy=y0[:,None]+[0,0,1,1]
    ix=x0[:,None]+[0,1,0,1]
    accept=valid & frame["valid"][yy,xx] & twin["valid"][iy,ix].all(axis=1)
    weights=np.column_stack(((1-u)*(1-v),u*(1-v),(1-u)*v,u*v))
    assert np.allclose(weights.sum(axis=1),1,rtol=0,atol=2e-16)
    linear=iy*twin["error"].shape[1]+ix
    return dict(peerExtension=i+1,accept=accept,interpolation=weights,linear=linear,
                err=frame["error"][yy,xx].astype(float),peerErr=twin["error"].reshape(-1),
                exposureScale=frame["seconds"]/twin["seconds"])

def variance(w, interpol, indices, error, peer, scale):
    left=w*error
    contributions=w[:,None]*interpol*scale
    diag=np.square(contributions*peer[indices]).sum()
    unique,inv=np.unique(indices,return_inverse=True)
    totals=np.zeros(len(unique))
    np.add.at(totals,inv.reshape(-1),contributions.reshape(-1))
    right=totals*peer[unique]
    left_var=np.square(left).sum()
    full=np.square(right).sum()
    return float(left_var+full),float(left_var+diag),float(full),float(diag),np.concatenate((left,right))

def mc(coeff,seed):
    rng=np.random.default_rng(seed)
    draws=[]
    for _ in range(64):
        rows=rng.standard_normal((256,len(coeff)))
        draws.extend(rows@coeff)
    return float(np.var(draws,ddof=1))

def measure(key,frames,radii):
    dx,dy=np.array(list(product(range(-15,16),repeat=2))).T
    radial=dx*dx+dy*dy
    result,checks=[],{}
    for (root,ext),frame in sorted(frames.items()):
        peer,={item[0] for item in frames if item[0]!=root}
        twins=[frames[peer,i] for i in (1,2)]
        h,w=frame["valid"].shape
        grid=product(np.linspace(96,w-97,6,dtype=int),np.linspace(96,h-97,6,dtype=int))
        for cx,cy in grid:
            xy=[int(cx),int(cy)]
            info=masks_and_weights(frame,twins,*xy,dx,dy)
            for radius in radii:
                identity=dict(frame=root,extension=ext,xy=xy,radius=radius)
                if info is None:
                    result.append(dict(identity,status="NO_UNIQUE_PEER"))
                    continue
                core=radial<=radius*radius
                ann=(radial>=(radius+3)**2)&(radial<=(radius+6)**2)
                good=info["accept"]
                ncore,nann=int((core&good).sum()),int((ann&good).sum())
                if ncore<0.8*core.sum() or nann<0.8*ann.sum():
                    result.append(dict(identity,status="INSUFFICIENT_SUPPORT",core=ncore,annulus=nann))
                    continue
                select=good&(core|ann)
                weight=np.where(core[select],1,-ncore/nann)
                assert abs(weight.sum())<1e-12
                full,diag,peer_full,peer_diag,coeff=variance(weight,info["interpolation"][select],info["linear"][select],
                    info["err"][select],info["peerErr"],info["exposureScale"])
                assert min(full,diag,peer_full,peer_diag)>0
                result.append(dict(identity,status="MEASURED",core=ncore,annulus=nann,
                    peer=peer,peerExtension=info["peerExtension"],fullVariance=full,diagonalVariance=diag,
                    peerFullVariance=peer_full,peerDiagonalVariance=peer_diag,sigmaRatio=(full/diag)**.5))
                if radius not in checks:
                    estimate=mc(coeff,(20261129 if key=="Omega" else 20261130)+radius)
                    assert abs(estimate/full-1)<0.04
                    checks[radius]=dict(identity,analytic=full,monteCarlo=estimate,draws=16384)
    assert len(result)==4*36*len(radii) and set(checks)==set(radii)
    return result,checks

def main():
    assert sys.argv[1:] in ([],["--verify"])
    path=base/"protocollo.json"
    pin=(base/"protocollo.sha256").read_text().strip()
    protocol=read(pinned(path,pin))
    w=np.array([1.,1.,-1.,-1.])
    weights=np.tile([1.,0.,0.,0.],(4,1))
    indices=np.tile(np.arange(4)[:,None],(1,4))
    result=variance(w,weights,indices,np.ones(4),np.ones(4),1)
    assert result[:4]==(8.,8.,4.,4.)
    fields={}
    for field,rules in protocol["fields"].items():
        with ExitStack() as stack:
            data,checks=measure(field,load(stack,field,rules),protocol["radii"])
        summary={}
        for radius in protocol["radii"]:
            subset=[row for row in data if row["radius"]==radius]
            ok=[row for row in subset if row["status"]=="MEASURED"]
            ratios=[row["sigmaRatio"] for row in ok]
            summary[radius]=dict(status=Counter(row["status"] for row in subset), min=float(np.min(ratios)),
                median=float(np.median(ratios)),max=float(np.max(ratios)),
                underestimationOverFivePct=sum(ratio>1.05 for ratio in ratios))
        fields[field]=dict(summary=summary,monteCarlo=checks,rows=data)
    report=dict(protocolSha256=pin,fields=fields,identityControlVariance=8,
                conditionalIndependentErrModel=True,empiricalCovariance=False,scientificClosures=0)
    raw=(json.dumps(report,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/"riscontro.json"
    if sys.argv[1:]:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as handle:
            handle.write(raw)
    print(json.dumps({key:record["summary"] for key,record in fields.items()}))

if __name__=="__main__":
    main()
