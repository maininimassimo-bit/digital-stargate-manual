from collections import Counter
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

base, match, packages, pam, engine, ledger, metrics, out=map(Path,sys.argv[1:])
def pin(path, expected):
    value=path.read_bytes()
    if sha256(value).hexdigest()!=expected:
        raise ValueError(f"{path.name} pin mismatch")
    return value

old=pin(engine,"2130da9dd4f42a0911ca1369203c583a4608bcd0a03a9bb6de11ce6e27161285").decode()
cut="\none,reg1=visit("
if old.count(cut)!=1: raise ValueError("Invalid photometry boundary")
sys.argv=[str(engine),str(base),str(match),str(out),str(packages),str(pam)]
ns={"__name__":"fixed_engine"}
exec(compile(old.split(cut)[0],str(engine),"exec"),ns)
np=ns["np"]
score_src=pin(metrics,"a2eabfbbf87954c7187709224fdf10bcd5426fafcb5aebc8cedf7f7878934cb9")
required={"weight_for","jumps","peaks","score"}
score_defs=[n for n in ast.parse(score_src).body if isinstance(n,ast.FunctionDef) and n.name in required]
if len(score_defs)!=len(required): raise ValueError("Metric definitions differ")
env={"ns":ns,"np":np}
exec(compile(ast.Module(body=score_defs,type_ignores=[]),str(metrics),"exec"),env)
prior=json.loads(pin(ledger,"4d8edb3dc8ac871446fc1383db8514eb098f7b371a555e1d66fbdf76e8fd2b7c"))
cases=[r["sourceOrdinal"] for r in prior["sources"] if all(r[v]["status"]=="SATURATED_CORE" for v in ("visit01","visit95"))
       and all(p["relativeCoreFlux"]<.01 for v in ("visit01","visit95") for p in r[v]["neighbourPeaks"])]
if len(cases)!=59: raise ValueError("Frozen population differs")
visits={
 "visit01":(ns["read"]("j6mf01b0q",10),ns["read"]("j6mf01b1q",340),"first","sourceExtension"),
 "visit95":(ns["read"]("j6mf95l3q",10),ns["read"]("j6mf95l4q",340),"second","targetExtension"),
}
side=18
p,q=np.mgrid[-side:side+1,-side:side+1]
rsq=p*p+q*q
ns["rsq"]=rsq

def cutout(data,pos):
    x,y=np.rint(pos).astype(int)
    a=data[y-side:y+side+1,x-side:x+side+1]
    if a.shape!=rsq.shape: raise ValueError("Cutout edges")
    return a

def normalized(science, dq, pam, pos, time):
    a,d,w=(cutout(v,pos) for v in (science,dq,pam))
    ring=(rsq>=100)&(rsq<=225)
    use=ring&(d==0)&np.isfinite(a)
    if use.sum()<.9*ring.sum(): raise ValueError("Sky unavailable")
    return (a.astype(float)-np.median(a[use]))*w/time, d==0

def warp(guide, good, linear, origin):
    x,y=(np.stack([q,p],-1)@linear.T+origin).transpose(2,0,1)
    x,y=x+side,y+side
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    valid=(ix>=0)&(iy>=0)&(ix<2*side)&(iy<2*side)
    ix,iy=np.clip(ix,0,2*side-1),np.clip(iy,0,2*side-1)
    dx,dy=x-ix,y-iy
    output=np.zeros_like(x)
    for ox,oy,weight in ((0,0,(1-dx)*(1-dy)),(1,0,dx*(1-dy)),(0,1,(1-dx)*dy),(1,1,dx*dy)):
        sample=guide[iy+oy,ix+ox]
        valid &= good[iy+oy,ix+ox]&np.isfinite(sample)
        output+=weight*sample
    return output*abs(np.linalg.det(linear)),valid

labels=("long_only","core_only","trail_hard","trail_taper_two","trail_taper_three")
measurements=[]
skips=Counter()
for i in cases:
    star=ns["sources"][i]
    for v,w in (("visit01","visit95"),("visit95","visit01")):
        short,long,key,chip=visits[v]
        guide_data,_,gkey,gchip=visits[w]
        sc,sd,S,det,_=short[star[chip]]
        lc,ld,L,longdet,_=long[star[chip]]
        gc,gd,G,gdet,_=guide_data[star[gchip]]
        if det!=longdet: raise ValueError("Long exposure chip mismatch")
        t=np.asarray(star[key]); g=np.asarray(star[gkey])
        target_long=L.all_world2pix(S.all_pix2world(t[None,:],0),0,quiet=True)[0]
        target_long+=np.asarray(prior["registration"][v][str(star[chip])]["translationPx"])
        try:
            ref,ref_ok=normalized(sc,sd,ns["pams"][det],t,10)
            before,long_ok=normalized(lc,ld,ns["pams"][det],target_long,340)
            guide,guide_ok=normalized(gc,gd,ns["pams"][gdet],g,10)
        except ValueError as exc:
            skips[str(exc)]+=1
            continue
        coords=np.array([t,t+[1,0],t+[0,1]])
        gmap=G.all_world2pix(S.all_pix2world(coords,0),0,quiet=True)
        linear=(gmap[1:]-gmap[0]).T
        origin=g-np.rint(g)+linear@(np.rint(t)-t)
        if not np.isfinite(linear).all() or not .8<abs(np.linalg.det(linear))<1.2:
            skips["Jacobian failed"]+=1
            continue
        projected,proj_ok=warp(guide,guide_ok,linear,origin)
        raw=cutout(ld,target_long)
        # Reuse the whole-frame trail definition and crop only when the aperture is fully contained.
        full=ns["stamp"](ld,target_long)
        ap_count=ns["component_from_core"](full)
        region,count=ap_count
        if region is None or count==0:
            skips["No uniquely bounded trail"]+=1
            continue
        r0=ns["side"]-side
        ap=region[r0:-r0,r0:-r0]
        if ap.sum()!=region.sum():
            skips["Trail exceeds cutout"]+=1
            continue
        stem=ap
        ref_long_valid=ref_ok & (long_ok|((raw&~np.uint16(256))==0)) & np.isfinite(ref)&np.isfinite(before)
        if not ref_long_valid[ap].all():
            skips["Reference or long DQ"]+=1
            continue
        weights=[np.zeros_like(ap,float),(rsq<=9).astype(float),env["weight_for"](stem,0),
                 env["weight_for"](stem,2),env["weight_for"](stem,3)]
        methods={}
        for name,weight in zip(labels,weights):
            if np.any((weight>0)&~proj_ok):
                methods[name]={"status":"GUIDE_DQ_OR_COVERAGE"}
                continue
            result=before.copy()
            use=weight>0
            result[use]=before[use]+(projected[use]-before[use])*weight[use]
            methods[name]=env["score"](result,ref,ref_long_valid,ap,stem)
        measurements.append({"sourceOrdinal":i,"referenceVisit":v,"guideVisit":w,"methods":methods})
if len(measurements)+sum(skips.values())!=118: raise ValueError("Comparison accounting mismatch")
common=[r for r in measurements if all(m["status"]=="OK" for m in r["methods"].values())]
summary={}
for name in labels:
    rows=[r["methods"][name] for r in common]
    summary[name]={"statusCounts":dict(Counter(r["methods"][name]["status"] for r in measurements)),
                   "medianAbsoluteApertureRelativeError":float(np.median([abs(r["apertureRelativeError"]) for r in rows])) if rows else None,
                   "medianRelativeCoreRms":float(np.median([r["coreRmsRelativeToReferencePeak"] for r in rows])) if rows else None,
                   "medianRelativeBoundaryGradientRms":float(np.median([r["boundaryGradientRmsRelativeToReferencePeak"] for r in rows])) if rows else None,
                   "morePeaksThanReference":sum(r["peakCount"]>r["referencePeakCount"] for r in rows)}
report={"plannedComparisons":118,"skips":dict(skips),"commonSupportComparisons":len(common),
        "uniqueSourcesInCommon":len({r["sourceOrdinal"] for r in common}),"summary":summary,
        "rows":measurements,"scientificClosures":0,
        "scope":"Real GO-9433 comparison. Guide from the other visit, target and scored reference from this visit. Local WCS Jacobian plus matched centroids and bilinear interpolation; aperture masks derived independently of scored reference from long DQ."}
(out/"cross-visit-repair.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k not in ("rows","scope")}))