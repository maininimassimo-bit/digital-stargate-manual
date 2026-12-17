from collections import Counter
from hashlib import file_digest, sha256
from itertools import product
import json, math, sys, warnings
from pathlib import Path
from runpy import run_path

SUPPORT, ABSENT, UNAVAILABLE, OUTSIDE = 1, 0, -1, -2
PATCH = [(x,y) for y in range(-3,4) for x in range(-3,4)]
SKY = [(x,y) for y in range(-22,23) for x in range(-22,23) if 16**2 <= x*x+y*y <= 22**2]

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def need(ok,message):
    if not ok:
        raise ValueError(message)

def load(fits,WCS,path,target,obs,pin):
    need(digest(path)==pin,"FITS pin differs: "+obs)
    with fits.open(path,memmap=False) as hdus:
        h=hdus[0].header
        keys=("ROOTNAME","PROPOSID","TARGNAME","FILTER","EXPTIME","EXPFLAG","SCAN_TYP","PCTECORR","FLUXCORR")
        values=(obs,11502,target,"F606W",450,"NORMAL","N","COMPLETE","COMPLETE")
        need(tuple(h[k] if k!="ROOTNAME" else h[k].lower() for k in keys)==values,"Exposure identity: "+obs)
        chips={}
        for sci in (x for x in hdus if x.name=="SCI"):
            version=sci.header["EXTVER"]
            err=hdus["ERR",version].data
            dq=hdus["DQ",version].data
            need(err.shape==dq.shape==sci.data.shape and sci.header["BUNIT"]=="ELECTRONS","Plane mismatch")
            offset=tuple(int(abs(float(sci.header[k]))) for k in ("LTV1","LTV2"))
            chips[sci.header["CCDCHIP"]]=(sci.data,err,dq,WCS(sci.header,hdus).celestial,offset)
        need(set(chips)=={1,2},"Full-frame chip identity")
        return float(h["EXPSTART"]), chips

def hook_measure(source):
    text=source.read_text(encoding="utf-8")
    start=text.index("def measure(")
    end=text.index("\n\ndef main()",start)
    old='''    if (values[local]-sky>neighbor).any():
        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"'''
    new='''    hits=local & (values-sky>neighbor)
    if hits.any():
        iy,ix=np.nonzero(hits)
        vetoes.append(tuple((int(px+x-radius+1),int(py+y-radius+1),int(quality[y+1,x+1])) for y,x in zip(iy,ix,strict=True)))
        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"'''
    body=text[start:end]
    need(body.count(old)==1,"Frozen neighbor stage differs")
    body=body.replace(old,new).replace('seed,p):','seed,p,vetoes):',1)
    env={'product': product}
    exec(compile(body,"pinned-neighbor-stage","exec"),env)
    return env["measure"]

def audit_peaks(np, detect, measure, anchor,pam,original):
    sci,err,dq,_,offset=anchor
    dx,dy=offset
    y,x=sci.shape
    footprint=pam[dy:dy+y,dx:dx+x]
    vetoes=[]
    seeds=detect(np,sci,original["localMaxSignalElectron"],original["edgeMargin"])
    for seed in seeds:
        measure(np,sci,err,dq,footprint,seed,original,vetoes)
    return len(seeds),vetoes

def check(np, frame, coords, anchor_height, rule):
    sci,err,dq,_,_=frame
    height,width=sci.shape
    status=np.full(len(coords),OUTSIDE,dtype=np.int8)
    amplitude=np.full(len(coords),np.nan)
    sky_xy=np.asarray(SKY,dtype=int)
    patch_xy=np.asarray(PATCH,dtype=int)
    geometric=np.isfinite(coords).all(axis=1) & (coords[:,0]>=rule["margins"]) & (coords[:,1]>=rule["margins"]) & (
        coords[:,0]<width-rule["margins"]) & (coords[:,1]<height-rule["margins"])
    indices=np.flatnonzero(geometric)
    for first in range(0,len(indices),512):
        idx=indices[first:first+512]
        centers=coords[idx]
        rounded=np.rint(centers).astype(int)
        sky=rounded[:,None,:]+sky_xy[None,:,:]
        sx,sy=sky[:,:,0],sky[:,:,1]
        sky_v=sci[sy,sx]
        sky_valid=(dq[sy,sx]==0) & np.isfinite(sky_v)
        enough=sky_valid.sum(axis=1)>=0.7*len(SKY)
        backgrounds=np.zeros(len(idx),dtype=float)
        backgrounds[enough]=np.nanmedian(np.where(sky_valid[enough],sky_v[enough],np.nan),axis=1)
        patch=rounded[:,None,:]+patch_xy[None,:,:]
        x,y=patch[:,:,0],patch[:,:,1]
        within=((patch-centers[:,None,:])**2).sum(axis=2)<=rule["matchRadiusPx"]**2
        net=sci[y,x]-backgrounds[:,None]
        uncertainty=err[y,x]
        valid=(dq[y,x]==0)&np.isfinite(net)&np.isfinite(uncertainty)&(uncertainty>0)
        values=np.where(within&valid,net,-np.inf)
        amplitude[idx]=values.max(axis=1)
        threshold=np.maximum(rule["minRepeatPeakElectron"],rule["minRepeatPeakFraction"]*anchor_height[idx])
        seen=np.any(within&valid&(net>=threshold[:,None])&(net>=rule["repeatMinimumSNR"]*uncertainty),axis=1)
        sensitive=(rule['repeatMinimumSNR']*uncertainty)<=threshold[:,None]
        clean=enough & np.all(~within|(valid&sensitive),axis=1)
        status[idx]=np.where(enough & seen,SUPPORT,np.where(clean,ABSENT,UNAVAILABLE))
    return status,amplitude

def pm_rows(np,gaia,epoch):
    coords=[]
    for row in gaia:
        data=[row[k] for k in ("pmra","pmdec","pmra_error","pmdec_error","ruwe","ref_epoch","ra","dec")]
        if any(value is None or not math.isfinite(value) for value in data):
            continue
        a,b,ae,be,ruwe,ref,ra,dec=data
        if ae<=0 or be<=0 or ruwe>1.4 or max(abs(a)/ae,abs(b)/be)<5:
            continue
        dt=epoch-ref
        coords.append((ra+dt*a/(3600000*math.cos(math.radians(dec))),dec+dt*b/3600000))
    return np.array(coords)

def coords_in(np, frame, ra_dec):
    return np.stack(frame[3].world_to_pixel_values(*ra_dec.T),axis=1)

def positive_control(np, anchor,repeats, gaia,epoch,rule,aux):
    coords=pm_rows(np,gaia,epoch)
    a=coords_in(np,anchor,coords)
    state,h=check(np,anchor,a,np.zeros(len(a)),rule)
    strong=(state==SUPPORT)&(h>=aux["gaiaMinAnchorPeakElectron"])
    if not strong.any():
        return dict(bright=0, repeatSupported=[0,0], repeatCovered=[0,0])
    observed=[check(np,rep,coords_in(np,rep,coords[strong]),h[strong],rule)[0] for rep in repeats]
    return dict(bright=int(strong.sum()),repeatSupported=[int((a==SUPPORT).sum()) for a in observed],
                repeatCovered=[int(np.isin(a,(SUPPORT,ABSENT)).sum()) for a in observed])

def classify(labels):
    if all(x==SUPPORT for x in labels):
        return "both"
    if SUPPORT in labels:
        return "one"
    if all(x==ABSENT for x in labels):
        return "neither_with_support"
    return "indeterminate"

def check_repeats(np,anchor,repeats,vetoes,rule):
    pixels=sorted({(x,y) for hits in vetoes for x,y,dq in hits if dq==0})
    p=np.asarray(pixels,dtype=float).reshape(-1,2)
    quality, amplitude=check(np,anchor,p,np.zeros(len(p)),rule)
    # Keep only local sky and signal that meet the fixed comparability rule.
    comparable=(quality==SUPPORT)&(amplitude>=rule["minPeakSignalElectron"])
    worlds=np.stack(anchor[3].pixel_to_world_values(*p.T),axis=1)
    shifted_worlds=np.stack(anchor[3].pixel_to_world_values(p[:,0]+rule["negativeControlShiftPx"],p[:,1]),axis=1)
    comparisons=[]
    controls=[]
    for repeat in repeats:
        row=check(np,repeat,coords_in(np,repeat,worlds),amplitude,rule)[0]
        neg=check(np,repeat,coords_in(np,repeat,shifted_worlds),amplitude,rule)[0]
        row[~comparable]=UNAVAILABLE
        neg[~comparable]=UNAVAILABLE
        comparisons.append(row)
        controls.append(neg)
    labels={point:classify(states) for point,states in zip(pixels,zip(*comparisons),strict=True)}
    negatives=Counter(classify(states) for states in zip(*controls))
    centers=Counter()
    for hits in vetoes:
        outcomes=[labels[(x,y)] for x,y,dq in hits if dq==0]
        if "both" in outcomes:
            centers["hasRepeatableUnflaggedNeighbor"]+=1
        elif any(x=="one" for x in outcomes):
            centers["hasOneRepeatUnflaggedNeighbor"]+=1
        elif not outcomes:
            centers["onlyFlaggedNeighbor"]+=1
        elif any(dq!=0 for _,_,dq in hits) or "indeterminate" in outcomes:
            centers["indeterminateOrFlaggedNeighbor"]+=1
        else:
            centers["allOriginalNeighborsAbsentAtBothRepeats"]+=1
    pin=sha256(json.dumps([[*xy,labels[xy]] for xy in pixels],separators=(",",":")).encode()).hexdigest()
    return dict(uniqueUnflaggedNeighbors=len(pixels),uniqueComparablyBright=int(comparable.sum()),
                neighborStatuses=Counter(labels.values()),shiftedNegativeControl=negatives,
                perVeto=centers,classificationSha256=pin)

def main():
    root,prior,dep,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import astropy
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Libraries differ")
    rule=json.loads((root/"protocollo.json").read_bytes())
    aux=json.loads((root/"protocollo-controlli.json").read_bytes())
    need(aux["repeatProtocolSha256"]==digest(root/"protocollo.json"),"Preflight protocol differs")
    acquisition=json.loads((root/"acquisizione.json").read_bytes())
    need(acquisition["protocolSha256"]==digest(root/"protocollo.json"),"Acquisition binds another protocol")
    acquired={r["observation"]:r["sha256"] for r in acquisition["records"]}
    need(digest(prior/"misura.py")==rule["originalMeasurementSha256"] and
         digest(prior/"protocollo.json")==rule["originalProtocolSha256"] and
         digest(prior/"riscontro.json")==aux["originalReportSha256"] and
         digest(prior/"gaia-catalogo.json")==aux["gaiaCatalogSha256"],"Anchor inputs differ")
    original=json.loads((prior/"protocollo.json").read_bytes())
    baseline={f["target"]:{c["chip"]:c for c in f["chips"]}
              for f in json.loads((prior/"riscontro.json").read_bytes())["fields"]}
    measure=hook_measure(prior/"misura.py")
    detect=run_path(str(prior/"misura.py"))["peaks"]
    gaia=json.loads((prior/"gaia-catalogo.json").read_bytes())["data"]
    result=[]
    for target, (anchor,*repeats) in sorted(rule["pairs"].items()):
        epochs_and_chips=[load(fits,WCS,prior/"source"/f"{anchor}_flc.fits",target,anchor,rule["anchorSha256"][anchor])]
        for obs in repeats:
            epochs_and_chips.append(load(fits,WCS,root/"source"/f"{obs}_flc.fits",target,obs,acquired[obs]))
        epochs=[e for e, _ in epochs_and_chips]
        need(max(epochs)-min(epochs)<=rule["maxRepeatSpanDays"],"Repeat epoch exceeds diagnostic window")
        fields=[]
        for chip in (1,2):
            a, *r=[field[chip] for _,field in epochs_and_chips]
            pam_path=prior/f"UVIS{chip}wfc3_map.fits"
            need(digest(pam_path)==original["pam"][str(chip)],"PAM differs")
            n,vetoes=audit_peaks(np,detect,measure,a,fits.getdata(pam_path),original)
            baseline_chip=baseline[target][chip]
            need(n==baseline_chip["candidates"] and len(vetoes)==baseline_chip["bandVetoCounts"].get("F606W:NEIGHBOR_IN_ISOLATION_RADIUS",0),
                 "Original F606W veto is not reproduced")
            control=positive_control(np,a,r,gaia,float(Time(epochs[0],format="mjd",scale="utc").jyear),rule,aux)
            audit=check_repeats(np,a,r,vetoes,rule)
            need(sum(audit["perVeto"].values())==len(vetoes),"Veto partition differs")
            fields.append(dict(chip=chip,anchorCandidates=n,baselineVetoes=len(vetoes),gaiaPositiveControl=control,**audit))
        result.append(dict(target=target,observationIds=[anchor,*repeats],spanDays=max(epochs)-min(epochs),chips=fields))
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(fields=result,protocolSha256=digest(root/"protocollo.json"),
                       runProgramSha256=digest(Path(__file__)),controlProtocolSha256=digest(root/"protocollo-controlli.json"),
                       acquisitionSha256=digest(root/"acquisizione.json"),scientificClosures=0,nativeExecutions=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
if __name__=="__main__":
    main()

