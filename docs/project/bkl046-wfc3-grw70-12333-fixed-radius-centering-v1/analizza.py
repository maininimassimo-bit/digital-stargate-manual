from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from math import log10
from pathlib import Path
import sys

COLOR="c5cacba3738cfe569bba193d30b2088d869d5b7eeb42c90497a55481639f9539"
PINS={"riscontro-gaia.json":"e875980faddb7a215bfa3b578ddae2b61f7dedfa2710934157397461b8ff3a99",
      "acquisizione.json":"bb1da29d2c2b0bbf9c57721df25f8bbfc539b4215c381aecd367474b002867b5",
      "protocollo.json":"8a49840ac729095a0d53b629a569a56ead0a34790efdb54500e079aa196c2a7f"}
STEPS=(-0.50,-0.25,0.0,0.25,0.50)


def pin(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Input differed: {path}")
    return raw


def freeze(path,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as out:
            out.write(data)
    return sha256(data).hexdigest()


def shifted(np,fits,pam,blob,saved,chip,plan,base):
    with fits.open(BytesIO(blob),memmap=False) as hd:
        sci,=[h for h in hd if h.name=="SCI" and h.header["CCDCHIP"]==chip]
        h=sci.header
        err,dq=(hd[k,h["EXTVER"]] for k in ("ERR","DQ"))
        ox,oy=(abs(float(h[k])) for k in ("LTV1","LTV2"))
        if not ox.is_integer() or not oy.is_integer():
            raise ValueError("Nonintegral PAM footprint")
        ox,oy=int(ox),int(oy)
        ny,nx=sci.shape
        area=pam[oy:oy+ny,ox:ox+nx]
        signal=sci.data.astype(float)*area
        uncertainty=err.data.astype(float)*area
        clean=(dq.data==0)&np.isfinite(signal)&np.isfinite(uncertainty)&(uncertainty>0)
        factor=float(h["PHOTFLAM"])/saved["exptimeSeconds"]
    yy,xx=np.ogrid[:ny,:nx]
    lo,hi=plan["skyAnnulus"]
    px,py=saved["centerXY"]
    valid={}
    outcomes=Counter()
    for dx,dy in product(STEPS,repeat=2):
        x,y=px+dx,py+dy
        if not (hi<=x<nx-hi and hi<=y<ny-hi):
            outcomes["EDGE"]+=1
            continue
        rad=(xx-x)**2+(yy-y)**2
        aperture=rad<=25
        if not clean[aperture].all():
            outcomes["APERTURE_SUPPORT"]+=1
            continue
        ann=(rad>=lo*lo)&(rad<=hi*hi)
        sky=ann&clean
        if sky.sum()<plan["minSkyFraction"]*ann.sum():
            outcomes["SKY_SUPPORT"]+=1
            continue
        flux=float(np.sum(signal[aperture]-np.median(signal[sky])))*factor
        if flux<=0:
            outcomes["NONPOSITIVE"]+=1
            continue
        valid[dx,dy]=flux
    if (0.,0.) not in valid or abs(valid[0.,0.]/base-1)>1e-9:
        raise ValueError("Frozen nominal aperture did not replay")
    return valid,dict(outcomes)


def compare(reference,by_visit,values):
    chip=reference["chip"]
    left,right=reference["visits"]
    a,b=reference["color"].split("-")
    terms=[]
    for visit,direction in ((left,1),(right,-1)):
        dithers=by_visit[visit,chip]
        for frame in dithers:
            for band,sign in ((a,-1),(b,1)):
                file=frame["frames"][band]["file"]
                terms.append({offset:direction*sign*2500*log10(flux)/len(dithers) for offset,flux in values[file].items()})
    common=set.intersection(*(set(t) for t in terms))
    sums={offset:sum(t[offset] for t in terms) for offset in sorted(common)}
    nominal=reference["differenceMmag"]
    if abs(sums[0.,0.]-nominal)>1e-8:
        raise ValueError("Original color contrast did not replay")
    sigma=reference["sigmaMmag"]["medianSector"]
    bounds=[sum(min(t.values()) for t in terms),sum(max(t.values()) for t in terms)]
    safe=lambda interval: interval[0]>3*sigma or interval[1]<-3*sigma
    shared=[min(sums.values()),max(sums.values())]
    return dict(chip=chip,visits=[left,right],color=reference["color"],nominalMmag=nominal,
                nominalSigmaMmag=sigma,nominalAbove3=abs(nominal)>3*sigma,commonOffsets=len(common),
                commonRangeMmag=shared,independentRangeMmag=bounds,
                allCommonAbove3=safe(shared),allIndependentAbove3=safe(bounds))


def main():
    root,parent,deps,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differed")
    basis=json.loads(pin(root/"riscontro-colore5.json",COLOR))
    d={name:json.loads(pin(parent/name,h)) for name,h in PINS.items()}
    plan=d["protocollo.json"]
    capture=d["acquisizione.json"]
    groups={(g["visit"],g["chip"],tuple(g["dither"])):g for g in d["riscontro-gaia.json"]["groups"]}
    files={e["file"]:e["sha256"] for a in capture["records"] for e in a["entries"]}
    maps={int(k):fits.getdata(BytesIO(pin(parent/f"UVIS{k}wfc3_map.fits",v))) for k,v in plan["pam"].items()}
    protocol=freeze(root/"protocollo.json",dict(schema="BKL046_12333_FIXED_RADIUS_CENTER_GRID_V1",inputs=PINS,color=COLOR,
        gridOffsetsPerAxis=STEPS,radiusPx=5,axis="FILTER_COLOR/2",
        scope="Keep exact sample, DQ, sky and calibration. Hold original formal ERR+sector noise fixed.",
        method="Perturb every archived centroid. Contrast shared offsets and exact extrema for independent shifts."))
    by_visit=defaultdict(list)
    values={}
    frames=[]
    for g in basis["dithers"]:
        chip=g["chip"]
        saved=groups[g["visit"],chip,tuple(g["dither"])]["crossBandStates"]
        by_visit[g["visit"],chip].append(g)
        for b,frame in g["frames"].items():
            file=frame["file"]
            if file!=saved[b]["file"] or file in values:
                raise ValueError("Cohort differs")
            valid,outcomes=shifted(np,fits,maps[chip],pin(parent/"source"/file,files[file]),saved[b],chip,plan,frame["flux"])
            values[file]=valid
            frames.append(dict(file=file,validOffsets=len(valid),rejections=outcomes,
                               offsets=[dict(shiftPx=k,flux=v) for k,v in valid.items()]))
    contrasts=[compare(row,by_visit,values) for row in basis["betweenVisits"]]
    if len(frames)!=33 or len(contrasts)!=48:
        raise ValueError("Frozen cohort differs")
    retained=[r for r in contrasts if r["nominalAbove3"]]
    summary=dict(contrasts=len(contrasts),frames=len(frames),nominalAbove3=len(retained),
                 commonCenterStableAbove3=sum(r["allCommonAbove3"] for r in retained),
                 independentCenterStableAbove3=sum(r["allIndependentAbove3"] for r in retained),
                 minimumSharedOffsets=min(r["commonOffsets"] for r in contrasts),
                 validOffsetCount=sum(r["validOffsets"] for r in frames),
                 largestIndependentMovementMmag=max(max(abs(x-r["nominalMmag"]) for x in r["independentRangeMmag"]) for r in contrasts))
    digest=freeze(target,dict(protocolSha256=protocol,summary=summary,frames=frames,contrasts=contrasts,
                              scientificClosures=0,nativeExecutions=0))
    print(digest,json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()

