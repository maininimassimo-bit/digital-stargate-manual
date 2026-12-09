"""Transfer the N11B fixed-support comparison to independent ACS F658N Orion exposures."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

parent, matched, archive, runtime, engine, scipy, output = map(Path,sys.argv[1:])
pins={
    "parentCode":"b6d860893b40798b3c7df6f3f221aaab77a42a112c4902e94f5bc538eb94bcda",
    "parentReport":"a27d6cd514df7d2719c82c51b538bb957d839467a1deaffa1340fca6d9fc5ccf",
    "parentAssets":"6075638070aa9459e4ad8d7e12c59a6c071d78cd49c693638631b28cca774602",
    "n11bMethod":"07aa56054b0f099d7b3be71a4df1a0674dd5b212d62933542dd308017d31c578",
}
LAGS=(.05,.10)


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def exact_replace(source,token,value):
    if source.count(token)!=1:
        raise ValueError(f"Frozen instrumentation boundary differs: {token}")
    return source.replace(token,value)


method=matched/"misura.py"
tree=ast.parse(read(method,"n11bMethod"))
collect,=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="collect"]
comparisons=[]
scope={"comparisons":comparisons,"matches":{},"sha256":sha256}
exec(compile(ast.Module(body=[collect],type_ignores=[]),str(method),"exec"),scope)
skipped=[]


def audit(np, frames, coadd, point, root_ids, x, y, version, suites):
    iy,ix=np.mgrid[-27:28,-27:28]
    rho=np.hypot(ix,iy)
    design=np.stack([np.ones_like(ix),ix,iy],axis=-1)
    source_id=f"{version}/{x}/{y}"
    for (visit, verdict),pair in zip(suites,(root_ids[:2],root_ids[2:]),strict=True):
        if verdict!="ELIGIBLE":
            skipped.append(dict(source=source_id,visit=visit,pair=pair,reason=verdict))
            continue
        selected=[]
        for root in pair:
            frame=frames[root]
            east,north=point.spherical_offsets_to(frame["skyCoordinates"])
            selected.append(dict(sky=np.stack([east.arcsec,north.arcsec],axis=-1),
                                 science=frame["data"].astype("float32"),exposure=frame["exposure"],
                                 weights=frame["valid"].astype("float32")))
        for scale in (.025,.05):
            ring=(rho*scale>=.55)&(rho*scale<=.70)
            both={}
            for pixfrac in (.7,1.):
                out=[coadd([frame],scale,pixfrac,"gaia",0.) for frame in selected]
                common=ring&np.logical_and.reduce([(weight>0)&np.isfinite(img) for img,weight in out])
                both[pixfrac]=(common,out[0][0].astype(float)-out[1][0].astype(float))
            common=both[.7][0]&both[1.][0]
            supported=int(common.sum())
            neighbor=[]
            for lag in LAGS:
                stride=round(lag/scale)
                neighbor.extend([int((common[:,:-stride]&common[:,stride:]).sum()),
                                 int((common[:-stride,:]&common[stride:,:]).sum())])
            if not neighbor or min(neighbor)<40 or supported<40:
                skipped.append(dict(source=source_id,visit=visit,pair=pair,scaleArcsec=scale,
                                    reason="INSUFFICIENT_FIXED_SUPPORT",shared=supported,neighborPairs=neighbor))
                continue
            for pixfrac, (available,difference) in both.items():
                scope["collect"](np,source_id,"f658n",visit,list(pair),scale,pixfrac,available,difference,design)


driver=parent/"verifica.py"
src=read(driver,"parentCode").decode()
needle='chip=sci.header["CCDCHIP"])'
src=exact_replace(src,needle,'chip=sci.header["CCDCHIP"],skyCoordinates=wcs.pixel_to_world(gx,gy))')
needle='                entries={}'
src=exact_replace(src,needle,needle+'\n                audit_frames={}')
needle='                        entries[root]=measure(frame,geom,integrate,coadd,grids,np)'
src=exact_replace(src,needle,needle+'\n                        audit_frames[root]=frame')
needle='                long,long_repeat=pair(entries,ROLES[2:])'
src=exact_replace(src,needle,needle+'\n                audit(np,audit_frames,coadd,point,ROLES,x,y,version,(("150s",short),("509s",long)))')
expected=read(parent/"riscontro.json","parentReport")
args=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    try:
        sys.argv=[str(driver),str(archive),str(parent),temp,str(runtime),str(engine),str(scipy),pins["parentAssets"]]
        exec(compile(src,str(driver),"exec"),{"__file__":str(driver),"__name__":"__main__","audit":audit})
    finally:
        sys.argv=args
    if (Path(temp)/"riscontro.json").read_bytes()!=expected:
        raise ValueError("Archived independent Orion control failed byte replay")
summary={}
for visit in ("150s","509s"):
    for scale in (.025,.05):
        group=[r for r in comparisons if r["visit"]==visit and r["scaleArcsec"]==scale]
        if not group:
            raise ValueError(f"No valid transferred cases: {visit}/{scale}")
        for key in ("0.05/x","0.05/y","0.1/x","0.1/y"):
            values=[row["lags"][key]["pearsonDelta"] for row in group]
            summary[f"{visit}/{scale}/{key}"]=dict(n=len(values),increased=sum(x>0 for x in values),
                medianDelta=median(values),range=[min(values),max(values)])
unique_pairs={tuple(r["pair"]) for r in comparisons}
if len(unique_pairs)!=2 or scope["matches"]:
    raise ValueError("Orion scope differs")
report=dict(schema="BKL046_ORION_DRIZZLE_PIXFRAC_FIXED_SUPPORT_TRANSFER_V1",pins=pins,
            priorByteReproduced=True,uniqueExposurePairs=2,phase=0.,
            anchor="shared primary exposure sky coordinate; per-exposure WCS without recentering",
            selection="archived detector aperture eligibility, before seeing residual correlation",
            results=comparisons, exclusions=skipped,summary=summary,
            detectorNoiseIsolated=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")