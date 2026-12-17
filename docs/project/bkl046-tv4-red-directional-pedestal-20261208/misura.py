"""Measure directional transfer of aperture pedestals in held TV4 RED contrasts."""
from collections import defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def exact(path, sha):
    raw=path.read_bytes()
    if digest(raw)!=sha:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def aperture(np, tile, side, fy, fx):
    dy,dx=int(fy>0),int(fx>0)
    h,w=tile.shape[0]-dy,tile.shape[1]-dx
    if dx or dy:
        interpolated=np.zeros((h,w))
        for y,wy in ((0,1-fy),(1,fy)):
            for x,wx in ((0,1-fx),(1,fx)):
                if wy*wx:
                    interpolated+=wy*wx*tile[y:y+h,x:x+w]
    else:
        interpolated=tile
    result=[]
    for y in range(0,h-side+1,side+dy):
        for x in range(0,w-side+1,side+dx):
            result.append(interpolated[y:y+side,x:x+side].sum())
    return np.asarray(result)


def main(runtime, baseline, flat, bias, output):
    root=Path(__file__).parent
    plan=json.loads(exact(root/"protocollo.json","4481b2a6aa16f4843d3ed885f45e871dbbffb7befd290031d1b4dbab6b0aed44"))
    script=baseline/"test_resampling_covariance_red.py"
    source=exact(script,plan["baselineSha256"]).decode()
    expected=json.loads(exact(baseline/"riscontro.json",plan["reportSha256"]))
    old_plan=baseline/"protocollo.json"
    exact(old_plan,plan["protocolSha256"])
    sys.path.insert(0,str(runtime))
    import numpy as np
    pairs=[]

    def record(a,b,role,exposure,rows):
        x0,x1=plan["edges"][0],plan["edges"][-1]
        images=(a[x0:x1,x0:x1],b[x0:x1,x0:x1])
        assert all(np.isfinite(v).all() and v.min()>=0 and v.max()<15000 for v in images)
        contrast=(a-b)/np.sqrt(2)
        edges=plan["edges"]
        tiles={(y,x):contrast[edges[y]:edges[y+1],edges[x]:edges[x+1]]
               for y in range(3) for x in range(3)}
        measures={tuple(phase):{key:aperture(np,tile,plan["apertureSide"],*phase)
                               for key,tile in tiles.items()}
                  for phase in plan["phaseYX"]}
        pairs.append(dict(role=role,integrationMs=exposure,
                          frames=[r["files"]["fit"]["name"] for r in rows],measures=measures))

    hook="    a,b=[data(r,source,experiment) for r in rows]"
    assert source.count(hook)==1
    replay=output.with_suffix(".baseline.json")
    argv=sys.argv
    try:
        sys.argv=[str(script),*(str(p) for p in (runtime,root/"support",flat,bias,old_plan,replay))]
        with redirect_stdout(StringIO()):
            exec(compile(source.replace(hook,hook+"\n    record(a,b,role,t,rows)"),str(script),"exec"),
                 dict(__file__=str(script),__name__="held_tv4_directional",record=record))
    finally:
        sys.argv=argv
    assert json.loads(replay.read_bytes())==expected
    assert len(pairs)==7 and len({frame for p in pairs for frame in p["frames"]})==14
    training=sorted((p for p in pairs if p["role"]=="train"),key=lambda row:row["integrationMs"])
    dark=[p for p in pairs if p["role"]=="BIAS"]
    reports=[]
    for p in pairs:
        role=p["role"]
        if role=="train":
            continue
        t=p["integrationMs"]
        if role=="heldout":
            left=max((r for r in training if r["integrationMs"]<t),key=lambda r:r["integrationMs"])
            right=min((r for r in training if r["integrationMs"]>t),key=lambda r:r["integrationMs"])
            fraction=(t-left["integrationMs"])/(right["integrationMs"]-left["integrationMs"])
            variance_refs=((left,1-fraction),(right,fraction))
        else:
            variance_refs=((next(r for r in dark if r is not p),1),)
        for phase,tiles in p["measures"].items():
            means={key:float(v.mean()) for key,v in tiles.items()}
            for (y,x),v in tiles.items():
                target=(y,x)
                sigma=np.sqrt(sum(weight*r["measures"][phase][target].var(ddof=1)
                                  for r,weight in variance_refs))
                assert np.isfinite(sigma) and sigma>0
                predictions=dict(none=0,
                    allOtherTiles=float(np.mean([m for key,m in means.items() if key!=target])),
                    sameSensorRow=float(np.mean([m for (a,b),m in means.items() if a==y and b!=x])),
                    sameSensorColumn=float(np.mean([m for (a,b),m in means.items() if a!=y and b==x])))
                assert all(len([key for key in means if key!=target and key[i]==target[i]])==2 for i in (0,1))
                metrics={name:dict(absMeanErrorDn=abs(means[target]-m),
                                   thresholdCount=int(np.count_nonzero(abs(v-m)>plan["standardThreshold"]*sigma)))
                         for name,m in predictions.items()}
                reports.append(dict(role=role,integrationMs=t,frames=p["frames"],phaseYX=phase,
                    targetTile=target,samples=len(v),sigmaDn=float(sigma),metrics=metrics,
                    varianceFrames=[r["frames"] for r,_ in variance_refs]))
    assert len(reports)==4*4*9
    grouped=defaultdict(list)
    for row in reports:
        grouped[f'{row["role"]}/{row["integrationMs"]}/{list(row["phaseYX"])}'].append(row)
    summary={}
    for key,rows in grouped.items():
        total=sum(r["samples"] for r in rows)
        summary[key]={name:dict(medianTileAbsMeanErrorDn=median(r["metrics"][name]["absMeanErrorDn"] for r in rows),
                               thresholdFraction=sum(r["metrics"][name]["thresholdCount"] for r in rows)/total)
                      for name in rows[0]["metrics"]}
    result=dict(schema="BKL046_TV4_RED_DIRECTIONAL_PEDESTAL_TRANSFER_V1",historicalReportExact=True,
        protocolSha256="4481b2a6aa16f4843d3ed885f45e871dbbffb7befd290031d1b4dbab6b0aed44",flatTrainingExposuresMs=[r["integrationMs"] for r in training],
        flatHeldExposuresMs=[p["integrationMs"] for p in pairs if p["role"]=="heldout"],
        biasPairs=len(dark),details=reports,summary=summary,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))