"""Held-quadrant M20 diffuse comparison on the previously qualified coverage."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import gzip
import json
from pathlib import Path
import runpy
import sys


AUDIT="BKL046-M20-Copertura-Ripetizioni-4arcsec-20261207/verifica.py"
CALIB="BKL046-M20-ZTF-Calibrazione-Diciotto-Visite-20261207/calibra.py"
STARS="BKL046-M20-ZTF-Calibrazione-Diciotto-Visite-20261207/riscontro.json"
WIDTH="BKL046-ZTF-M20-PS1-PSF-20261207/riscontro.json"
PAIR="BKL046-M20-Nuove-Visite-20261207/riscontro.json"
EIGHT="BKL046-M20-Copertura-Otto-Visite-20261207/riscontro.json"
ARCHIVED="BKL046-M20-Visite-Archiviate-2019-20261207/riscontro.json"
COVERAGE="BKL046-M20-Visite-Archiviate-2019-20261207/copertura.json"
SIX="BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py"
SHASSA="BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz"
PINS={
    AUDIT:"c552790992df18f710a37e2d5f7dede71d0d2f472eacdf3ddb4967e477e090eb",
    CALIB:"5467bf2fd8886991c22ca9be2dd9d8d87c5e57e8e423d63c09d56bf84fb006d6",
    STARS:"18f4143c13d00a4c01324d549b49a05f5fcae230bc4e9e86b8175d84bc6ddcff",
    WIDTH:"72c7d749f79b2cc33dda4932fb73c26c2eeb0f52f66c6522d2f3512b289567e9",
    PAIR:"f72c7a5164529322deca6b0bbcc269e1945d96d49bce4c1c5f12c7efff23c8a1",
    EIGHT:"f5ab57522cacb5b9a8604709eba2634e3bd0a3af076df26c1fefc61267c917c5",
    ARCHIVED:"c8b0a5a898dda8295c2fea5776bcb764e83d78a5ed918efe80dd9f5cff1b0a68",
    COVERAGE:"0c297bae748b9800717e2e8b390df5fd83de4e41df27d9b62948dedb2cc0adbe",
    SIX:"a3b52c9444632153316357128fdeee10e6cc88bd683939432ea90f5b2e192e9d",
    SHASSA:"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def ranks(np,values):
    _,index,counts=np.unique(values,return_inverse=True,return_counts=True)
    return (np.cumsum(counts)-(counts+1)/2)[index]


def evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids):
    # Each row of flux is one visit and each column is a retained sky sample.
    coordinates=np.array([[np.mean(x[cells[coarse==i]]),np.mean(y[cells[coarse==i]])]
                          for i in range(len(shassa))])
    xx,yy=coordinates.T
    groups=(xx>=np.median(xx)).astype(int)+2*(yy>=np.median(yy)).astype(int)
    normalized=(coordinates-coordinates.mean(axis=0))/coordinates.std(axis=0)
    plane=np.column_stack((np.ones(len(shassa)),normalized))
    packed=np.flatnonzero(usable)
    cell_index=packed//usable.shape[1]
    cell_to_slot=np.full(usable.shape[0],-1)
    cell_to_slot[cells]=coarse
    slots=cell_to_slot[cell_index]
    need((slots>=0).all(),"SAMPLE_OUTSIDE_SHASSA")
    per_cell=np.bincount(cell_index,minlength=len(x))[cells]
    per_slot=np.bincount(coarse,minlength=len(shassa))

    def stack_to_coarse(samples):
        native=np.bincount(cell_index,weights=samples,minlength=len(x))[cells]/per_cell
        return np.bincount(coarse,weights=native,minlength=len(shassa))/per_slot

    proxies=np.column_stack([stack_to_coarse(image.flat[packed]) for image in bands])
    z=flux.reshape(len(ids),-1)[:,packed]
    sample_group=groups[slots]
    valid=np.isfinite(z)
    valid_count=valid.sum(axis=0)
    need((valid_count>=2).all() and np.isfinite(proxies).all(),"PHOTO_SUPPORT")
    edges=tuple(combinations(range(len(ids)),2))

    def fit_offsets(scaled,train):
        rows,target,weight=[],[],[]
        for a,b in edges:
            both=train & valid[a] & valid[b]
            keys=np.unique(slots[both])
            if len(keys)<10:
                continue
            row=np.zeros(len(ids))
            row[a],row[b]=1.,-1.
            rows.append(row[1:])  # Reference visit has zero offset by definition.
            target.append(float(np.median(scaled[a,both]-scaled[b,both])))
            weight.append(np.sqrt(len(keys)))
        w=np.array(weight)
        design=np.array(rows)*w[:,None]
        need(np.linalg.matrix_rank(design)==len(ids)-1,"OVERLAP_GRAPH_NOT_CONNECTED")
        coeff=np.linalg.lstsq(design,np.array(target)*w,rcond=None)[0]
        return np.r_[0.,coeff],len(rows)

    def range_metric(scaled,test):
        cut=scaled[:,test]
        return float(np.median(np.nanmax(cut,axis=0)-np.nanmin(cut,axis=0)))

    modes={"header":(np.ones(len(ids)),False),
           "headerOverlap":(np.ones(len(ids)),True),
           "stellarOverlap":(grey,True)}
    configs={"plane":(),"planeAndR":(1,),"planeAndRI":(1,2)}
    results={}
    for mode,(gain,use_overlap) in modes.items():
        scaled=z*gain[:,None]
        residuals={key:np.empty((len(shassa),3)) for key in configs}
        folds=[]
        for g in range(4):
            training=groups!=g
            sample_train=sample_group!=g
            if use_overlap:
                offset,nedges=fit_offsets(scaled,sample_train)
            else:
                offset,nedges=np.zeros(len(ids)),0
            corrected=scaled-offset[:,None]
            stacked=np.nansum(corrected,axis=0)/valid_count
            photo=np.column_stack((proxies[:,0],stack_to_coarse(stacked),shassa))
            folds.append(dict(quadrant=g,shassaPixels=int((~training).sum()),edgeCount=nedges,
                             heldMedianVisitRangeDn=range_metric(corrected,~sample_train),
                             visitOffsetsDn={ref:float(value) for ref,value in zip(ids,offset,strict=True)}))
            for key,indices in configs.items():
                vectors=[]
                for i in indices:
                    values=proxies[:,i]
                    scale=values[training].std()
                    need(scale>0,"PROXY_VARIATION")
                    vectors.append((values-values[training].mean())/scale)
                design=np.column_stack((plane,*vectors))
                need(np.linalg.matrix_rank(design[training])==design.shape[1],"CONTINUUM_DESIGN")
                coeff=np.linalg.lstsq(design[training],photo[training],rcond=None)[0]
                residuals[key][~training]=photo[~training]-design[~training]@coeff
        scores={}
        for key,panel in residuals.items():
            correlations={}
            for a,b,label in ((0,1,"NB659/ZTF-r"),(0,2,"NB659/SHASSA"),(1,2,"ZTF-r/SHASSA")):
                def rank(keep):
                    values=panel[keep]
                    return float(np.corrcoef(ranks(np,values[:,a]),ranks(np,values[:,b]))[0,1])
                correlations[label]=dict(all=rank(slice(None)),omitQuadrant=[rank(groups!=g) for g in range(4)])
            scores[key]=dict(rank=correlations,heldNbSse=float(np.sum(panel[:,0]**2)))
        results[mode]=dict(folds=folds,models=scores)
    return results


def main(root,work,assets,archive):
    source=pinned(root,AUDIT).decode("utf-8-sig")
    stars=json.loads(pinned(root,STARS))
    need(stars["result"]["jointStars"]==110,"ZERO_POINT_EVIDENCE")
    widths={day:item["medianFwhmEquivalentArcsec"]
            for day,item in json.loads(pinned(root,WIDTH))["result"]["nights"].items()}
    widths.update({day:item["widthQuantiles"][1] for day,item in json.loads(pinned(root,PAIR))["results"].items()})
    widths.update({day:item["psfEquivalentFwhmQuantilesArcsec"][1]
                   for day,item in json.loads(pinned(root,EIGHT))["addedVisits"].items()})
    widths.update({day:item["widthQuantilesArcsec"][1]
                   for day,item in json.loads(pinned(root,ARCHIVED))["results"].items() if item["eligible4arcsec"]})
    need(len(widths)==18,"STAR_WIDTH_ROSTER")
    coverage=json.loads(pinned(root,COVERAGE))["result"]["combined"]["2"]
    reference=pinned(root,SHASSA)
    pinned(root,SIX)
    sample=runpy.run_path(str(root/SIX))["sampler"](root,[])
    pinned(root,CALIB)
    visit_data=runpy.run_path(str(root/CALIB))["all_visits"]
    output={}

    def wrap(original_callback):
        def compare(np,tools,visits,sky,common,xs,ys,angular,bands):
            failure=original_callback(np,tools,visits,sky,common,xs,ys,angular,bands)
            from astropy.wcs.utils import proj_plane_pixel_scales
            ids,zps,convolved=[],[],[]
            for ref,image,dq,wcs,zp in visit_data(root,archive,np,tools,visits):
                scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
                x,y=wcs.world_to_pixel(sky)
                valid=np.isfinite(x)&np.isfinite(y)
                u=np.rint(np.where(valid,x,0)).astype(int)
                v=np.rint(np.where(valid,y,0)).astype(int)
                valid &= (u>=0)&(u<image.shape[1])&(v>=0)&(v<image.shape[0])
                value=sample(np,image,dq,u,v,valid,scale,widths[ref]/2.3548200450309493/scale)
                ids.append(ref)
                zps.append(zp)
                convolved.append(value)
            need(len(ids)==18 and set(ids)==widths.keys() and ids[0]==stars["referenceVisit"],"COHORT")
            flux=np.stack(convolved)*10**((zps[0]-np.array(zps))/2.5)[:,None,None]
            multiplicity=np.isfinite(flux).sum(axis=0)
            selected=common&np.isfinite(np.stack(bands)).all(axis=0)&(multiplicity>=2)
            cells=np.flatnonzero(selected.sum(axis=1)>=20)
            with tools["fits"].open(BytesIO(gzip.decompress(reference))) as ff:
                ref,h=ff[0].data,ff[0].header
                need(h["BUNIT"]=="dR","SHASSA_UNIT")
                x,y=tools["WCS"](h,fix=False).celestial.world_to_pixel(sky[cells,12])
                coarse_map={}
                usable_cells=[]
                for i,a,b in zip(cells,x,y,strict=True):
                    if np.isfinite([a,b]).all():
                        u,v=round(a),round(b)
                        if 0<=u<ref.shape[1] and 0<=v<ref.shape[0] and np.isfinite(ref[v,u]):
                            key=(u,v)
                            coarse_map.setdefault(key,len(coarse_map))
                            usable_cells.append((i,coarse_map[key]))
                shassa=np.array([ref[v,u]/10. for u,v in coarse_map])
            need(len(shassa)==coverage["shassaPixels"]==252 and len(cells)==coverage["cells"]
                 and int(selected[cells].sum())==coverage["samples"],"EXACT_COVERAGE_REPLAY")
            kept,slot=np.asarray(usable_cells).T
            usable=np.zeros_like(selected)
            usable[kept]=selected[kept]
            grey_dict={day:item["aperture5"]["header"]["median"] for day,item in stars["result"]["comparisons"].items()}
            grey=10**(np.array([grey_dict.get(ref,0.) for ref in ids])/2.5)
            metrics=evaluate(np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids)
            output.update(cells=len(cells),shassaPixels=len(shassa),samples=int(selected[cells].sum()),
                          samplesInCoarseComparison=int(usable.sum()),metrics=metrics)
            return failure
        return compare

    source=patch(source,"coverage_audit=audit_callback(reference),","coverage_audit=wrap(audit_callback(reference)),")
    scope=dict(__name__="m20_diffuse",wrap=wrap)
    exec(compile(source,str(root/AUDIT),"exec"),scope)
    scope["main"](root,work,assets)
    need(output.get("shassaPixels")==252,"NO_DIFFUSE_COMPARISON")
    return dict(schema="BKL046_M20_4ARCSEC_DIFFUSE_COMPARISON_V1",pins=PINS,
                targetFwhmArcsec=4.,minimumShassaPixels=250,result=output,
                calibratedAbsoluteDiffuseFlux=False,crossEpochIndependenceQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(item) for item in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
