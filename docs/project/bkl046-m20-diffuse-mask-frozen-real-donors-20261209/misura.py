"""Test a diffuse-emission mask frozen from real donor nights before any injection."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

archive,output=map(Path,sys.argv[1:])
root=archive/"BKL046-ZTF-M20-Fondo-Diffuso-Maschera-Nota-20261207"
pins={
    "controlla.py":"abca8b703840e4f8e58ad4b22143781f8f101aadcef0a8df07162067dd60cb8f",
    "riscontro.json":"a842033ce40af3c3be9a6e0905381f5621744b999e5992ee7e8587167783eb03",
}
threshold=2.
votes=(2,3)
profile_names=("ellipse30","ellipse120","circle")


def frozen(name):
    raw=(root/name).read_bytes()
    if sha256(raw).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def exact(source,needle,insertion):
    if source.count(needle)!=1:
        raise ValueError(f"Unexpected frozen boundary: {needle}")
    return source.replace(needle,needle+insertion)


reports=json.loads(frozen("riscontro.json"))
rows=[]
maps={}


def donor_masks(np, x, y, design, original, step):
    points=list(zip(x,y,strict=True))
    index={p:i for i,p in enumerate(points)}
    if len(index)!=len(points):
        raise ValueError("Repeated common cell")
    adjacent=[np.array([index[q] for q in (p,(p[0]-step,p[1]),(p[0]+step,p[1]),
                          (p[0],p[1]-step),(p[0],p[1]+step)) if q in index]) for p in points]
    def pick(other):
        centered=[]
        for level in other:
            fit=design@np.linalg.lstsq(design,level,rcond=None)[0]
            dev=level-fit
            dev-=np.median(dev)
            sigma=1.4826*np.median(np.abs(dev))
            if sigma<=0:
                raise ValueError("Invalid donor scale")
            centered.append(dev/sigma>threshold)
        count=np.asarray(centered).sum(axis=0)
        return {v:np.array([(count[js]>=v).any() for js in adjacent]) for v in votes}
    fits=[]
    for hold in range(len(original)):
        other=np.delete(original,hold,axis=0)
        if len(other)!=3:
            raise ValueError("Expected three separate donor nights")
        masks=pick(other)
        changed=original.copy()
        changed[hold]+=75*np.sin(x)
        negative_control=pick(np.delete(changed,hold,axis=0))
        if not all(np.array_equal(masks[v],negative_control[v]) for v in votes):
            raise ValueError("Held night influenced mask")
        fits.append(masks)
    return fits


def cache(np,x,y,design,original,size):
    masks=donor_masks(np,x,y,design,original,size)
    maps[size]=masks


def score(np,residual,design,original,hold,aperture,zero,delta,total,size,mode,case,level,night,oracle):
    maps_for_night=maps[size][hold]
    donor=np.median(np.delete(original,hold,axis=0),axis=0)
    differential=original[hold]-donor
    base_raw=residual(original[hold],design,zero)
    base_differential=residual(differential,design,zero)
    results={}
    for name,mask in (("unmasked",zero),*((f"donors{v}of3",maps_for_night[v]) for v in votes)):
        increase=residual(delta,design,mask)
        raw=residual(original[hold],design,mask)
        diff=residual(differential,design,mask)
        if any(x is None for x in (increase,raw,diff)):
            results[name]=dict(status="INSUFFICIENT_TRAINING",masked=int(mask.sum()))
            continue
        flux=float(increase[aperture].sum()/total)
        l2=float(np.linalg.norm((increase-delta)[aperture])/np.linalg.norm(delta[aperture]))
        offset_raw=float((raw-base_raw)[aperture].sum()/total)
        offset_differential=float((diff-base_differential)[aperture].sum()/total)
        science=abs(flux-1)<=.05 and l2<=.05
        results[name]=dict(status="MEASURED",masked=int(mask.sum()),maskedAperture=int((mask&aperture).sum()),
            flux=flux,l2=l2,signalPass=science,rawOffset=offset_raw,differentialOffset=offset_differential,
            rawJoint=science and abs(offset_raw)<=.05,differentialJoint=science and abs(offset_differential)<=.05)
    rows.append(dict(size=size,mode=mode,case=case,amplitude=level,night=night,
                     apertureCells=int(aperture.sum()),oracle=oracle["threeSigma"],results=results))


source=frozen("controlla.py").decode()
needle='            original=np.array([[np.median(n[i][1]) for i in common] for n in nights])'
source=exact(source,needle,'\n            cache(np,xs,ys,design,original,size)')
needle='                                        coverage=reference[mode][key]["templateCoverage"],scores=scores))'
source=exact(source,needle,
    '\n                        score(np,residual,design,original,hold,aperture,zero,delta,total,'
    'size,mode,pattern,amplitude,visit[0],scores)')
scope={"__name__":"fixed_donor_mask","cache":cache,"score":score}
exec(compile(source,str(root/"controlla.py"),"exec"),scope)
with TemporaryDirectory(dir=output.parent) as temp:
    replay=scope["main"](archive,Path(temp))
if replay!=reports:
    raise ValueError("Known-mask control no longer reproduces")
summary={}
for size in (32,16):
    for mode in profile_names:
        group=[r for r in rows if r["size"]==size and r["mode"]==mode]
        if len(group)!=reports["samples"][str(size)]["sharedCases"]:
            raise ValueError("Frozen covered roster differs")
        rules={}
        for name in ("unmasked","donors2of3","donors3of3"):
            items=[r["results"][name] for r in group]
            values=[x for x in items if x["status"]=="MEASURED"]
            rules[name]=dict(measured=len(values),signalPass=sum(x["signalPass"] for x in values),
                rawJoint=sum(x["rawJoint"] for x in values),differentialJoint=sum(x["differentialJoint"] for x in values),
                medianL2=median(x["l2"] for x in values),medianApertureExcluded=median(x["maskedAperture"] for x in values))
        summary[f"{size}/{mode}"]=dict(n=len(group),methods=rules,
                    oracleSignalPass=sum(r["oracle"]["recoveredSignal"] for r in group))

report=dict(schema="BKL046_M20_DIFFUSE_FIXED_REAL_DONOR_MASK_V1",pins=pins,thresholdSigma=threshold,
            maskGeneratedBeforeInjection=True,heldNightNegativeControlPassed=True,
            priorKnownMaskReproduced=True,sharedNightCount=4,summary=summary,rows=rows,
            masksUseKnownInjections=False,productionRuleQualified=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")