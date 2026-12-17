from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from math import log10
from pathlib import Path
from statistics import mean, median
import sys
import warnings

PINS = {
    "riscontro.json": "64108b539b24c65c03c1a03a34499efe68c4abef531c3ee779ed811989b113df",
    "misura.py": "7d3e848773b62a9f67fe5b04882276488212c4487f5548c1e39cc625010d1731",
    "acquisizione.json": "9ef2ef24e5724285a51a176e36c572b3eaa11171f0d94d900e4cf4829e907c3c",
    "protocollo.json": "a5a55823e81051807d6a72ca341c1044ab0b5b7590a8b69205b75880548a0387",
    "riscontro-11907.json": "5d42f0e20af4d6b6304d2a8e1cfb514682a1b2b2f7d462e8b87f3c5f97a87323",
}
DONOR = "e3e51a7dbabb8ca2ca83252d1a823e3b962f7f3d9983481d357e094984f9f188"
BANDS = ("F438W","F606W","F814W")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest differs: {path}")
    return raw


def write(path,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as dst:
            dst.write(raw)
    return sha256(raw).hexdigest()


def verified_function(path,pin,name):
    namespace = {"__name__":"verified_helper"}
    exec(compile(checked(path,pin),str(path),"exec"),namespace)
    return namespace[name]


def donor_diagnostic(np,sci,dq,seed,p):
    half=p["donorHalfBoxPx"]
    x,y=np.rint(seed).astype(int)
    height,width=sci.shape
    if not (half<=x<width-half and half<=y<height-half):
        return "DONOR_WINDOW_BOUNDARY"
    patch=sci[y-half:y+half+1,x-half:x+half+1]
    good=(dq[y-half:y+half+1,x-half:x+half+1]==0)&np.isfinite(patch)
    if good.sum()<2:
        return "DONOR_NO_CLEAN_SUPPORT"
    contrast=patch-np.median(patch[good])
    j,i=np.unravel_index(np.argmax(np.where(good,contrast,-np.inf)),patch.shape)
    yy,xx=np.ogrid[:patch.shape[0],:patch.shape[1]]
    outside=good&((yy-j)**2+(xx-i)**2>p["exclusionAroundPeakPx"]**2)
    if not outside.any():
        return "DONOR_NO_COMPARISON_SUPPORT"
    if contrast[j,i]<p["minimumDonorPeakElectrons"]:
        return "DONOR_LOW_PEAK"
    if contrast[j,i]<p["minimumProminenceRatio"]*contrast[outside].max():
        return "DONOR_LOW_PROMINENCE"
    return "DONOR_ACCEPTED"


def main():
    root,parent,deps,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Numerical runtime differs")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    params=dict(donorHalfBoxPx=20,exclusionAroundPeakPx=4,minimumDonorPeakElectrons=1000,
                minimumProminenceRatio=3,maximumDonorAgreementPx=1.5)
    protocol=write(root/"protocollo.json",dict(schema="BKL046_GRW70_11426_CROSSBAND_CENTER_V1",pins=PINS,
                    donorCode= DONOR, parameters=params, axis="FILTER_COLOR/2",
                    grouping="Exactly one exposure per band at identical chip, visit and dither within the original time limit.",
                    seed="WCS from target header, as in the 11426 parent screening. Cross-band replacement is diagnostic.",
                    transfer="Freeze median color growth from two prior UVIS1 visits; equal-weight qualified dithers per held-out visit."))
    data={n:json.loads(checked(parent/n,h)) for n,h in PINS.items() if n.endswith(".json")}
    plan,primary,capture,training=(data[n] for n in ("protocollo.json","riscontro.json","acquisizione.json","riscontro-11907.json"))
    donor=verified_function(root/"donor-11907.py",DONOR,"donor_peak")
    measure=verified_function(parent/"misura.py",PINS["misura.py"],"measure")
    pams={int(k):fits.getdata(BytesIO(checked(parent/f"UVIS{k}wfc3_map.fits",pin))) for k,pin in plan["pam"].items()}
    member={r["file"]:r["sha256"] for row in capture["records"] for r in row["entries"]}
    groups=defaultdict(list)
    for r in primary["rows"]:
        if "seedXY" in r:
            groups[r["visit"],r["chip"],tuple(r["dither"])].append(r)
    attempts=[]
    accepted=defaultdict(list)
    results=Counter()
    donor_states=Counter()
    for (visit,chip,dither), rows in sorted(groups.items()):
        group=dict(visit=visit,chip=chip,dither=dither,frames=[r["file"] for r in rows],outcomes=[])
        attempts.append(group)
        if len(rows)!=3 or {r["band"] for r in rows}!=set(BANDS):
            group["state"]="BAND_GROUP_INCOMPLETE_OR_AMBIGUOUS"
            continue
        span=max(r["startMjd"] for r in rows)-min(r["startMjd"] for r in rows)
        if span>plan["maxTripletSpanDays"]:
            group["state"]="TIME_LIMIT"
            continue
        group["spanDays"]=span
        frames={}
        for row in rows:
            raw=checked(parent/"source"/row["file"],member[row["file"]])
            with fits.open(BytesIO(raw),memmap=False) as image:
                sci,=[h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==chip]
                header=sci.header.copy()
                err,dq=(image[key,header["EXTVER"]].data for key in ("ERR","DQ"))
                frames[row["band"]]=(row, WCS(header,image).celestial, header, sci.data.astype(float),err.astype(float),dq.copy())
        reference={b:donor(np,x[3],x[5],x[0]["seedXY"],params) for b,x in frames.items()}
        diagnostic={b:donor_diagnostic(np,x[3],x[5],x[0]["seedXY"],params) for b,x in frames.items()}
        if any((reason=="DONOR_ACCEPTED") != (reference[b] is not None) for b,reason in diagnostic.items()):
            raise ValueError("Donor diagnosis differs from pinned implementation")
        group["donorDiagnostics"]=diagnostic
        donor_states.update(diagnostic.values())
        group["availableDonors"]=[b for b,r in reference.items() if r is not None]
        for band,(row,wcs,header,sci,err,dq) in sorted(frames.items()):
            result=dict(file=row["file"],band=band,exptimeSeconds=row["exptimeSeconds"],originalState=row["state"],
                        fluxCalibratedRadii={})
            group["outcomes"].append(result)
            supports=[b for b in BANDS if b!=band and reference[b] is not None]
            result["state"]="DONOR_SUPPORT_REFUSED"
            if len(supports)==2:
                xy=np.array([wcs.world_to_pixel_values(*frames[b][1].pixel_to_world_values(*reference[b]["xy"])) for b in supports])
                if not np.isfinite(xy).all():
                    result["state"]="DONOR_NONFINITE"
                else:
                    sep=float(np.linalg.norm(xy[0]-xy[1]))
                    result["donorSeparationPx"]=sep
                    x,y=seed=xy.mean(axis=0)
                    result["predictedXY"]=seed.tolist()
                    if sep>params["maximumDonorAgreementPx"]:
                        result["state"]="DONOR_DISAGREEMENT"
                    elif not (28<=x<sci.shape[1]-28 and 28<=y<sci.shape[0]-28):
                        result["state"]="PREDICTED_BOUNDARY"
                    else:
                        result["state"]=measure(np,sci,err,dq,pams[chip],seed,header,plan,result)
            results[result["state"]]+=1
        group["state"]="INCOMPLETE"
        if all(r["state"]=="MEASURED_BOTH_RADII" for r in group["outcomes"]):
            values={r["band"]:2500*log10(r["fluxCalibratedRadii"]["10"]/r["fluxCalibratedRadii"]["5"]) for r in group["outcomes"]}
            group["growthMmag"]={f"{a}-{b}":values[a]-values[b] for a,b in combinations(BANDS,2)}
            group["state"]="COMPLETE"
            accepted[visit,chip].append(group["growthMmag"])
    values=defaultdict(dict)
    for f in training["frames"]:
        if f["chip"]==1:
            values[f["visit"]][f["band"]]=f["flcGrowthMmag"]
    if len(values)!=2 or set(values)&{r["visit"] for r in primary["rows"]}:
        raise ValueError("Training visits differ")
    colors={f"{a}-{b}":median(v[a]-v[b] for v in values.values()) for a,b in combinations(BANDS,2)}
    visits=[dict(visit=v,chip=chip,triplets=len(rows),growthMmag={c:mean(r[c] for r in rows) for c in colors})
            for (v,chip),rows in sorted(accepted.items())]
    transfer=[dict(visit=r["visit"],color=c,uncorrectedMmag=r["growthMmag"][c],correctedMmag=r["growthMmag"][c]-p)
              for r in visits if r["chip"]==1 for c,p in colors.items()]
    summary=dict(groupStates=dict(Counter(r["state"] for r in attempts)),frameStates=dict(results),acceptedVisits=visits,
                 donorDiagnosticCounts=dict(donor_states),donorCountByTestedGroup=dict(Counter(str(len(g["availableDonors"])) for g in attempts if "availableDonors" in g)),
                 trainingVisits=sorted(values),fixedCorrectionMmag=colors,transfer=transfer)
    pin=write(target,dict(summary=summary,groups=attempts,protocolSha256=protocol,scientificClosures=0,nativeExecutions=0))
    print(pin,json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()



