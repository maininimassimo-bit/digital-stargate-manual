"""Explore a common Gaia-to-MUSE angular offset with one source ID held out."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="f77b3d3ba2843fbb2f7dc6d4275cdff8adffed8039e439f1be8ceb0b96520723"


def read(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return blob


def score(np,image,valid,pixel,scale,cfg):
    cx,cy=map(float,pixel)
    if not np.isfinite([cx,cy]).all():
        return None
    lo,hi=cfg["searchAnnulusArcsec"]
    ix,iy=round(cx),round(cy)
    pad=int(np.ceil(hi/scale))+1
    if ix-pad<0 or iy-pad<0 or ix+pad>=image.shape[1] or iy+pad>=image.shape[0]:
        return None
    cut=np.s_[iy-pad:iy+pad+1,ix-pad:ix+pad+1]
    dx,dy=np.meshgrid((np.arange(ix-pad,ix+pad+1)-cx)*scale,(np.arange(iy-pad,iy+pad+1)-cy)*scale)
    radius=np.hypot(dx,dy)
    ann=(radius>=lo)&(radius<=hi)
    core=radius<=cfg["searchCoreRadiusArcsec"]
    ok=valid[cut]&np.isfinite(image[cut])
    if not ok[core].all() or (ann&ok).sum()<cfg["searchMinAnnulusFraction"]*ann.sum():
        return None
    vals=image[cut]
    background=vals[ann&ok]
    center=np.median(background)
    noise=1.4826*np.median(np.abs(background-center))
    return float((vals[core].mean()-center)/noise) if noise>0 else None


def select(np,rows,offsets,policy):
    results=[]
    for i,offset in enumerate(offsets):
        values=[row[i] for row in rows]
        if all(value is not None for value in values):
            weakest=min(values)
            if weakest>=policy["minTrainingWorstScore"]:
                results.append((i,float(np.median(values)),weakest))
    return max(results,key=lambda row:(row[1],-sum(value**2 for value in offsets[row[0]]))) if results else None


def main(runtime,cubes,gaia,reference,producer,parent,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    parent_policy=json.loads(read(parent/"protocollo.json",policy["parentPolicySha256"]))
    known=read(parent/"riscontro.json",policy["parentResultSha256"])
    code=read(parent/"misura.py",policy["parentCodeSha256"]).decode()
    def insert(old,new):
        nonlocal code
        assert code.count(old)==1
        code=code.replace(old,new)
    insert("            rows=[]\n","            rows=[]\n            anchors=[]\n")
    insert("                pix=projection.world_to_pixel(origin)\n",
           "                anchors.append((ident,origin))\n                pix=projection.world_to_pixel(origin)\n")
    insert('            stars=[row for row in rows if row["stableSource"]]\n',
           '            collect(np,u,name,bands,projection,scale,anchors,policy)\n'
           '            stars=[row for row in rows if row["stableSource"]]\n')
    assert parent_policy["maxCoreCentroidArcsec"]>.35
    observed={}
    scope=dict(__file__=str(parent/"misura.py"),__name__="m8_pinned_gaia")

    def capture(np,u,name,bands,projection,scale,anchors,original_policy):
        low,high=policy["gridBoundsEastNorthArcsec"]
        n=round((high-low)/policy["gridStepArcsec"])+1
        axis=np.linspace(low,high,n)
        offsets=[(0.,0.)]+[(float(dx),float(dy)) for dx in axis for dy in axis if dx or dy]
        ge=np.array(offsets)
        image,valid=bands["pooled"]
        candidates={}
        for ident,origin in anchors:
            coords=origin.spherical_offsets_by(ge[:,0]*u.arcsec,ge[:,1]*u.arcsec)
            pixels=np.column_stack(projection.world_to_pixel(coords))
            candidates[ident]=[score(np,image,valid,pixel,scale,policy) for pixel in pixels]
        cases=[]
        for ident,origin in anchors:
            ids=[key for key,curve in candidates.items() if key!=ident and curve[0] is not None]
            item=dict(heldId=ident,trainingIds=ids,heldNominalContrast=candidates[ident][0])
            fit=select(np,[candidates[key] for key in ids],offsets,policy) if len(ids)>=policy["minTrainingAnchors"] else None
            if fit is None:
                item.update(status="INSUFFICIENT_TRAINING_SUPPORT")
                cases.append(item)
                continue
            index,obj,weakest=fit
            best=offsets[index]
            dest=origin.spherical_offsets_by(best[0]*u.arcsec,best[1]*u.arcsec)
            pix=projection.world_to_pixel(dest)
            profiles={label:scope["measure"](np,plane,mask,pix,scale,original_policy)
                      for label,(plane,mask) in bands.items()}
            is_stable=scope["stable"](profiles,original_policy)
            centered=all(row["status"]=="EVALUATED" and np.hypot(*row["gaiaOffsetArcsec"])<=
                         policy["heldCentroidToleranceArcsec"] for row in profiles.values())
            boundary=any(abs(v)==max(abs(low),abs(high)) for v in best)
            item.update(status="PASS_HELD_CORE" if is_stable and centered and not boundary else "REFUSED_HELD_CORE",
                        shiftEastNorthArcsec=best,gridBoundary=boundary,trainingMedianContrast=obj,
                        trainingWeakestContrast=weakest,heldShiftedContrast=candidates[ident][index],
                        heldProfiles=profiles)
            cases.append(item)
        passed=[row["shiftEastNorthArcsec"] for row in cases if row["status"]=="PASS_HELD_CORE"]
        spread=max((float(np.hypot(a[0]-b[0],a[1]-b[1])) for a in passed for b in passed),default=None)
        credible=bool(len(passed)>=3 and len(passed)==len(cases) and spread<=policy["maxFoldTranslationSpreadArcsec"])
        observed[name]=dict(sourceAttempts=len(cases),passHeld=len(passed),peakFoldSeparationArcsec=spread,
                            pointingTranslationSupported=credible,cases=cases)

    scope["collect"]=capture
    exec(compile(code,scope["__file__"],"exec"),scope)
    diagnostic=output.with_suffix(".parent.json")
    scope["main"](runtime,cubes,gaia,reference,producer,diagnostic)
    assert diagnostic.read_bytes()==known
    report=dict(schema="BKL046_M8_MUSE_GAIA_COMMON_TRANSLATION_V1",pointings=observed,protocolSha256=PIN,
                parentResultSha256=policy["parentResultSha256"],exploratory=True,heldOutcomesUsedForFit=False,
                absoluteAstrometryCorrected=False,empiricalPsfQualified=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))