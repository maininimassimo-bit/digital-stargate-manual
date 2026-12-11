"""Compare aperture covariance with the same single-exposure operator in both fields."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


def patch(code, token, replacement):
    if code.count(token)!=1:
        raise ValueError(f"Frozen instrumentation boundary changed: {token}")
    return code.replace(token,replacement,1)


def inspect(root,runtime,engine,scipy,output):
    prior=root/"BKL046-Orion-Drizzle-Covarianza-Lineare-20261209"
    n11=root/"BKL046-N11B-Drizzle-Covarianza-Piano-Uscita-20261209"
    path=prior/"misura.py"
    source=path.read_bytes()
    if sha256(source).hexdigest()!="0f1c9ad95d6f0336fd8d77a079a25938f39cbb13a9b5ba62bbd015b34abec8c8":
        raise ValueError("Frozen operator source changed")
    ref="004472c5189269c24d00cc6f6ee0f2c2aa17a42ed05eced8efd59c5c12ce5cb7"
    n11_bytes=(n11/"riscontro.json").read_bytes()
    n11_pin=sha256(n11_bytes).hexdigest()
    if n11_pin!="b035a0c303ebb614615b3cc4316ed09e40c1e86cfac9e2d407a7247934a2a57a":
        raise ValueError("N11B pin changed")
    source=patch(source.decode(),'        for frame in selected:','        for frame_index,frame in enumerate(selected):')
    source=patch(source,'            variance+=np.sum(response**2,axis=0)\n            full+=np.sum((response@contrast.T)**2,axis=0)', '''            variance_here=np.sum(response**2,axis=0)
            full_here=np.sum((response@contrast.T)**2,axis=0)
            variance+=variance_here
            full+=full_here
            for radius,weight,v in zip(RADII,contrast,full_here,strict=True):
                independent=float(np.sqrt((weight**2)@variance_here))
                complete=float(np.sqrt(v))
                if min(independent,complete)<=0:
                    raise ValueError("Degenerate single-exposure variance")
                individual.append(dict(source=source,visit=visit,frame=pair[frame_index],scaleArcsec=scale,
                                       radius=radius,pixfrac=pixfrac,diagonal=independent,complete=complete,
                                       ratio=complete/independent))''')
    individual=[]
    old=sys.argv
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        replay=Path(temp)/"replica.json"
        args=(root/"BKL046-Orion-Drizzle-Covarianza-Aperture-20261209",
              root/"BKL046-Orion-Drizzle-Pixfrac-Supporto-Identico-20261209",
              root/"BKL046-Orion-F658N-Drizzle-apertura-indipendente-20261204",
              root/"BKL046-N11B-Drizzle-Pixfrac-Supporto-Identico-20261209",
              root,runtime,engine,scipy,replay)
        try:
            sys.argv=[str(path),*(str(value) for value in args)]
            exec(compile(source,str(path),"exec"),dict(__name__="__main__",individual=individual))
        finally:
            sys.argv=old
        if sha256(replay.read_bytes()).hexdigest()!=ref:
            raise ValueError("Previous pair operator was not reproduced")
    from statistics import median
    single=[r for r in json.loads(n11_bytes)["results"] if r["phase"]==0 and r["band"]=="f658n"]
    if len(single)!=32 or len(individual)!=32:
        raise ValueError("Unexpected shared roster size")
    def key(r):
        return r["scaleArcsec"],r["radius"],r["pixfrac"]
    def groups(seq):
        return {k:median(r["ratio"] for r in seq if key(r)==k) for k in sorted({key(r) for r in seq})}
    a,b=groups(single),groups(individual)
    if a.keys()!=b.keys() or len(a)!=8:
        raise ValueError("Shared scales, radii, and pixfrac changed")
    def metric(pred,obs):
        err=[abs(pred[key(r)]/r["ratio"]-1) for r in obs]
        return dict(cases=len(err),withinTenPercent=sum(x<=.1 for x in err),medianRelativeError=median(err))
    result=dict(sourceSha256=dict(n11=n11_pin,orionPairReplay=ref),
                rows=individual,arms=[dict(scale=k[0],radius=k[1],pixfrac=k[2],medianN11B=a[k],
                    medianOrion=b[k],relativeGapN11BtoOrion=a[k]/b[k]-1)
                    for k in a],
                predictingN11B=metric(b,single),predictingOrion=metric(a,individual),singleExposureBothFields=True,
                previousPairReplayVerified=True,outputSupportIndependenceProven=False,
                detectorCovarianceMeasured=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    inspect(*(Path(v) for v in sys.argv[1:]))

