from collections import Counter,defaultdict
from hashlib import file_digest
from itertools import combinations,product
import json,math,sys,warnings
from pathlib import Path
from runpy import run_path
from statistics import median

BANDS=("F438W","F606W","F814W")
VETO="NEIGHBOR_IN_ISOLATION_RADIUS"
METHODS=("omit","localMedian","radialMedian","pointReflection")
PINS={
    "series":"169ee1918739c47f1413670df060c2d717889e45aa53d9ddc3a84937fa7e1a7d",
    "dqAudit":"1cc17c9ffab5fc37da3347440a44086f84c29d3ab1cbb16b74c1269ddfd76eda",
    "anchorCode":"f3cc24ddb65cb634e0d4b76e7a0745e043185e0d30e420a956b318897a95e264",
}

def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def need(ok,message):
    if not ok:
        raise ValueError(message)
def read(p,h):
    need(sha(p)==h,f"Fingerprint mismatch: {p.name}")
    return json.loads(p.read_bytes())
def freeze(path,payload):
    b=(json.dumps(payload,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        need(path.read_bytes()==b,"Frozen sampling rules differ")
    else:
        with path.open("xb") as f:
            f.write(b)

def make_probe(code,diagnostic):
    raw=code.read_text(encoding="utf-8")
    s=raw[raw.index("def measure("):raw.index("\n\ndef main(")]
    edits=[
        ("seed,p):","seed,p,probe):"),
        ('    if flags.any() or not np.isfinite(core).all():\n        return None,"CORE_DQ"',
         '''    if flags.any() or not np.isfinite(core).all():
        probe["region"]="core"
        return None,"CORE_DQ"'''),
        ('        if not valid[geometry].all():\n            return None,"APERTURE_DQ_OR_ERR"',
         '''        if not valid[geometry].all():
            hot=np.argwhere((r2<=100)&(quality==16))
            defect=quality[(r2<=100)&(quality!=0)]
            probe.update(region="aperture",pureHot=bool(defect.size and (defect==16).all()),
                         mask=[(int(x-radius),int(y-radius)) for y,x in hot])
            return None,"APERTURE_DQ_OR_ERR"'''),
        ('    return dict(peak=[int(px),int(py)],centroid=[cx,cy],electrons=flux,peakAboveSky=height),',
         '''    probe.update(region="valid",data=data.copy(),valid=valid.copy(),peak=(int(px),int(py)),
                 center=(cx-px+radius,cy-py+radius),radius=radius,r2=r2,sky=sky,flux=flux)
    return dict(peak=[int(px),int(py)],centroid=[cx,cy],electrons=flux,peakAboveSky=height),'''),
    ]
    if diagnostic:
        edits.append(('    if (values[local]-sky>neighbor).any():\n        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"',
                      '''    if not (values[local]-sky>neighbor).any():
        raise ValueError("Veto did not replay before diagnostics")'''))
    for old,new in edits:
        need(s.count(old)==1,old)
        s=s.replace(old,new)
    env={"product":product}
    exec(compile(s,"frozen aperture probe","exec"),env)
    return env["measure"]

def bilinear(np,image,valid,x,y):
    left,top=math.floor(x),math.floor(y)
    dx,dy=x-left,y-top
    block=valid[top:top+2,left:left+2]
    if block.shape!=(2,2) or not block.all():
        return None
    q=image[top:top+2,left:left+2]
    return float(q[0,0]*(1-dx)*(1-dy)+q[0,1]*dx*(1-dy)+q[1,0]*(1-dx)*dy+q[1,1]*dx*dy)

def predict(np, name,v,use,x,y):
    if name=="omit":
        return 0.
    q=v["data"]-v["sky"]
    if name=="localMedian":
        a=np.asarray([q[y-1,x],q[y+1,x],q[y,x-1],q[y,x+1]])
        filt=np.asarray([use[y-1,x],use[y+1,x],use[y,x-1],use[y,x+1]])
        return float(np.median(a[filt])) if filt.sum()>=3 else None
    if name=="radialMedian":
        radius=np.sqrt(v["r2"])
        keep=use & (abs(radius-radius[y,x])<=.75) & (radius<=12)
        return float(np.median(q[keep])) if keep.sum()>=8 else None
    cx,cy=v["center"]
    return bilinear(np,q,use,2*cx-x,2*cy-y)

def simulate(np,reference,mask):
    r=reference["radius"]
    pixels=[(x+r,y+r) for x,y in mask]
    if (len(set(pixels))!=len(pixels) or
        any(reference["r2"][y,x]>100 or not reference["valid"][y,x] for x,y in pixels)):
        return None
    valid=reference["valid"].copy()
    for x,y in pixels:
        valid[y,x]=False
    flux=reference["flux"]
    image=reference["data"]-reference["sky"]
    truth={str(size):sum(float(image[y,x]) for x,y in pixels if reference["r2"][y,x]<=size**2)
           for size in (5,10)}
    result={}
    for method in METHODS:
        preds=[predict(np,method,reference,valid,x,y) for x,y in pixels]
        if any(p is None for p in preds):
            result[method]=None
            continue
        replacement={str(size):sum(v for (x,y),v in zip(pixels,preds,strict=True) if reference["r2"][y,x]<=size**2)
                     for size in (5,10)}
        repaired={n:flux[n]-truth[n]+replacement[n] for n in truth}
        if min(repaired.values())<=0:
            result[method]=None
            continue
        result[method]=dict(fluxRelativeError={n:repaired[n]/flux[n]-1 for n in truth},
                           logGrowthErrorMmag=2500*math.log10((repaired["10"]/repaired["5"])/(flux["10"]/flux["5"])))
    return result

def collect(np,base,repeat,tri,history,docs,runtime):
    _,fits,WCS,Time=runtime
    spec=docs["pins"]
    gaia=read(base/"gaia-catalogo.json",spec["gaia"])["data"]
    catalog={str(g["source_id"]):g for g in gaia}
    need(len(catalog)==len(gaia),"Duplicate Gaia source")
    design=read(tri/"protocollo.json",spec["design"])
    acq=read(tri/"acquisizione.json",docs["newAcquisition"])
    need(acq["protocolSha256"]==sha(tri/"protocollo.json"),"New acquisition binds another protocol")
    ref=read(base/"acquisizione.json",design["anchorAcquisitionSha256"])
    prev=read(repeat/"acquisizione.json",design["existingRepeatAcquisitionSha256"])
    original=read(base/"protocollo.json",ref["protocolSha256"])
    code=base/"misura.py"
    paths={"threeCode":tri/"analizza.py","gaiaCode":base/"gaia-verifica.py"}
    for key,path in paths.items():
        need(sha(path)==spec[key],f"Dependent code changed: {key}")
    need(sha(code)==PINS["anchorCode"],"Anchor script")
    hooks={False:make_probe(code,False),True:make_probe(code,True)}
    t=run_path(str(paths["threeCode"]))
    position=run_path(str(paths["gaiaCode"]))["project"]
    pins={"ref":{r["observation"]:r["entries"][0]["sha256"] for r in ref["records"]},
          "prev":t["entries"](prev),"new":t["entries"](acq)}
    pams={}
    for c in (1,2):
        p=base/f"UVIS{c}wfc3_map.fits"
        need(sha(p)==original["pam"][str(c)],"PAM differs")
        pams[c]=fits.getdata(p)
    selected={}
    for f in history["groups"]:
        target=f["target"]
        for role,section in f["epochs"].items():
            for band,obs in section["observations"].items():
                tag="ref" if role=="reference" else ("prev" if band=="F606W" else "new")
                home={"ref":base,"prev":repeat,"new":tri}[tag]
                start,images=t["load"](home/"source"/f"{obs}_flc.fits",pins[tag][obs],obs,target,band,(np,fits,WCS))
                epoch=float(Time(start,format="mjd",scale="utc").jyear)
                for row in section["rows"]:
                    c=row["chip"]
                    sid=row["source"]
                    sci,err,dq,wcs,(x,y)=images[c]
                    h,w=sci.shape
                    pam=pams[c][y:y+h,x:x+w]
                    args=(np,sci,err,dq,pam,wcs.world_to_pixel_values(*position(catalog[sid],epoch)),original)
                    detail={}
                    _,stage=hooks[False](*args,detail)
                    expected=row["bands"][band]
                    need(stage==expected["strict"],"Frozen strict report does not replay")
                    if stage==VETO:
                        detail={}
                        _,stage=hooks[True](*args,detail)
                    need(stage==expected["diagnostic"],"Frozen diagnostic report does not replay")
                    selected[target,c,sid,role,band]=detail
    need(len(selected)==72,"Input measurement coverage")
    return selected

def main():
    root,base,repeat,tri,gaia,prior,audit,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np,astropy
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    from astropy.time import Time
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Runtime versions")
    history=read(prior/"riscontro.json",PINS["series"])
    dq_results=read(audit/"riscontro.json",PINS["dqAudit"])
    docs=json.loads((gaia/"protocollo.json").read_bytes())
    spec=dict(schema="BKL046_WFC3_HOT_PIXEL_MASK_INJECTION_V1",parents=PINS|{"gaiaProtocol":sha(gaia/"protocollo.json")},
              threeBandAcquisition=docs["inputs"]["threeBandAcquisition"],methods=METHODS,pixelFlag=16,
              exactDonorGeometryShift="Translate integer offsets around detected peak, keep the reference centroid and sky fixed",
              excludeCoreAndNonHotDonors=True,fluxThreshold=0.01,colorThresholdMmag=10,
              radiusRingTolerance=0.75,minimumRingSamples=8)
    freeze(root/"protocollo.json",spec)
    data=collect(np,base,repeat,tri,history,
                 {"pins":docs["inputs"],"newAcquisition":docs["inputs"]["threeBandAcquisition"]},(np,fits,WCS,Time))
    summary=Counter()
    experiments=[]
    colors=[]
    candidates=defaultdict(dict)
    for (field,chip,sid,role,band), donor in data.items():
        if role=="reference":
            continue
        origin=data[field,chip,sid,"reference",band]
        need(origin.get("region")=="valid","Reference aperture unavailable")
        p=candidates[field,chip,sid,role]
        region=donor.get("region")
        if region=="valid":
            p[band]={m:0. for m in METHODS}
        elif region=="aperture" and donor["pureHot"]:
            summary["pureHotApertureDonors"]+=1
            res=simulate(np,origin,donor["mask"])
            if res is None:
                summary["transplantedMaskOutsideReference"]+=1
                continue
            p[band]={m:n["logGrowthErrorMmag"] if n else None for m,n in res.items()}
            experiments.append(dict(target=field,chip=chip,source=sid,role=role,band=band,mask=donor["mask"],results=res))
        elif region:
            summary[region+"Excluded"]+=1
        else:
            summary["otherVeto"]+=1
    expected=sum(v["failures"] for v in dq_results["statistics"].values())
    need(expected==summary["pureHotApertureDonors"]+summary["coreExcluded"]+summary["apertureExcluded"],"Donor gate totals differ")
    for key,by_band in candidates.items():
        if set(by_band)!=set(BANDS):
            continue
        outrow={}
        for m in METHODS:
            if any(by_band[b][m] is None for b in BANDS):
                continue
            outrow[m]={f"{a}-{b}":by_band[b][m]-by_band[a][m] for a,b in combinations(BANDS,2)}
        colors.append(dict(key=key,deltaMmag=outrow))
    per_method={}
    for m in METHODS:
        cases=[r["results"][m] for r in experiments if r["results"][m] is not None]
        per_method[m]=dict(bandsScored=len(cases),fluxRelativeErrorAbsMedian={n:median(abs(c["fluxRelativeError"][n]) for c in cases)
                              for n in ("5","10")} if cases else {},
                          bandsWithinOnePercent=sum(max(abs(v) for v in c["fluxRelativeError"].values())<=spec["fluxThreshold"] for c in cases),
                          threeBandCasesScored=sum(m in r["deltaMmag"] for r in colors),
                          threeBandCasesAllWithinTenMmag=sum(m in r["deltaMmag"] and
                            max(abs(v) for v in r["deltaMmag"][m].values())<=spec["colorThresholdMmag"] for r in colors))
    result=dict(protocolSha256=sha(root/"protocollo.json"),inputMeasurements=len(data),counts=summary,experiments=experiments,
                threeBandTrials=colors,methods=per_method,scienceClosures=0,actualDefectsModified=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(counts=summary,methods=per_method),sort_keys=True),flush=True)

if __name__=="__main__":
    main()

