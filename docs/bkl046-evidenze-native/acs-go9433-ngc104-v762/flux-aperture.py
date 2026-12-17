from collections import Counter
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
import warnings

base, match_file, out, packages, pam_dir = map(Path, sys.argv[1:])
sys.path.insert(0,str(packages))
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
warnings.filterwarnings("ignore", category=FITSFixedWarning)

pam_pins={1:"025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c",
          2:"e372a9f1e4409531422b3679b58073967584244de46fcfc27b1a190bf6b005a3"}
pams={}
for chip, expected in pam_pins.items():
    path=pam_dir/f"wfc{chip}_newpam.fits"
    with path.open("rb") as source:
        if file_digest(source,"sha256").hexdigest()!=expected:
            raise ValueError(f"PAM {chip} pin mismatch")
    with fits.open(path,memmap=False) as image:
        area=image[0].data
        if area.shape!=(2048,4096) or not np.isfinite(area).all() or area.min()<0.8 or area.max()>1.2:
            raise ValueError(f"PAM {chip} geometry or normalization")
        pams[chip]=area

def read_json(path, expected):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=expected:
        raise ValueError(f"{path.name} pin mismatch")
    return json.loads(content)

manifest={r["root"]:r for r in read_json(base/"fits-manifest.json",
    "e8103c9c4ab3853cafda50e0d336be7c58e60b9cc0ab27c325caf0a208f0dc31")}
pairs=read_json(match_file,"874637bb82c91657f9f8e46c79da85bc8ec68a1c8485c149a6dd1b5491bb8160")
sources=[r for r in pairs["sources"] if not (r["firstCoreFlags"]|r["secondCoreFlags"])]
side=40
yy,xx=np.mgrid[-side:side+1,-side:side+1]
rsq=xx*xx+yy*yy
disk=rsq<=25
central=rsq<=9
annulus=(rsq>=100)&(rsq<=225)


sector = np.floor((np.arctan2(yy,xx)+np.pi)*(8/(2*np.pi))).astype(int)%8

def conditional_sigma(data, dq, err, weight, region):
    good = annulus & (dq==0) & np.isfinite(data)
    local=data[good].astype(np.float64)
    sectors=sector[good]
    if min(np.bincount(sectors,minlength=8))<12:
        raise ValueError("Insufficient independent annulus-sector coverage")
    spread=1.4826*np.median(np.abs(local-np.median(local)))
    median_se=1.2533*spread/np.sqrt(len(local))
    deletions=np.array([np.median(local[sectors!=k]) for k in range(8)])
    block_se=np.sqrt((7/8)*np.sum((deletions-deletions.mean())**2))
    sky_se=max(median_se,block_se)
    if not np.isfinite(err[region]).all() or np.any(err[region]<=0):
        raise ValueError("Invalid ERR in accepted aperture")
    pixel=np.sqrt(np.sum((err[region].astype(np.float64)*weight[region])**2))
    sky_term=sky_se*np.sum(weight[region],dtype=np.float64)
    return float(np.hypot(pixel,sky_term)),float(pixel),float(sky_term)


cutoffs=(0.01,0.02,0.05)
tiny=(xx*xx+yy*yy)<=4

def local_neighbours(data, dq, err, footprint, background):
    # A two-pixel buffer includes some stellar wings outside the measured footprint.
    buffered=footprint.copy()
    for _ in range(2):
        broadened=buffered.copy()
        broadened[1:,:]|=buffered[:-1,:]
        broadened[:-1,:]|=buffered[1:,:]
        broadened[:,1:]|=buffered[:,:-1]
        broadened[:,:-1]|=buffered[:,1:]
        buffered=broadened
    main=float(np.sum(data[tiny]-background,dtype=np.float64))
    if main<=0:
        raise ValueError("Invalid central comparison flux")
    core=data[2:-2,2:-2]
    error=err[2:-2,2:-2]
    candidates=(buffered&(rsq>=9))[2:-2,2:-2] & np.isfinite(core) & np.isfinite(error) & (error>0)
    candidates &= (core-background)>=np.maximum(35,5*error)
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if dx or dy:
                candidates &= core>data[2+dy:data.shape[0]-2+dy,2+dx:data.shape[1]-2+dx]
    found=[]
    yy0,xx0=np.nonzero(candidates)
    for y,x in zip(yy0+2,xx0+2):
        patch=data[y-2:y+3,x-2:x+3]
        flags=dq[y-2:y+3,x-2:x+3]
        region=tiny[side-2:side+3,side-2:side+3]
        if not np.isfinite(patch[region]).all():
            continue
        rel=float(np.sum(patch[region]-background,dtype=np.float64))/main
        found.append({"offsetPixels":[int(x-side),int(y-side)],"relativeCoreFlux":rel,
                      "dq":int(np.bitwise_or.reduce(flags[region]))})
    return sorted(found,key=lambda row:(-row["relativeCoreFlux"],row["offsetPixels"]))


def sky(data, flags, region=annulus):
    valid=region&(flags==0)&np.isfinite(data)
    if np.count_nonzero(valid)<.90*np.count_nonzero(region):
        return None
    return float(np.median(data[valid]))

def stamp(data, xy):
    x,y=np.rint(xy).astype(int)
    if x<side or y<side or x>=data.shape[1]-side or y>=data.shape[0]-side:
        return None
    return data[y-side:y+side+1,x-side:x+side+1]

def read(root,seconds):
    row=manifest[root]
    path=base/row["file"]
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=row["sha256"]:
            raise ValueError(f"{root} hash")
    result={}
    with fits.open(path,memmap=False) as image:
        h=image[0].header
        if h["ROOTNAME"].lower()!=root or h["EXPTIME"]!=seconds or h["CCDGAIN"]!=2:
            raise ValueError(f"{root} FITS identity")
        for version in (1,2):
            sci=image["SCI",version]
            if str(sci.header.get("BUNIT")).strip().upper()!="ELECTRONS":
                raise ValueError(f"Unexpected BUNIT {root}")
            result[version]=(sci.data.astype(np.float32,copy=False),
                             image["DQ",version].data.astype(np.uint16,copy=False),
                             WCS(sci.header, fobj=image, relax=True),int(sci.header["CCDCHIP"]),image["ERR",version].data.astype(np.float32,copy=False))
    return result

def registration(guess, data, dq):
    offsets=[]
    is_test=[]
    for i,point in enumerate(guess):
        if not np.isfinite(point).all():
            continue
        x,y=np.rint(point).astype(int)
        if x<6 or y<6 or x>=data.shape[1]-6 or y>=data.shape[0]-6:
            continue
        patch=data[y-4:y+5,x-4:x+5]
        iy,ix=np.unravel_index(np.argmax(patch),patch.shape)
        if not (1<=ix<=7 and 1<=iy<=7) or patch[iy,ix]<1000:
            continue
        X,Y=x+ix-4,y+iy-4
        if np.any(dq[Y-2:Y+3,X-2:X+3]):
            continue
        local=data[Y-2:Y+3,X-2:X+3]
        weight=np.maximum(local-np.median(patch),0)
        if not np.isfinite(weight).all() or weight.sum()<=0:
            continue
        gy,gx=np.mgrid[-2:3,-2:3]
        delta=np.array([X+(gx*weight).sum()/weight.sum(),Y+(gy*weight).sum()/weight.sum()])-point
        offsets.append(delta)
        is_test.append(i%3==0)
    values=np.asarray(offsets)
    test=np.asarray(is_test,dtype=bool)
    if len(values)<60 or min(test.sum(),(~test).sum())<20:
        raise ValueError("Too few independent registration anchors")
    train=values[~test]
    median=np.median(train,axis=0)
    train=train[np.linalg.norm(train-median,axis=1)<1]
    if len(train)<30:
        raise ValueError("Too few training inliers")
    median=np.median(train,axis=0)
    residual=np.linalg.norm(values[test]-median,axis=1)
    p90=float(np.quantile(residual,.9))
    if p90>.75:
        raise ValueError(f"Registration held-out P90 {p90}")
    return median,{"translationPx":list(median),"trainingInliers":len(train),"heldOut":len(residual),"heldOutP90Px":p90}

def component_from_core(flag, core_radius=5, collar=1):
    marked=(flag&256)!=0
    stack=list(zip(*np.nonzero(marked&central)))
    seen=set()
    while stack:
        y,x=stack.pop()
        if (y,x) in seen:
            continue
        seen.add((y,x))
        if min(x,y)==0 or max(x,y)==2*side:
            return None,"TRAIL_TOUCHES_WINDOW"
        for a,b in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if marked[a,b] and (a,b) not in seen:
                stack.append((a,b))
    mask=(rsq<=core_radius**2)
    for y,x in seen:
        if abs(x-side)>4:
            return None,"TRAIL_SPREADS_LATERALLY"
        if min(x,y,2*side-x,2*side-y)<collar:
            return None,"TRAIL_TOUCHES_WINDOW"
        mask[y-collar:y+collar+1,x-collar:x+collar+1]=True
    return mask,len(seen)


variants=((5,1,12,18),(5,1,15,21),(6,2,12,18),(7,3,15,21))

def aperture_sensitivity(short,shortdq,long,longdq,shortpam,longpam,base_ratio):
    results=[]
    for core_radius,collar,inner,outer in variants:
        region,ntrail=component_from_core(longdq,core_radius,collar)
        result={"radius":core_radius,"collar":collar,"skyAnnulus":[inner,outer]}
        if region is None:
            results.append(result|{"status":ntrail})
            continue
        if np.any(shortdq[region]) or np.any(longdq[region]&0xfeff):
            results.append(result|{"status":"DQ_MIXED"})
            continue
        if np.count_nonzero(longdq[region]&256)!=ntrail:
            results.append(result|{"status":"ADJOINING_UNLINKED_SATURATION"})
            continue
        use=(rsq>=inner**2)&(rsq<=outer**2)&~region
        ss=sky(short,shortdq,use)
        ls=sky(long,longdq,use)
        if ss is None or ls is None or not np.isfinite(short[region]).all() or not np.isfinite(long[region]).all():
            results.append(result|{"status":"BACKGROUND_OR_NONFINITE"})
            continue
        sf=np.sum((short[region].astype(np.float64)-ss)*shortpam[region],dtype=np.float64)
        lf=np.sum((long[region].astype(np.float64)-ls)*longpam[region],dtype=np.float64)
        if min(sf,lf)<=0:
            results.append(result|{"status":"NONPOSITIVE_FLUX"})
            continue
        ratio=float(lf/(sf*34))
        results.append(result|{"status":"OK","aperturePixels":int(np.count_nonzero(region)),
                               "ratio":ratio,"change":ratio-base_ratio})
    return results


def compare(pos1,pos2,a,adq,b,bdq,pam,ae,be):
    if not np.isfinite(pos2).all():
        return {"status":"EDGE"}
    short, shortdq, long, longdq = stamp(a,pos1),stamp(adq,pos1),stamp(b,pos2),stamp(bdq,pos2)
    if any(v is None for v in (short,shortdq,long,longdq)):
        return {"status":"EDGE"}
    region,size=component_from_core(longdq)
    if region is None:
        return {"status":size}
    shortbits=int(np.bitwise_or.reduce(shortdq[region]))
    longbits=int(np.bitwise_or.reduce(longdq[region]))
    info={"trailPixels":size,"shortFlags":shortbits,"longFlags":longbits,"aperturePixels":int(np.count_nonzero(region))}
    if shortbits or longbits & ~256:
        return info|{"status":"DQ_MIXED"}
    if size==0 and longbits:
        return info|{"status":"OFF_CORE_SATURATION"}
    if np.any((longdq[region]&256)!=0) and np.count_nonzero(longdq[region]&256)!=size:
        return info|{"status":"ADJOINING_UNLINKED_SATURATION"}
    ss=sky(short,shortdq)
    ls=sky(long,longdq)
    if ss is None or ls is None or not np.isfinite(short[region]).all() or not np.isfinite(long[region]).all():
        return info|{"status":"BACKGROUND_OR_NONFINITE"}
    sf=float(np.sum((short[region].astype(np.float64)-ss)*stamp(pam,pos1)[region],dtype=np.float64))
    lf=float(np.sum((long[region].astype(np.float64)-ls)*stamp(pam,pos2)[region],dtype=np.float64))
    if min(sf,lf)<=0:
        return info|{"status":"NONPOSITIVE_FLUX"}
    s1,p1,b1=conditional_sigma(short,shortdq,stamp(ae,pos1),stamp(pam,pos1),region)
    s2,p2,b2=conditional_sigma(long,longdq,stamp(be,pos2),stamp(pam,pos2),region)
    sigma=(lf/(sf*34))*np.hypot(s1/sf,s2/lf)
    sensitivity=aperture_sensitivity(short,shortdq,long,longdq,stamp(pam,pos1),stamp(pam,pos2),lf/(sf*34)) if size else []
    return info|{"apertureSensitivity":sensitivity,"neighbourPeaks":local_neighbours(short,shortdq,stamp(ae,pos1),region,ss),"sigmaRatio":float(sigma),"shortSigmaComponentsElectrons":[p1,b1],"longSigmaComponentsElectrons":[p2,b2],"status":"SATURATED_CORE" if size else "UNSATURATED_CONTROL",
                 "shortElectrons":sf,"longElectrons":lf,"ratioNormalized":lf/(sf*34)}

def visit(short,long,coord,chipkey):
    status={}
    registrations={}
    A=read(short,10)
    B=read(long,340)
    for version,(a,adq,w1,chip,ae) in A.items():
        b,bdq,w2,longchip,be=B[version]
        if chip!=longchip:
            raise ValueError("Unexpected chip permutation")
        selected=[(i,r) for i,r in enumerate(sources) if r[chipkey]==version]
        positions=np.asarray([r[coord] for _,r in selected])
        predicted=w2.all_world2pix(w1.all_pix2world(positions,0),0,quiet=True,maxiter=30,tolerance=1e-5)
        offset,registrations[version]=registration(predicted,b,bdq)
        for (i,_),p1,p2 in zip(selected,positions,predicted+offset):
            status[i]=compare(p1,p2,a,adq,b,bdq,pams[chip],ae,be)
    if len(status)!=len(sources):
        raise ValueError("Incomplete status ledger")
    return status,registrations

one,reg1=visit("j6mf01b0q","j6mf01b1q","first","sourceExtension")
two,reg2=visit("j6mf95l3q","j6mf95l4q","second","targetExtension")
both=[{"sourceOrdinal":i,"visit01":one[i],"visit95":two[i]} for i in range(len(sources))]
summary={"visit01":dict(Counter(v["status"] for v in one.values())),
         "visit95":dict(Counter(v["status"] for v in two.values()))}
for k in ("SATURATED_CORE","UNSATURATED_CONTROL"):
    v=np.asarray([[a["visit01"]["ratioNormalized"],a["visit95"]["ratioNormalized"]] for a in both
                  if a["visit01"]["status"]==a["visit95"]["status"]==k])
    stats={"count":len(v)}
    if len(v):
        stats.update({"visit01Median":float(np.median(v[:,0])),"visit95Median":float(np.median(v[:,1])),
                      "visit01P90AbsoluteDeviationFromOne":float(np.quantile(np.abs(v[:,0]-1),.9)),
                      "visit95P90AbsoluteDeviationFromOne":float(np.quantile(np.abs(v[:,1]-1),.9)),
                      "interVisitP90AbsoluteRatioDifference":float(np.quantile(np.abs(v[:,0]-v[:,1]),.9))})
    summary[k]=stats

def pulls(status):
    usable=[(r["visit01"],r["visit95"]) for r in both if r["visit01"]["status"]==r["visit95"]["status"]==status]
    z=np.array([(a["ratioNormalized"]-b["ratioNormalized"])/np.hypot(a["sigmaRatio"],b["sigmaRatio"]) for a,b in usable])
    return {"count":len(z),"medianSignedInterVisitPull":float(np.median(z)),
            "p90AbsoluteInterVisitPull":float(np.quantile(np.abs(z),.9)),
            "fractionAbsoluteInterVisitPullAbove3":float(np.mean(np.abs(z)>3)),
            "medianSigmaRatioVisit01":float(np.median([a["sigmaRatio"] for a,_ in usable])),
            "medianSigmaRatioVisit95":float(np.median([b["sigmaRatio"] for _,b in usable]))}

summary["conditionalPulls"] = {key:pulls(key) for key in ("SATURATED_CORE","UNSATURATED_CONTROL")}


def crowding_summary():
    shared=[r for r in both if r["visit01"]["status"]==r["visit95"]["status"]=="SATURATED_CORE"]
    rows=[]
    for threshold in cutoffs:
        def any_peak(r, include_flagged):
            return any(p["relativeCoreFlux"]>=threshold and (p["dq"]==0 or include_flagged)
                       for k in ("visit01","visit95") for p in r[k]["neighbourPeaks"])
        retained=[r for r in shared if not any_peak(r,True)]
        changes=[abs(r["visit01"]["ratioNormalized"]-r["visit95"]["ratioNormalized"]) for r in retained]
        rows.append({"relativeFluxCutoff":threshold,
                     "anyPeakInEitherVisit":sum(any_peak(r,True) for r in shared),
                     "unflaggedPeakInEitherVisit":sum(any_peak(r,False) for r in shared),
                     "noPeakAboveCutoffInEitherVisit":len(retained),
                     "retainedInterVisitP90AbsoluteRatioDifference":float(np.quantile(changes,.9)) if changes else None})
    return rows

summary["crowdingSensitivity"]=crowding_summary()


def sensitivity_summary():
    shared=[r for r in both if r["visit01"]["status"]==r["visit95"]["status"]=="SATURATED_CORE"]
    fixed=[r for r in shared if all(p["relativeCoreFlux"]<.01 for v in ("visit01","visit95") for p in r[v]["neighbourPeaks"])]
    reference=[abs(r["visit01"]["ratioNormalized"]-r["visit95"]["ratioNormalized"]) for r in fixed]
    metrics=[]
    for i,configuration in enumerate(variants):
        rows=[(r["visit01"]["apertureSensitivity"][i],r["visit95"]["apertureSensitivity"][i]) for r in fixed]
        eligible=[(k,a,b) for k,(a,b) in enumerate(rows) if a["status"]==b["status"]=="OK"]
        target=[abs(a["ratio"]-b["ratio"]) for _,a,b in eligible]
        baseline=[reference[k] for k,_,_ in eligible]
        raw=[abs(m["change"]) for _,a,b in eligible for m in (a,b)]
        metrics.append({"configuration":list(configuration),"bothVisitsRetained":len(eligible),
                        "visit01Statuses":dict(Counter(a["status"] for a,_ in rows)),
                        "visit95Statuses":dict(Counter(b["status"] for _,b in rows)),
                        "p90AbsoluteSingleRatioChange":float(np.quantile(raw,.9)) if raw else None,
                        "p90InterVisitDifferenceMatchedBaseline":float(np.quantile(baseline,.9)) if baseline else None,
                        "p90InterVisitDifferenceVariant":float(np.quantile(target,.9)) if target else None})
    return {"fixedCohortCount":len(fixed),"fixedCohortBaselineP90":float(np.quantile(reference,.9)),
            "variants":metrics}

summary["apertureSensitivity"]=sensitivity_summary()

result={"summary":summary,"registration":{"visit01":reg1,"visit95":reg2},
        "scope":"Two same-visit short/long pairs on NGC104. Fixed circular aperture plus contiguous full-well trail and one-pixel collar. Aperture sums are diagnostic. STScI time-averaged PAM applied by physical CCDCHIP to sky-subtracted native pixels. Conditional uncertainty propagates pixel ERR as independent and the common local-sky level with max of median asymptotic standard error and eight-sector jackknife. Short-frame secondary maxima are screened within an aperture buffered by two cardinal pixel steps. This test has no completeness guarantee for unresolved, faint or wing-only components. No calibration covariance or saturated-charge covariance modeled.",
        "scientificClosures":0,"pamSha256ByChip":pam_pins,"sources":both}
(out/"flux-ledger.json").write_text(json.dumps(result,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"summary":summary,"registration":result["registration"]}))