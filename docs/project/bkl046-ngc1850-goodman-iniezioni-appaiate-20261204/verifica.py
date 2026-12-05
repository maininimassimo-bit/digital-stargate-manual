"""Measure correlated Goodman ratio error by injecting one fixed sky roster in every exposure."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root,work,runtime,scipy,output=map(Path,sys.argv[1:])
source=root/"BKL046-NGC1850-Goodman-fit-congiunto-20261204"/"verifica.py"
source_pin="aab32c2045ce1e3b1b72093f8ba13cd95dbc84ce3a939b82f157abf4e9428c5e"
raw=source.read_bytes()
if sha256(raw).hexdigest()!=source_pin:
    raise ValueError("Pinned pair solver changed")
prefix=raw.decode().split("\nrecords=[]",1)[0].replace(
    "root,work,runtime,scipy,output=map(Path,sys.argv[1:])","root,work,runtime,scipy,output=paths",1)
ns={"paths":(root,work,runtime,scipy,output)}
exec(compile(prefix,str(source),"exec"),ns)
np=ns["np"]
context=ns["ns"]
SkyCoord,u=context["SkyCoord"],context["u"]
targets=context["ns"]["targets"]
frames,exposures,bias,flats=(ns[k] for k in ("frames","exposures","bias","flats"))
template,normalized_stamp,estimate,predict,window,fit,columns,lookup,quant=(
    ns[k] for k in ("template","normalized_stamp","estimate","predict","window","fit","columns","lookup","quant"))
ids,mag,indices=ns["ids"],ns["mag"],ns["indices"]
parent_pin="87ba96ec1253ab8871c1954c81462549c6eb3da329e8961d583e779b995ca4d0"
parent=source.parent/"riscontro.json"
prior_bytes=parent.read_bytes()
if sha256(prior_bytes).hexdigest()!=parent_pin:
    raise ValueError("Pinned joint fit report changed")
prior=json.loads(prior_bytes)
prior_frames={r["exposure"]:r for r in prior["frameRecords"]}
ratio_true=.145
radii=(5.4,7.2,9.5,13,16.5)
angles=tuple(range(0,360,18))
roster=[(f"{i:02d}-{angle:03d}",radius,angle,targets.directional_offset_by(angle*u.deg,radius*u.arcsec))
        for i,radius in enumerate(radii) for angle in angles]

def sky_values(frame,sky):
    ast=frame["astrometry"]
    origin=SkyCoord(*ast["boresightIcrs"],unit="deg")
    tangent=context["tangent"](origin,sky)
    return np.column_stack((tangent,np.ones(len(tangent))))@np.asarray(ast["transform"])

def features(data,region,positions,reference_tree):
    y,x,keep,_=region
    grid=np.stack((x,y),axis=-1)
    target_dist=np.min(np.linalg.norm(grid[:,:,None,:]-positions[None,None,:,:],axis=3),axis=2)
    ref_dist=reference_tree.query(grid.reshape(-1,2))[0].reshape(x.shape)
    sky=keep&(target_dist>=6.5)&(ref_dist>=2.8)
    if sky.sum()<35:
        return None
    local=(x-np.mean(x))/10.
    vertical=(y-np.mean(y))/10.
    values=data[sky]
    A=np.column_stack([np.ones(sky.sum()),local[sky],vertical[sky]])
    coeff=np.linalg.lstsq(A,values,rcond=None)[0]
    for _ in range(3):
        residual=values-A@coeff
        spread=max(1.,1.4826*np.median(abs(residual-np.median(residual))))
        weight=1/np.sqrt(1+(residual/(3*spread))**2)
        coeff=np.linalg.lstsq(A*weight[:,None],values*weight,rcond=None)[0]
    residual=values-A@coeff
    return [float(np.median(values)),float(np.hypot(*coeff[1:])),
            float(max(1.,1.4826*np.median(abs(residual-np.median(residual)))))]

records={}
for number,(band,original,header) in exposures.items():
    flat=flats[band]
    image=np.divide(original-bias,flat,out=np.full_like(original,np.nan),where=flat>.35)
    frame=frames[number]
    points=sky_values(frame,targets)
    if np.max(abs(points-np.asarray(frame["astrometry"]["targetPixels"])))>1e-8:
        raise ValueError("Nominal astrometry changed")
    reference=predict(frame,np.flatnonzero(mag<18.9))
    reference_tree=lookup(reference)
    stars=[]
    for i,loc in zip(indices,predict(frame,indices),strict=True):
        measurement=estimate(image,original,loc)
        if measurement is None:
            continue
        stamp=normalized_stamp(image,measurement["center"])
        if stamp is not None:
            stars.append(dict(holdout=ids[i]%3==0,loc=measurement["center"],stamp=stamp))
    train=[r for r in stars if not r["holdout"]]
    hold=[r for r in stars if r["holdout"]]
    if len(train)<30 or len(hold)<15: raise ValueError("Insufficient independent PSF samples")
    local=sorted(train,key=lambda r:np.linalg.norm(r["loc"]-np.mean(points,axis=0)))[:30]
    inject_psf=template(hold)
    versions={"field":template(train),"closest30":template(local)}
    target_region=window(points,image,reference)
    y,x,_,_=target_region
    target_features=features(image[y,x],target_region,points,reference_tree)
    if not target_features:
        raise ValueError("No reference sky pixels at target")
    candidates={}
    for token,distance,angle,sky in roster:
        here=sky_values(frame,sky)
        if np.min(reference_tree.query(here)[0])<3.1:
            continue
        try:
            region=window(here,image,np.vstack((reference,points)))
        except ValueError:
            continue
        yi,xi,_,_=region
        local_image=image[yi,xi]
        stats=features(local_image,region,here,reference_tree)
        if stats is not None:
            candidates[token]=(here,region,local_image,stats)
    offsets={}
    for measured in prior_frames[number]["results"]:
        model=measured["psf"],measured["background"]
        psf=versions[model[0]]
        actual=fit(image[y,x],psf,points,target_region,model[1])
        if max(abs(actual-np.asarray(measured["actualAdu"])))>1e-6:
            raise ValueError("Prior measurement not reproduced")
        out={}
        for token,(here,region,local_image,stats) in candidates.items():
            yi,xi,_,_=region
            a,b=columns(here,xi,yi,inject_psf)
            try:
                recovered=fit(local_image+actual[1]*(ratio_true*a+b),psf,here,region,model[1])
            except ValueError:
                continue
            if min(recovered)>0:
                out[token]=float(recovered[0]/recovered[1]/ratio_true)
        offsets[model]=out
    records[number]=dict(band=band,skyFeatures=target_features,
                         locations={token:items[3] for token,items in candidates.items()},recovery=offsets)

model_keys=list(records[next(iter(records))]["recovery"])
shared=set.intersection(*(set(record["recovery"][key]) for record in records.values() for key in model_keys))
if len(shared)<30:
    raise ValueError(f"Only {len(shared)} common sky positions")
keys=sorted(shared)
# Select nearby brightness, gradient and residual scale from the original background only.
distance=np.zeros(len(keys))
for record in records.values():
    values=np.asarray([record["locations"][key] for key in keys])
    q10,q90=np.quantile(values,[.10,.90],axis=0)
    distance+=np.sum(abs(values-np.asarray(record["skyFeatures"]))/np.maximum(q90-q10,1.),axis=1)
matched=[keys[i] for i in np.argsort(distance)[:max(16,len(keys)//3)]]
summaries=[]
for a in (236,237):
    for b in (233,234,235,238,239):
        left,right=records[a],records[b]
        for model in model_keys:
            ma=next(r for r in prior_frames[a]["results"] if (r["psf"],r["background"])==model)
            mb=next(r for r in prior_frames[b]["results"] if (r["psf"],r["background"])==model)
            observed=ma["ratio"]/mb["ratio"]
            samples=[]
            for name,locations in (("all",keys),("similarBackground",matched)):
                ratios=[left["recovery"][model][key]/right["recovery"][model][key] for key in locations]
                lo,mid,hi=quant(ratios)
                samples.append(dict(group=name,n=len(ratios),nullQ05MedianQ95=[lo,mid,hi],
                                    observedWithinNullCentral90=lo<=observed<=hi,
                                    diagnosticBiasSensitivity=[observed/hi,observed/lo]))
            summaries.append(dict(HalphaExposure=a,comparisonExposure=b,comparisonFilter=right["band"],
                                  psf=model[0],background=model[1],measured=observed,samples=samples))
out=dict(schema="BKL046_NGC1850_GOODMAN_PAIRED_NULL_V1",sourceSha256=source_pin,priorReportSha256=parent_pin,
         injectedRatioSameInEveryBand=ratio_true,skyCoordinatesMatched=True,tested=len(roster),
         commonLocations=keys,similarBackgroundLocations=matched,
         observationOrder=[dict(token=token,offsetArcsec=radius,positionAngleDegrees=angle) for token,radius,angle,_ in roster],
         backgroundOnlyStratification=True,detailedComparisons=summaries,independentSpectrumVerified=False,
         nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    f.write(json.dumps(out,indent=2,sort_keys=True,allow_nan=False)+"\n")

