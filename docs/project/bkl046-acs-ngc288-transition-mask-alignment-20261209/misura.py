"""Test fixed-mask occlusion and relative donor displacement with paired known sources."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tempfile
import sys
import warnings

ROOT=Path(__file__).parent
PLAN="c76c1a23b273304a1fcf01149bf00c73df27aa869fdfea2bb8ac4ce7bc49ddfe"


def checked(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def metric(np,valid,truth,composites,trail,weight,scale,points,plan,prior,check_site):
    y,x=np.mgrid[-2:3,-2:3]
    neighbor=[0,1,2,3,5,6,7,8]
    threshold=prior["thresholdInRobustScales"]*scale
    frames=dict(**composites,reference=truth)
    rows=[]
    for site in points:
        cy,cx=site["y"],site["x"]
        dx,dy=site["phase"]
        locus=np.s_[cy-2:cy+3,cx-2:cx+3]
        if not valid[locus].all():
            raise ValueError("Frozen injection site support differs")
        visible=~trail[locus]
        blend=weight[locus]
        if np.any(blend[~visible]!=1):
            raise ValueError("Saturated trail has less than full donor weight")
        def profile(sx,sy):
            raw=np.exp(-4*np.log(2)*((x-dx-sx)**2+(y-dy-sy)**2)/prior["templateFwhmPx"]**2)
            return raw/raw.sum()
        true=profile(0.,0.)
        local=true[1:4,1:4].ravel()
        contrast=local[4]-np.median(local[neighbor])
        result={}
        for name,(sx,sy) in plan["donorOffsets"].items():
            donor=profile(sx,sy)
            components=dict(direct=true*visible,reference=true)
            cross=(1-blend)*components["direct"]+blend*donor
            components.update(gaia=cross,wing=cross)
            recovery={}
            for level in plan["contrastLevels"]:
                amplitude=level*scale/contrast
                recovery[level]={role:check_site(np,frame,valid,cy,cx,(dx,dy),components[role]*amplitude,threshold)
                                 for role,frame in frames.items()}
            if name=="ideal":
                for role in ("gaia","wing","reference"):
                    if recovery[16][role]!=site["recovered"]["16"][role]:
                        raise ValueError("Ideal blend must reproduce its post-recomposition control")
                if not np.allclose(cross,true,rtol=0,atol=2e-16):
                    raise ValueError("Ideal composite failed to conserve its injection")
            result[name]=dict(recovery=recovery,fluxFraction={role:float(p.sum()) for role,p in components.items()})
        rows.append(dict(band=site["band"],x=cx,y=cy,phase=site["phase"],
                         maskedFraction=float(true[~visible].sum()),weightSum=float(blend.sum()),
                         baselineClean=site["baselineClean"],results=result))
    return rows


def main(prior,injections,detector,runtime,output):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan=json.loads(checked(ROOT/"protocollo.json",PLAN))
    engine=prior/"misura.py"
    source=checked(engine,plan["engineSha256"]).decode()
    expected=json.loads(checked(prior/"riscontro.json",plan["engineReportSha256"]))
    initial=json.loads(checked(injections/"riscontro.json",plan["priorInjectionReportSha256"]))
    previous_plan=json.loads(checked(injections/"protocollo.json",plan["priorInjectionProtocolSha256"]))
    peak=json.loads(checked(detector/"riscontro.json",plan["peakReportSha256"]))
    method_path=injections/"misura.py"
    tree=ast.parse(checked(method_path,plan["priorInjectionCodeSha256"]).decode())
    detect,=[fn for fn in tree.body if isinstance(fn,ast.FunctionDef) and fn.name=="check_site"]
    sym={}
    exec(compile(ast.Module(body=[detect],type_ignores=[]),str(method_path),"exec"),sym)
    marker="    pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))"
    if source.count(marker)!=1:
        raise ValueError("Frozen transition boundary differs")
    capture=[]
    def record(*args):
        index=len(capture)
        row=initial["records"][index]
        detection=peak["records"][index]
        identity=("source","root","donor","reference","skyAnnulusPx")
        if any(row[k]!=detection[k] for k in identity) or row["status"]!="MEASURED" or detection["status"]!="MEASURED":
            raise ValueError("Frozen site and detector identities differ")
        points=metric(np,*args,detection["scale"],row["injectionSites"],plan,previous_plan,sym["check_site"])
        capture.append(dict(**{k:row[k] for k in identity},points=points))
    scope=dict(__file__=str(engine),__name__="ngc288_frozen_mask",capture_transition=record)
    source=source.replace(marker,"    capture_transition(valid,truth,composites,trail,weight)\n"+marker)
    exec(compile(source,str(engine),"exec"),scope)
    home=ROOT.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="replay-ngc288-mask-",dir=home) as tmp:
        target=Path(tmp).resolve(strict=True)
        if target.parent!=home or not target.name.startswith("replay-ngc288-mask-"):
            raise ValueError("Unexpected temporary directory")
        report=target/"riscontro.json"
        scope["main"](report,fits,WCS,np)
        if json.loads(report.read_bytes())!=expected or len(capture)!=40:
            raise ValueError("Existing recomposition did not reproduce")
    report={}
    for band in previous_plan["locationBands"]:
        all_sites=[p for case in capture for p in case["points"] if p["band"]==band]
        eligible=[p for p in all_sites if p["baselineClean"]]
        overlaps=[p for p in eligible if p["maskedFraction"]>0.01]
        outcomes={}
        for label in plan["donorOffsets"]:
            frame=[p["results"][label] for p in eligible]
            band_report={}
            for level in plan["contrastLevels"]:
                band_report[level]={role:sum(v["recovery"][level][role] for v in frame)
                                    for role in ("reference","direct","gaia","wing")}
            masked=[p["results"][label]["fluxFraction"] for p in overlaps]
            outcomes[label]=dict(detections=band_report,
                                 medianFluxFractionOverlapped={r:median(v[r] for v in masked)
                                                               for r in masked[0]} if masked else {})
        report[band]=dict(total=len(all_sites),clean=len(eligible),maskOverlapOver1Pct=len(overlaps),arms=outcomes)
    result=dict(schema=plan["schema"],planSha256=PLAN,priorReproduced=True,caseCount=len(capture),
                injectedBeforeFrozenBlend=True,physicalDetectorModel=False,nativeExecutions=0,
                scientificClosures=0,summary=report,records=capture)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
