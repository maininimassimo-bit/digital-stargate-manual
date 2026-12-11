"""Certify a prespecified Orion aperture subset by projecting each input basis vector."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

mc,transfer,parent,matched,archive,runtime,engine,scipy,output=map(Path,sys.argv[1:])
pins={
    "mcCode":"b7b71baf4903ad51a2b7ba6159ea5790389956da65e933adfb6f57ae3b555d91",
    "mcResult":"28672bb89f355648664b770014ea9c773e8566bb3d150b1dd5cf51f0058ea1e8",
    "transferCode":"7d98dd71e8db298df2a77f240ce01ebdefbbe151d9e8d304044ebc7192b73bbc",
    "transferResult":"ed865b0db53b9bbc3502d0c11a3c02d6a7e300b108f7aed66230d488de2fea75",
}
# First eligible source in each archived, pre-covariance detector-photometry roster.
roster={"150s":"1/1085/222","509s":"2/1344/166"}
RADII=(.10,.25)


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def exact(source,token,value):
    if source.count(token)!=1:
        raise ValueError(f"Different aperture instrumentation boundary: {token}")
    return source.replace(token,value)


source=mc/"misura.py"
mc_tree=ast.parse(read(source,"mcCode"))
area,=[node for node in mc_tree.body if isinstance(node,ast.FunctionDef) and node.name=="area_weights"]
area_scope={"coefficients":{},"RADII":RADII}
exec(compile(ast.Module(body=[area],type_ignores=[]),str(source),"exec"),area_scope)
reference=json.loads(read(mc/"riscontro.json","mcResult"))
observed={(r["visit"],r["source"],r["scaleArcsec"],r["radius"],r["pixfrac"]):r
          for r in reference["cases"] if r["source"]==roster[r["visit"]]}
if len(observed)!=16:
    raise ValueError("Pinned two-source Monte Carlo roster differs")
rows=[]


def compute(np,source,visit,pair,scale,ring,all_support,design,selected,coadd):
    if source!=roster[visit]:
        return
    common=all_support[.7]&all_support[1.]
    background=ring&common
    weights=area_scope["area_weights"](np,scale,common.shape)
    if not all(common[w>0].all() for w in weights.values()):
        raise ValueError("Pinned aperture incomplete")
    support=background|np.logical_or.reduce([w>0 for w in weights.values()])
    X=design[background]
    if np.linalg.matrix_rank(X)!=3:
        raise ValueError("Pinned background incomplete")
    p=np.linalg.pinv(X)
    linear=[]
    for w in weights.values():
        c=w.copy()
        c[background]-=(w.ravel()@design.reshape(-1,3))@p
        linear.append(c[support])
    contrast=np.asarray(linear)
    rng=np.random.Generator(np.random.PCG64(49122))
    for pixfrac in (.7,1.):
        variance=np.zeros(int(support.sum()))
        full=np.zeros(len(RADII))
        max_relative=0.
        count=0
        for frame in selected:
            rate=frame["noiseElectrons"]
            active=np.argwhere(frame["weights"]>0)
            response=np.empty((len(active),int(support.sum())))
            work=np.zeros(rate.shape,dtype=np.float32)
            target=dict(frame,science=work)
            for i,(y,x) in enumerate(active):
                work[y,x]=rate[y,x]
                image,w=coadd([target],scale,pixfrac,"gaia",0.)
                if not ((w>0)&np.isfinite(image))[support].all():
                    raise ValueError("Basis projection lost frozen support")
                response[i]=image[support]
                work[y,x]=0
            # Verify superposition against the same engine on a broadband draw.
            coefficients=rng.standard_normal(len(active))
            for (y,x),v in zip(active,coefficients,strict=True):
                work[y,x]=rate[y,x]*v
            combined,w=coadd([target],scale,pixfrac,"gaia",0.)
            direct=combined[support]
            delta=float(np.linalg.norm(direct-coefficients@response)/np.linalg.norm(direct))
            if delta>3e-7:
                raise ValueError("Frozen operator failed superposition")
            max_relative=max(max_relative,delta)
            variance+=np.sum(response**2,axis=0)
            full+=np.sum((response@contrast.T)**2,axis=0)
            count+=len(active)
        for radius,weight,v in zip(RADII,contrast,full,strict=True):
            independent=float(np.sqrt((weight**2)@variance))
            full_std=float(np.sqrt(v))
            m=observed[(visit,source,scale,radius,pixfrac)]
            ratio=full_std/independent
            if (m["pair"]!=pair or m["supportPixels"]!=int(support.sum())
                    or m["annulusPixels"]!=int(background.sum())):
                raise ValueError("Comparison support differs")
            rows.append(dict(source=source,visit=visit,pair=pair,scaleArcsec=scale,radius=radius,pixfrac=pixfrac,
                basisProjections=count,superpositionRelativeL2=max_relative,full=full_std,
                diagonal=independent,exactRatio=ratio,monteCarloRatio=m["estimates"]["ratio"],
                relativeMonteCarloRatioError=(m["estimates"]["ratio"]/ratio)-1.))


source=read(transfer/"misura.py","transferCode").decode()
source=exact(source,'science=frame["data"].astype("float32"),exposure=frame["exposure"],',
             'science=frame["data"].astype("float32"),exposure=frame["exposure"],noiseElectrons=frame["sigma"],')
source=exact(source,'            both={}','            both={}\n            all_support={}')
needle='                common=ring&np.logical_and.reduce([(weight>0)&np.isfinite(img) for img,weight in out])'
source=exact(source,needle,
    '                all_support[pixfrac]=np.logical_and.reduce([(weight>0)&np.isfinite(img) for img,weight in out])\n'
    '                common=ring&all_support[pixfrac]')
needle='            for pixfrac, (available,difference) in both.items():'
source=exact(source,needle,
    '            compute(np,source_id,visit,list(pair),scale,ring,all_support,design,selected,coadd)\n'+needle)
args=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    try:
        sys.argv=[str(transfer/"misura.py"),*(str(value) for value in (parent,matched,archive,runtime,engine,scipy,replay))]
        exec(compile(source,str(transfer/"misura.py"),"exec"),
             {"__file__":str(transfer/"misura.py"),"compute":compute})
    finally:
        sys.argv=args
    if replay.read_bytes()!=read(transfer/"riscontro.json","transferResult"):
        raise ValueError("Earlier Orion case selection or measurements did not reproduce")
if len(rows)!=16:
    raise ValueError("Exact subset roster differs")
summary={}
for scale in (.025,.05):
    subset=[row for row in rows if row["scaleArcsec"]==scale]
    ratios=[row["exactRatio"] for row in subset]
    summary[str(scale)]=dict(n=len(subset),ratioRange=[min(ratios),max(ratios)],
                            maxAbsoluteRelativeMonteCarloError=max(abs(row["relativeMonteCarloRatioError"]) for row in subset))
report=dict(schema="BKL046_ORION_DRIZZLE_APERTURE_EXACT_LINEAR_V1",pins=pins,
            roster=roster,priorByteReproduced=True,exactWithinLinearModel=True,
            detectorCovarianceMeasured=False,nativeExecutions=0,scientificClosures=0,
            summary=summary,rows=rows)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")