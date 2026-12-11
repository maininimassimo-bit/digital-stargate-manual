"""Test bounded common-sky translations with the M8 folds held fixed."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

PIN = "e56b397b770c6c5f8080cafe8d9d7a451e84b61867c9378dbd59dd43bf8c6906"


def read(path, pin):
    data = path.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return data


def fit_models(np,left,right,column,train,models):
    fitted={}
    target=right[train,column]
    for model in models:
        candidates=[]
        for i in range(len(left)) if model in ("shift","shiftGain") else [0]:
            design=left[i,train,column]
            gain=1.0
            if model in ("gain","shiftGain"):
                power=np.dot(design,design)
                if power<=0:
                    continue
                gain=float(np.dot(design,target)/power)
                if not np.isfinite(gain) or gain<=0:
                    continue
            train_sse=float(np.sum((gain*design-target)**2))
            if np.isfinite(train_sse):
                candidates.append((train_sse,i,gain))
        if candidates:
            fitted[model]=min(candidates,key=lambda row:row[0])
    return fitted


def reproduce_reference(np,source,x,y,left,right,archived,grid):
    phase=archived["phaseArcsec"]
    outcome=source["blocks"](np,(x,y),left,right,phase,grid)
    assert outcome["commonPoints"]==archived["commonPoints"]
    assert outcome["insufficientBlocks"]==archived["insufficientBlocks"]
    for raw,expected in zip(outcome["rows"],archived["rows"],strict=True):
        assert tuple(raw["cell"])==tuple(expected["cell"]) and raw["commonPoints"]==expected["commonPoints"]
        for side in ("left","right"):
            a,b=np.array(raw[side]),np.array(expected[side])
            assert np.all(abs(a-b)<=1e-10*np.maximum(np.maximum(abs(a),abs(b)),1e9))


def compare(np,source,x,y,left,right,archived,folds,policy,grid,spatial,common):
    reproduce_reference(np,source,x,y,left[0],right,archived,grid)
    width=grid["blockWidthArcsec"]
    phase=archived["phaseArcsec"]
    assert phase==folds["phaseArcsec"]
    grid_x,grid_y=np.floor_divide(x-phase,width),np.floor_divide(y-phase,width)
    details=[]
    retained={}
    left_data,right_data=[],[]
    for row in archived["rows"]:
        a,b=row["cell"]
        mask=common & (grid_x==a) & (grid_y==b)
        count=int(mask.sum())
        assert count<=row["commonPoints"]
        keep=count>=grid["minimumCommonSamplesPerBlock"]
        details.append(dict(cell=[a,b],before=row["commonPoints"],after=count,retained=keep))
        if keep:
            retained[(a,b)]=len(left_data)
            left_data.append(left[:,:,mask].mean(axis=-1)/1e17)
            right_data.append(right[:,mask].mean(axis=-1)/1e17)
    cases=[]
    names=source["METRICS"]
    for prior in folds["folds"]:
        chosen={key:[tuple(point) for point in prior[key] if tuple(point) in retained] for key in ("training","held")}
        assert not set(chosen["training"]).intersection(chosen["held"])
        viable = (len(chosen["training"])>=spatial["trainingMinimumBlocks"] and
                  len(chosen["held"])>=spatial["testMinimumBlocks"])
        case=dict(axis=prior["axis"],trainingDirection=prior["trainingDirection"],priorStatus=prior["status"],
                  status="EVALUATED" if viable else "INSUFFICIENT_SUPPORT",
                  training=chosen["training"],held=chosen["held"])
        if viable:
            train,held=([retained[cell] for cell in chosen[key]] for key in ("training","held"))
            a=np.stack(left_data,axis=1)
            b=np.array(right_data)
            fit=fit_models(np,a,b,names.index(policy["fitMetric"]),train,policy["models"])
            case["models"]={}
            for model in policy["models"]:
                if model not in fit:
                    case["models"][model]=dict(status="REJECT_NONPOSITIVE_OR_RANK")
                    continue
                loss,i,gain=fit[model]
                prediction=gain*a[i,held]
                reference=a[0,held]
                target=b[held]
                held_metrics={}
                for name in policy["testMetrics"]:
                    k=names.index(name)
                    sse=float(np.sum((prediction[:,k]-target[:,k])**2))
                    denom=float(np.sum((reference[:,k]-target[:,k])**2))
                    held_metrics[name]=dict(sse=sse,identitySse=denom,
                        rmsRatioToIdentity=float(np.sqrt(sse/denom)) if denom else None,
                        improved=sse<denom if denom else None)
                case["models"][model]=dict(status="EVALUATED",shiftArcsec=policy["offsetsArcsec"][i],
                                           gain=gain,trainingSse=loss,held=held_metrics)
        cases.append(case)
    return dict(phaseArcsec=phase,originalCommonSky=archived["commonPoints"],
                commonSkyAllOffsets=int(common.sum()),originalBlocks=len(details),
                retainedBlocks=len(retained),referenceProjectionReproduced=True,blocks=details,cases=cases)


def main(runtime,cubes,baseline,spatial_root,output):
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
    offsets=policy["offsetsArcsec"]
    assert offsets[0]==[0,0] and len(offsets)==13
    sky=SkyCoord(lon=np.concatenate([x+dx for dx,dy in offsets]),
                 lat=np.concatenate([y+dy for dx,dy in offsets]),unit="arcsec",
                 frame=origin.skyoffset_frame()).icrs
    projections=[]
    for i, item in enumerate(source["CUBES"],1):
        values,meta=source["sample_cube"](np,fits,WCS,cubes/f"MUSE-{i}-6500-6650.fits", item,sky,curve,grid)
        views=values.reshape(len(source["METRICS"]),len(offsets),len(x)).transpose(1,0,2)
        projections.append((views,meta))
    pairs=[]
    for ((a,am),(b,bm)), old, split in zip(combinations(projections,2),original["pairs"],folds["pairs"],strict=True):
        assert (am["arcfile"],bm["arcfile"])==(old["left"],old["right"])==(split["left"],split["right"])
        common=np.isfinite(a).all(axis=(0,1)) & np.isfinite(b[0]).all(axis=0)
        grids=[compare(np,source,x,y,a,b[0],ref,partition,policy,grid,spatial,common)
               for ref,partition in zip(old["grids"],split["grids"],strict=True)]
        pairs.append(dict(left=am["arcfile"],right=bm["arcfile"],grids=grids))
    assert sum(len(g["cases"]) for pair in pairs for g in pair["grids"])==24
    report=dict(schema="BKL046_M8_MUSE_ANGULAR_REGISTRATION_V1",pairs=pairs,policySha256=PIN,offsetsArcsec=offsets,
        fitMetric=policy["fitMetric"],cubes=[dict(arcfile=m["arcfile"],sha256=m["sha256"]) for _,m in projections],
        heldOutcomesUsedForFit=False,effectivePsfMeasured=False,absoluteAstrometryCorrected=False,
        nativeExecutions=0,scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))