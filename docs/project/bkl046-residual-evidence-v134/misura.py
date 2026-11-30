"""Measure holdout sensitivity to the spatial choice of registration anchors."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def checked(path,expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected,path
    return json.loads(raw)


def describe(np,values):
    return dict(median=float(np.median(values)),p90=float(np.quantile(values,.9)),
                maximum=float(np.max(values)))


def main(root,prior,covar,deps,pin):
    sys.path.insert(0,str(deps))
    import numpy as np
    assert np.__version__=="2.3.5"
    p=checked(root/"protocollo.json",pin)
    base=checked(prior/"riepilogo.json",p["centers"])
    formal=checked(covar/"riepilogo.json",p["covariance"])
    errs={(cell["observation"],cell["chip"]):{r["sourceId"]:r["gaiaFormalRmsPx"] for r in cell["rows"]}
          for cell in formal["fields"]}
    rng=np.random.Generator(np.random.PCG64(p["seed"]))
    targets=[]
    methods=("translation","affine")
    for cell in base["fields"]:
        training=[r for r in cell["rows"] if r["state"]=="MEASURED" and r["role"]=="training"]
        holdout=[r for r in cell["rows"] if "heldout" in r]
        tr_ids,te_ids=([r["sourceId"] for r in rows] for rows in (training,holdout))
        assert tr_ids==cell["result"]["trainingIds"] and te_ids==cell["result"]["holdoutIds"]
        assert set(tr_ids).isdisjoint(te_ids)
        tr_x=np.array([r["projection"] for r in training])
        tr_y=np.array([r["center"] for r in training])
        te_x=np.array([r["projection"] for r in holdout])
        te_y=np.array([r["center"] for r in holdout])
        origin=tr_x.mean(axis=0)

        def features(x):
            return np.column_stack((np.ones(len(x)),(x-origin)/1000))

        tr_f,te_f=(features(x) for x in (tr_x,te_x))

        def fit(indices):
            design=tr_f[indices]
            delta=tr_y[indices]-tr_x[indices]
            if (len(indices)<8 or min(np.ptp(tr_x[indices],axis=0))<p["minSpan"]
                    or np.linalg.cond(design)>p["maxCondition"]):
                return None
            affine,_,rank,_=np.linalg.lstsq(design,delta,rcond=None)
            if rank!=p["minRank"]:
                return None
            translate=np.zeros((3,2))
            translate[0]=np.median(delta,axis=0)
            return np.array([translate,affine])

        original=fit(np.arange(len(training)))
        assert original is not None
        predicted=te_x+te_f@original
        observed_error=np.linalg.norm(predicted-te_y,axis=2)
        for i,method in enumerate(methods):
            assert np.max(np.abs(observed_error[i]-[row["heldout"][method] for row in holdout]))<1e-12

        blocks=[]
        for size in p["blockSizes"]:
            quadrant=np.floor(tr_x/size).astype(int)
            point_blocks=np.floor(te_x/size).astype(int)
            tiles=np.unique(quadrant,axis=0)
            indices=[np.flatnonzero((quadrant==tile).all(axis=1)) for tile in tiles]
            assert sum(len(x) for x in indices)==len(training)
            replicas=[]
            for _ in range(p["draws"]):
                selection=rng.integers(len(tiles),size=len(tiles))
                value=fit(np.concatenate([indices[i] for i in selection]))
                if value is not None:
                    replicas.append(value)
            assert len(replicas)>=200
            bank=np.array(replicas)
            res=np.linalg.norm(te_f@(bank-original),axis=3)
            p90=np.quantile(res,.9,axis=0)
            omitted=np.full_like(observed_error,np.nan)
            tile_rows=[]
            for tile,ix in zip(tiles,indices,strict=True):
                held=(point_blocks==tile).all(axis=1)
                dropped=fit(np.delete(np.arange(len(training)),ix))
                result=dict(tile=tile.tolist(),trainingExcluded=len(ix),holdout=int(held.sum()),valid=dropped is not None)
                tile_rows.append(result)
                if dropped is not None:
                    omitted[:,held]=np.linalg.norm(te_x[held]+te_f[held]@dropped-te_y[held],axis=2)
            valid=np.isfinite(omitted).all(axis=0)
            methods_stats={}
            for i,method in enumerate(methods):
                methods_stats[method]=dict(registrationP90BySource=describe(np,p90[i]),
                                           countObservedUnderOwnP90=int((observed_error[i]<=p90[i]).sum()),
                                           leaveBlock=describe(np,omitted[i,valid]),
                                           sameSubsetOrdinary=describe(np,observed_error[i,valid]))
            sources=[]
            for i, sid in enumerate(te_ids):
                sources.append(dict(sourceId=sid,trainBlockAbsent=not bool(valid[i]),
                                    registrationP90={method:float(p90[j,i]) for j,method in enumerate(methods)},
                                    leaveBlockError={method:float(omitted[j,i]) for j,method in enumerate(methods)} if valid[i] else {},
                                    baseError={method:float(observed_error[j,i]) for j,method in enumerate(methods)}))
            blocks.append(dict(size=size,acceptedDraws=len(bank),occupiedBlocks=len(tiles),validLeaveBlock=int(valid.sum()),
                               byMethod=methods_stats,tiles=tile_rows,rows=sources))
        q=errs[cell["observation"],cell["chip"]]
        assert set(q)==set(te_ids)
        targets.append(dict(observation=cell["observation"],chip=cell["chip"],holdout=len(holdout),training=len(training),
                            gaiaFormalRms=describe(np,list(q.values())),blocks=blocks))
    assert len(targets)==4 and sum(cell["holdout"] for cell in targets)==1048
    report=dict(schema=p["schema"],protocolSha256=pin,fields=targets,modelSensitivityOnly=True,
                noIndependentPointing=True,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/"riepilogo.json").open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
