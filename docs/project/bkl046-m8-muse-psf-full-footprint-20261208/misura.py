"""Compare Gaussian PSF perturbations on exactly shared observed M8 sky samples."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

PIN="19febc855e6dccb49cd650647f67b141e6097bb509fdd02a878738b4d1498159"


def read(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return blob


def smooth(np,values,shape,radius,sigma):
    image=values.reshape((values.shape[0],*shape))
    width=2*radius+1
    support=np.lib.stride_tricks.sliding_window_view(image,(width,width),axis=(1,2))
    t=np.arange(-radius,radius+1)
    weights=np.exp(-(t[:,None]**2+t[None,:]**2)/(2*sigma**2))
    weights/=weights.sum()
    result=np.full_like(image,np.nan)
    result[:,radius:-radius,radius:-radius]=np.einsum("cmnij,ij->cmn",support,weights)
    return result.reshape(values.shape)


def run_models(np, a, b, trained, held, column, metrics, parameters):
    candidates=dict(identity=[(0,False)], gain=[(0,True)],
                    blurLeft=[(i,False) for i in range(1,len(a)) if parameters[i]["side"]=="left"],
                    blurRight=[(i,False) for i in range(1,len(a)) if parameters[i]["side"]=="right"],
                    blurEitherGain=[(i,True) for i in range(1,len(a))])
    fit={}
    for model,variants in candidates.items():
        scores=[]
        for i,free in variants:
            left,right=a[i,trained,column],b[i,trained,column]
            gain=1.
            if free:
                power=np.dot(left,left)
                if power<=0:
                    continue
                gain=float(np.dot(left,right)/power)
                if gain<=0 or not np.isfinite(gain):
                    continue
            loss=float(np.sum((gain*left-right)**2))
            if np.isfinite(loss):
                scores.append((loss,i,gain))
        if not scores:
            fit[model]=dict(status="REJECT_NONPOSITIVE_OR_RANK")
            continue
        loss,i,gain=min(scores,key=lambda row:row[0])
        predicted=gain*a[i,held]
        target=b[i,held]
        baseline=a[0,held]-b[0,held]
        observed={}
        for name,j in metrics.items():
            sse=float(np.sum((predicted[:,j]-target[:,j])**2))
            reference=float(np.sum(baseline[:,j]**2))
            observed[name]=dict(sse=sse,identitySse=reference,
                rmsRatioToIdentity=float(np.sqrt(sse/reference)) if reference else None,
                improved=sse<reference if reference else None)
        fit[model]=dict(status="EVALUATED",blur=parameters[i],gain=gain,trainingSse=loss,held=observed)
    return fit


def compare(np,angular,source,x,y,left,right,archived,folds,policy,grid,spatial):
    angular["reproduce_reference"](np,source,x,y,left[0],right[0],archived,grid)
    shape=(len(np.unique(y)),len(np.unique(x)))
    radius=policy["kernelRadiusArcsec"]
    assert grid["sampleStepArcsec"]==1 and radius==2
    params=[dict(side="none",sigmaArcsec=0)]+[dict(side=side,sigmaArcsec=sigma)
                                for side in ("left","right") for sigma in policy["gaussianSigmaArcsec"]]
    aa,bb=[left[0]]+left[1:]+[left[0]]*(len(left)-1),[right[0]]*len(right)+right[1:]
    a,b=np.stack(aa),np.stack(bb)
    assert a.shape==b.shape and len(params)==len(a) and left[0].shape[-1]==shape[0]*shape[1]
    supported=np.isfinite(a).all(axis=(0,1)) & np.isfinite(b).all(axis=(0,1))
    phase=archived["phaseArcsec"]
    assert phase==folds["phaseArcsec"]
    width=grid["blockWidthArcsec"]
    gx,gy=np.floor_divide(x-phase,width),np.floor_divide(y-phase,width)
    found={}
    original=[]
    left_values,right_values=[],[]
    for row in archived["rows"]:
        i,j=row["cell"]
        selected=supported & (gx==i) & (gy==j)
        count=int(selected.sum())
        assert count<=row["commonPoints"]
        accepted=count>=grid["minimumCommonSamplesPerBlock"]
        original.append(dict(cell=[i,j],before=row["commonPoints"],matchedCenters=count,retained=accepted))
        if accepted:
            found[(i,j)]=len(left_values)
            left_values.append(a[:,:,selected].mean(axis=-1)/1e17)
            right_values.append(b[:,:,selected].mean(axis=-1)/1e17)
    cases=[]
    names=source["METRICS"]
    metrics={name:names.index(name) for name in policy["testMetrics"]}
    for fold in folds["folds"]:
        chosen={key:[tuple(point) for point in fold[key] if tuple(point) in found] for key in ("training","held")}
        assert not set(chosen["training"]).intersection(chosen["held"])
        viable=(len(chosen["training"])>=spatial["trainingMinimumBlocks"] and
                len(chosen["held"])>=spatial["testMinimumBlocks"])
        case=dict(axis=fold["axis"],trainingDirection=fold["trainingDirection"],priorStatus=fold["status"],
                  status="EVALUATED" if viable else "INSUFFICIENT_SUPPORT",
                  training=chosen["training"],held=chosen["held"])
        if viable:
            train,held=([found[key] for key in chosen[name]] for name in ("training","held"))
            result=run_models(np,np.stack(left_values,axis=1),np.stack(right_values,axis=1),
                              train,held,names.index(policy["fitMetric"]),metrics,params)
            assert result.keys()==set(policy["models"])
            case["models"]=result
        cases.append(case)
    return dict(phaseArcsec=phase,originalCommonSky=archived["commonPoints"],
                commonSkyFullFootprint=int(supported.sum()),originalBlocks=len(original),
                retainedBlocks=len(found),referenceProjectionReproduced=True,blocks=original,cases=cases)


def main(runtime,cubes,baseline,spatial_root,angular_root,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    pins=policy["inputs"]
    producer=read(baseline/"verifica.py",pins["producer"])
    grid=json.loads(read(baseline/"protocollo.json",pins["grid"]))
    curve_doc=json.loads(read(baseline/"segmenti.json",pins["curve"]))
    original=json.loads(read(baseline/"riscontro-finale.json",pins["original"]))
    folds=json.loads(read(spatial_root/"riscontro.json",pins["folds"]))
    spatial=json.loads(read(spatial_root/"protocollo.json",pins["foldPolicy"]))
    assert folds["overlapSha256"]==pins["original"]==spatial["overlapSha256"]
    source=dict(__name__="m8_pinned_common_sky",__file__=str(baseline/"verifica.py"))
    exec(compile(producer,source["__file__"],"exec"),source)
    angular=dict(__name__="m8_pinned_angular",__file__=str(angular_root/"misura.py"))
    exec(compile(read(Path(angular["__file__"]),pins["angularProducer"]),angular["__file__"],"exec"),angular)
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    curve=np.array(curve_doc["curves"]["B"]["points"])
    assert np.all(np.diff(curve[:,0])>0) and abs(np.trapezoid(curve[:,1],curve[:,0])-103.38)<.03
    origin=SkyCoord(*grid["originIcrsDegrees"],unit="deg")
    field=np.arange(-grid["extentArcsec"],grid["extentArcsec"],grid["sampleStepArcsec"])
    x,y=(v.ravel() for v in np.meshgrid(field,field))
    sky=SkyCoord(lon=x,lat=y,unit="arcsec",frame=origin.skyoffset_frame()).icrs
    projections=[]
    for i,item in enumerate(source["CUBES"],1):
        values,meta=source["sample_cube"](np,fits,WCS,cubes/f"MUSE-{i}-6500-6650.fits", item,sky,curve,grid)
        views=[values]+[smooth(np,values,(len(field),len(field)),policy["kernelRadiusArcsec"],sigma)
                        for sigma in policy["gaussianSigmaArcsec"]]
        projections.append((views,meta))
    pairs=[]
    for ((a,am),(b,bm)), old, split in zip(combinations(projections,2),original["pairs"],folds["pairs"],strict=True):
        assert (am["arcfile"],bm["arcfile"])==(old["left"],old["right"])==(split["left"],split["right"])
        grids=[compare(np,angular,source,x,y,a,b,ref,partition,policy,grid,spatial)
               for ref,partition in zip(old["grids"],split["grids"],strict=True)]
        pairs.append(dict(left=am["arcfile"],right=bm["arcfile"],grids=grids))
    assert sum(len(g["cases"]) for pair in pairs for g in pair["grids"])==24
    report=dict(schema="BKL046_M8_MUSE_PSF_SENSITIVITY_V1",pairs=pairs,policySha256=PIN,
        gaussianSigmaArcsec=policy["gaussianSigmaArcsec"],kernelRadiusArcsec=policy["kernelRadiusArcsec"],
        fitMetric=policy["fitMetric"],cubes=[dict(arcfile=m["arcfile"],sha256=m["sha256"]) for _,m in projections],
        heldOutcomesUsedForFit=False,effectivePsfMeasured=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))