"""Compare annual diffuse ZTF stacks on the same M20 samples and held quadrants."""

from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


JUNE="BKL046-M20-Copertura-Interepoca-Giugno08-20261207"
JULY="BKL046-M20-Copertura-Interepoca-Candidati2018-20261207"
AUGUST="BKL046-M20-Copertura-Interepoca-Tetto-20261207"
PINS={
    JUNE+"/verifica.py":"a58285d106e14e75e0ff863134f20404bce5635ecbd52929d7d95f3323714ce6",
    JUNE+"/riscontro.json":"ca5fbedf0d0c53b7193d9a305907c37e0588069daFE2866955A8aa54d1f2eda4".lower(),
    JULY+"/riscontro.json":"f4e93d42ae04504f4bd2b8e7ee545d2b4f43cc1ea0ef38990c3697cf92b5f10a",
    JULY+"/luglio.json":"62dc241746fc13a117ba3f429efcd5e43982bbe6db0542f5ce67fe3a924a537d",
    AUGUST+"/qualifica-2019.json":"339cc961a2f56ad19161f827c8620c1f6f4e9114dc707e36304186b25aaf6da0",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, want):
    raw=Path(path).read_bytes()
    need(sha256(raw).hexdigest()==want,str(path))
    return raw


def patch(source, old, updated):
    need(source.count(old)==1,"Changed interface: "+old)
    return source.replace(old,updated)


def metrics(np, sky, slots, ref, bands, selected, arrays, names):
    keep=np.flatnonzero(selected.sum(axis=1)>=20)
    keep=np.array([i for i in keep if i in slots])
    mapping=np.array([slots[i] for i in keep])
    pixels, reverse=np.unique(mapping,axis=0,return_inverse=True)
    need(len(pixels)>=250,"FROZEN_THRESHOLD")
    shassa=np.array([ref[v,u]/10. for u,v in pixels])
    coarse_count=np.bincount(reverse)
    admitted=np.zeros(selected.shape,dtype=bool)
    admitted[keep]=selected[keep]
    packed=np.flatnonzero(admitted)
    indices=packed//admitted.shape[1]
    cell_index=np.searchsorted(keep,indices)
    count_cell=np.bincount(cell_index,minlength=len(keep))
    slot_of_sample=reverse[cell_index]

    def reduce(samples):
        means=np.bincount(cell_index,weights=samples,minlength=len(keep))/count_cell
        return np.bincount(reverse,weights=means,minlength=len(pixels))/coarse_count

    coo=sky[keep,12].icrs
    position=np.array([np.bincount(reverse,weights=a,minlength=len(pixels))/coarse_count
                       for a in (coo.ra.deg,coo.dec.deg)]).T
    groups=(position[:,0]>=np.median(position[:,0])).astype(int)+2*(position[:,1]>=np.median(position[:,1])).astype(int)
    standard=(position-position.mean(axis=0))/position.std(axis=0)
    plane=np.column_stack((np.ones(len(pixels)),standard))
    proxies=np.stack([reduce(band.flat[packed]) for band in bands],axis=1)
    first=np.array([name.startswith("2018") for name in names])
    need(first.sum()==11 and (~first).sum()==11,"YEAR_ROSTER")
    values=arrays.reshape(len(names),-1)[:,packed]
    split=(values[first],values[~first])
    validity=[np.isfinite(year) for year in split]
    need(all((ok.sum(axis=0)>=1).all() for ok in validity),"EXACT_INTEREPOCH_SUPPORT")

    def fit_offsets(data, valid, training):
        rows, delta, weights=[],[],[]
        for a,b in combinations(range(len(data)),2):
            both=training & valid[a] & valid[b]
            keys=np.unique(slot_of_sample[both])
            if len(keys)<10:
                continue
            row=np.zeros(len(data))
            row[a],row[b]=1.,-1.
            rows.append(row[1:])
            delta.append(np.median(data[a,both]-data[b,both]))
            weights.append(np.sqrt(len(keys)))
        weight=np.array(weights)
        design=np.array(rows)*weight[:,None]
        need(np.linalg.matrix_rank(design)==len(data)-1,"OVERLAP_GRAPH_NOT_CONNECTED")
        return np.r_[0,np.linalg.lstsq(design,np.array(delta)*weight,rcond=None)[0]],len(rows)

    def ranks(vec):
        _, order, counts=np.unique(vec,return_inverse=True,return_counts=True)
        return (np.cumsum(counts)-(counts+1)/2)[order]

    report={}
    for mode in ("MAGZP","MAGZP_relative_background"):
        estimators={"plane":(), "plane+r":(1,), "plane+r+i":(1,2)}
        residuals={key:np.zeros((len(pixels),4)) for key in estimators}
        folds=[]
        for group in range(4):
            training=groups!=group
            sample_train=training[slot_of_sample]
            photo=[]
            edges=[]
            for data, valid in zip(split,validity,strict=True):
                if mode=="MAGZP_relative_background":
                    shift, n=fit_offsets(data,valid,sample_train)
                else:
                    shift, n=np.zeros(len(data)),0
                corrected=data-shift[:,None]
                photo.append(reduce(np.nansum(corrected,axis=0)/valid.sum(axis=0)))
                edges.append(n)
            target=np.column_stack((proxies[:,0],*photo,shassa))
            for key,extra in estimators.items():
                vectors=[(proxies[:,j]-proxies[training,j].mean())/proxies[training,j].std() for j in extra]
                design=np.column_stack((plane,*vectors))
                need(np.linalg.matrix_rank(design[training])==design.shape[1],"CONTINUUM_DESIGN")
                coeff=np.linalg.lstsq(design[training],target[training],rcond=None)[0]
                residuals[key][~training]=target[~training]-design[~training]@coeff
            folds.append(dict(quadrant=group,pixels=int((~training).sum()),overlapEdges=edges))
        scores={}
        for name,value in residuals.items():
            correlations={}
            for i,j in combinations(range(4),2):
                key=("/".join(("NB659","ZTF2018","ZTF2019","SHASSA")[m] for m in (i,j)))
                def rank(keep):
                    pair=value[keep][:,[i,j]]
                    return float(np.corrcoef(ranks(pair[:,0]),ranks(pair[:,1]))[0,1])
                correlations[key]=dict(all=rank(slice(None)),omitQuadrant=[rank(groups!=g) for g in range(4)])
            scores[name]=dict(rank=correlations,heldNbSse=float(np.sum(value[:,0]**2)),
                              adjustedEpochMedianAbsDifference=float(np.median(np.abs(value[:,1]-value[:,2]))))
        report[mode]=dict(folds=folds,models=scores)
    return dict(pixels=len(pixels), cells=len(keep),samples=int(admitted.sum()),
                visitIds=dict(year2018=[n for n in names if n.startswith("2018")],
                              year2019=[n for n in names if n.startswith("2019")]),results=report)


def main(root,work,assets,archive):
    load=lambda name:pinned(root/name,PINS[name])
    source=load(JUNE+"/verifica.py").decode("utf8")
    previous=json.loads(load(JUNE+"/riscontro.json"))
    output={}
    more=[]
    for parent, key, nested in ((JULY,"riscontro.json",True),(JULY,"luglio.json",True),
                                (AUGUST,"qualifica-2019.json",False)):
        row=json.loads(load(parent+"/"+key))
        more.append((root/parent,row["qualification"] if nested else row))

    def extend_epoch(np, tools, sky, support, bands, flux, visits, sampler, data, slots, added, zp, base_zp):
        from astropy.wcs.utils import proj_plane_pixel_scales
        import gzip
        from io import BytesIO

        values=[added*10**((base_zp-zp)/2.5)]
        names=list(visits)+["20180608415486"]
        fits,WCS=tools["fits"],tools["WCS"]
        for folder, report in more:
            products=report["products"]
            raw=[pinned(folder/products[role]["name"],products[role]["sha256"])
                 for role in ("sciimg","mskimg")]
            scans=[gzip.decompress(b) if b.startswith(b"\x1f\x8b") else b for b in raw]
            with fits.open(BytesIO(scans[0]),memmap=False) as ff, fits.open(BytesIO(scans[1]),memmap=False) as mf:
                sci,h=ff[0].data,ff[0].header
                dx,dy=report["nativeOffset"]
                dq=mf[0].data[dy:dy+sci.shape[0],dx:dx+sci.shape[1]]
                need(dq.shape==sci.shape and report["eligibleNominalFourArcsec"],"QUALIFIED_PRODUCT")
                wcs=WCS(h).celestial
                scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
                x,y=wcs.world_to_pixel(sky)
                valid=np.isfinite(x)&np.isfinite(y)
                u=np.rint(np.where(valid,x,0)).astype(int)
                v=np.rint(np.where(valid,y,0)).astype(int)
                valid&=(u>=0)&(u<sci.shape[1])&(v>=0)&(v<sci.shape[0])
                sigma=report["fwhmEquivalentArcsec"][1]/2.3548200450309493/scale
                values.append(sampler(np,sci,dq,u,v,valid,scale,sigma)*10**((base_zp-float(h["MAGZP"]))/2.5))
                names.append(report["ref"])
        arrays=np.concatenate((flux,np.stack(values)),axis=0)
        e18=np.array([n.startswith("2018") for n in names])
        counted18=np.isfinite(arrays[e18]).sum(axis=0)
        counted19=np.isfinite(arrays[~e18]).sum(axis=0)
        selected=support&(counted18>=1)&(counted19>=1)
        result=metrics(np,sky,slots,data,bands,selected,arrays,names)
        result["pixelsWithTwoPerYear"]=len({slots[i] for i in np.flatnonzero(
            (support&(counted18>=2)&(counted19>=2)).sum(axis=1)>=20) if i in slots})
        output.update(result)

    source=patch(source,"ids,sample,reference)","ids,sample,reference,zps[0])")
    source=patch(source,"sampler, shassa_bytes):","sampler, shassa_bytes, base_zp):")
    source=patch(source,"            new=np.isfinite(sampler(np,image,dq,u,v,inside,scale,quantiles[1]/2.3548200450309493/scale))",
        "            added=sampler(np,image,dq,u,v,inside,scale,quantiles[1]/2.3548200450309493/scale)\n"
        "            new=np.isfinite(added)")
    marker="        outputs_not_used"
    hook='        output["qualification"]=dict(usableStars=len(widths),psfEquivalentFwhmQuantilesArcsec=quantiles,'
    source=patch(source,hook,"        extend_epoch(np,tools,sky,support,bands,flux,visits,sampler,data,slots,added,float(h['MAGZP']),base_zp)\n"+hook)
    scope=dict(__name__="m20_epochs_diffuse",extend_epoch=extend_epoch)
    exec(compile(source,str(root/JUNE/"verifica.py"),"exec"),scope)
    actual=scope["main"](root,work,assets,archive,root/JUNE)
    need(json.loads(json.dumps(actual,allow_nan=False))==previous,"JUNE_VISIT_REPLAY")
    return dict(schema="BKL046_M20_4ARCSEC_INTEREPOCH_DIFFUSE_V1",pins=PINS,
                minimumShassaPixels=250,minimumObservationsPerYear=1,minimumSamplesPerCell=20,
                targetFwhmArcsec=4,result=output,calibratedAbsoluteDiffuseFlux=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(arg) for arg in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")