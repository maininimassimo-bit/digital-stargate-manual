"""Test the frozen WFC3 model-family choice on the masked cores of P330E."""
import ast
from collections import Counter,defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from math import cos,log,pi,radians,sin,sqrt
from pathlib import Path
from statistics import median
import sys

VOLUME=Path("O:/")

def h(raw):
    return sha256(raw).hexdigest()

def pin(file,expected):
    raw=file.read_bytes()
    if h(raw)!=expected:
        raise ValueError("input changed: "+str(file))
    return raw

def obj(file,expected):
    return json.loads(pin(file,expected))

def functions(source,digest,needed,scope):
    parsed=ast.parse(pin(source,digest))
    body=[f for f in parsed.body if isinstance(f,ast.FunctionDef) and f.name in needed]
    assert {f.name for f in body}==set(needed)
    exec(compile(ast.Module(body=body,type_ignores=[]),str(source),"exec"),scope)
    return [scope[leaf] for leaf in needed]

def run(dependencies,path,out):
    sys.path.insert(0,str(dependencies))
    import astropy
    from astropy.io import fits
    import numpy as np
    from numpy.polynomial.legendre import leggauss

    assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
    plan=json.loads(path.read_bytes())
    choice=obj(VOLUME/"BKL046-WFC3-PSF-trasferimento-modelli-v1/riscontro.json",plan["choiceReport"])
    chosen={}
    for band in plan["testBands"]:
        rows=[r for r in choice["transfers"] if r["chip"]==plan["testChip"] and r["band"]==band and r["status"]=="EVALUATED"]
        assert len(rows)==2 and {r["rules"]["joint"]["role"] for r in rows}=={"focus"}
        chosen[band]="focus"
    photo=VOLUME/"BKL046-WFC3-fotometria-replica-v1"
    obs=obj(photo/"riscontro.json",plan["exposureReport"])
    exposure_plan=obj(photo/"protocollo.json",plan["exposurePlan"])
    assert obs["protocolSha256"]==plan["exposurePlan"] and len(obs["rows"])==24
    template=obj(VOLUME/"BKL046-GD153-PSF-CALSPEC-v1/protocollo.json",plan["analyticPlan"])
    lib=VOLUME/"BKL046-WFC3-PSF-lacune-reali-v1"
    lib_plan=obj(lib/"protocollo.json",plan["libraryPlan"])
    profile,nearest,sample=functions(lib/"check_dither_gaps.py",plan["libraryHelper"],
        ("primary","plane_index","sample"),dict(np=np,fits=fits,p=lib_plan,exact=pin))
    fraction,=functions(VOLUME/"BKL046-PSF-ellittica-fuori-griglia-v1/misura.py",template["modelSha256"],
                        ("fractions",),dict(globals(),np=np))
    model_score,=functions(VOLUME/"BKL046-GRW70-PSF-ali-v1/misura.py",plan["estimator"],("model_score",),{})
    chip=plan["testChip"]
    pam_name=f"UVIS{chip}wfc3_map.fits"
    pam=fits.getdata(BytesIO(pin(photo/pam_name,exposure_plan["inputs"][pam_name])))
    centers=np.arange(-11,12)
    nodes,weights=leggauss(template["quadratureOrders"][0])
    quad=centers[:,None]+nodes[None,:]/2,weights
    offsets=[n/4 for n in template["centroidOffsetQuarterPixels"]]
    circular_grid=[(family,width,1.,0.,x,y) for family,width,x,y in
                   product(template["modelFamilies"],template["widths"],offsets,offsets)]
    circular_bank=np.array([fraction(*params,quad).ravel() for params in circular_grid])
    psfs=VOLUME/"BKL046-WFC3-PSF-lacune-P330E-v1"
    focus={band:profile(psfs/f"STDPBF_WFC3UV_{band}.fits",(lib_plan["focusPlanes"][band],56,101,101))
           for band in plan["testBands"]}
    yy,xx=np.meshgrid(centers,centers,indexing="ij")
    records=[]
    for exp in obs["rows"]:
        target={k:exp[k] for k in ("file","visit","band","chip","state")}
        if exp["chip"]!=chip or exp["band"] not in chosen:
            records.append(dict(target,status="NO_TRANSFER_RULE")); continue
        if exp["state"]!="REJECTED_CORE_DQ":
            records.append(dict(target,status="PRIOR_IDENTITY_OR_SUPPORT_REJECTED")); continue
        source=pin(photo/exp["file"],exposure_plan["inputs"][exp["file"]])
        centre=np.asarray(exp["wcsSeed"])
        cx,cy=np.rint(centre).astype(int)
        y,x=cy+yy,cx+xx
        with fits.open(BytesIO(source),memmap=False) as f:
            primary=f[0].header
            sci=f["SCI",1]
            hdr=sci.header
            assert (hdr["CCDCHIP"],primary["FILTER"],primary["EXPFLAG"],hdr["BUNIT"])==(chip,exp["band"],"NORMAL","ELECTRONS")
            height,width=sci.shape
            dx,dy=(abs(float(hdr[name])) for name in ("LTV1","LTV2"))
            assert (int(dx),int(dy))==(dx,dy) and "P330E" in primary["TARGNAME"].upper().replace("-","")
            dx,dy=int(dx),int(dy)
            lo,hi=plan["skyRadii"]
            assert hi<=centre[0]<width-hi and hi<=centre[1]<height-hi
            area=pam[dy:dy+height,dx:dx+width]
            assert area.shape==sci.shape and np.isfinite(area).all() and (area>0).all()
            image=sci.data.astype(float)*area
            error=f["ERR",1].data.astype(float)*area
            good=(f["DQ",1].data==0)&np.isfinite(image)&np.isfinite(error)&(error>0)
        iy,ix=np.ogrid[:height,:width]
        annulus=(ix-centre[0])**2+(iy-centre[1])**2
        annulus=(annulus>=lo**2)&(annulus<=hi**2)
        local_sky=annulus&good
        r2=((x-centre[0])**2+(y-centre[1])**2).ravel()
        valid=good[y,x].ravel()
        core=valid&(r2<=plan["fitRadius"]**2)
        wing=valid&(r2>plan["fitRadius"]**2)&(r2<=plan["evaluateRadius"]**2)
        masks=dict(corePixels=int(core.sum()),wingPixels=int(wing.sum()),skyFraction=float(local_sky.sum()/annulus.sum()))
        threshold=plan["thresholds"]
        if (masks["corePixels"]<threshold["minCoreValid"] or masks["wingPixels"]<threshold["minWingValid"]
                or masks["skyFraction"]<threshold["minSkyValidFraction"]):
            records.append(dict(target,**masks,status="MASK_SUPPORT_INSUFFICIENT")); continue
        sky=float(np.median(image[local_sky]))
        observed=(image[y,x]-sky).ravel()
        noise=error[y,x].ravel()
        if not (observed[wing].sum()>0 and np.linalg.norm(observed[wing])>0):
            records.append(dict(target,**masks,status="NONPOSITIVE_WING_SIGNAL")); continue
        cube,grid=focus[exp["band"]]
        node=nearest(grid,centre+[dx,dy],chip)
        focus_grid=[(plane,ox,oy) for plane,ox,oy in product(range(0,len(cube),2),offsets,offsets)]
        banks={"circular":(circular_grid,circular_bank),
               "focus":(focus_grid,np.array([sample(cube[plane,node],xx.ravel()-ox,yy.ravel()-oy)
                                           for plane,ox,oy in focus_grid]))}
        metrics={}
        for role,(grid_points,bank) in banks.items():
            selected,prediction=model_score(np,bank,core,noise,observed)
            parameters=grid_points[selected]
            residual=prediction[wing]-observed[wing]
            metrics[role]=dict(params=list(parameters),centerGridBoundary=any(abs(p)==max(map(abs,offsets)) for p in parameters[-2:]),
                               wingPrediction=prediction[wing].tolist(), pixelL2=float(np.linalg.norm(residual)/np.linalg.norm(observed[wing])),
                               absIntegrated=float(abs(residual.sum())/observed[wing].sum()))
        records.append(dict(target,**masks,sky=sky,node=node,status="SCORED",metrics=metrics,
                            wingPixelsObserved=observed[wing].tolist()))
    result=[]
    for band in plan["testBands"]:
        groups=defaultdict(list)
        for row in records:
            if row["band"]==band and row["status"]=="SCORED":
                groups[row["visit"]].append(row)
        per_visit=[]
        for visit, rows in sorted(groups.items()):
            scores={role:{key:median(item["metrics"][role][key] for item in rows)
                     for key in ("pixelL2","absIntegrated")} for role in ("circular","focus")}
            per_visit.append(dict(visit=visit,models=scores,**{key:scores["focus"][key]/scores["circular"][key]
                                   for key in ("pixelL2","absIntegrated")}))
        compared=len(per_visit)>=plan["thresholds"]["minVisitsPerBand"]
        result.append(dict(band=band,visits=per_visit,requiredVisitsMet=compared,
                           medians={key:median(item[key] for item in per_visit)
                                    for key in ("pixelL2","absIntegrated")} if compared else None))
    report=dict(protocolSha256=h(path.read_bytes()),exposures=records,results=result,
        counts=dict(Counter(row["status"] for row in records)),nativeRuns=0,scientificClosures=0)
    with out.open("xb") as stream:
        stream.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps(dict(report["counts"],results=result)))

if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
