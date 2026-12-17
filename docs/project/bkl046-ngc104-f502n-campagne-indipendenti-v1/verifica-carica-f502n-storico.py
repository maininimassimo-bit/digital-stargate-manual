"""Test direct charge sums on the historical ACS F502N long/short cohort."""
from collections import Counter,deque
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
prior=Path(r"O:\BKL046-NGC104-controlli-positivi-v1")
ast=runpy.run_path(str(prior/"verifica-astrometria.py"))
astro=ast["astro"]
np,fits,WCS,Time=(ast[k] for k in ("np","fits","WCS","Time"))
pam_base=Path(r"O:\BKL046-NGC288-FLT-fotometria-v1")
cap=30
rr=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
aperture=rr<=12
core=rr<=3
annuli=((16,22),(20,28))


def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def positions(h,values,cfg):
    epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
    ra,dec,mag,ru=ast["sky"](values,epoch)
    out={}
    for ext in (1,2):
        sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
        w=WCS(sci.header,fobj=h)
        pos=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
        coeff,stats=astro["fit_anchors"](pos,sci,err,dq,mag,ru,cfg)
        if coeff is not None:
            good=np.isfinite(pos).all(axis=1)
            pos[good]+=astro["design"](pos[good])@coeff
        out[ext]=dict(sci=sci,err=err,dq=dq,stats=stats,coords=pos,chip=sci.header["CCDCHIP"])
    return out


def position(table,index,mag,target):
    eligible=[]
    for ext,row in table.items():
        if row["stats"]["status"]!="PASS":
            continue
        point=row["coords"][index]
        if not np.isfinite(point).all():
            continue
        x,y=np.rint(point).astype(int)
        ny,nx=row["sci"].shape
        if not (cap<=x<nx-cap and cap<=y<ny-cap):
            continue
        dx=row["coords"]-point
        valid=np.isfinite(dx).all(axis=1)&(mag<=target+3.5)
        valid[index]=False
        neighbour=float(np.min(np.linalg.norm(dx[valid],axis=1))) if valid.any() else None
        eligible.append((ext,point,neighbour))
    require(len(eligible)<2,index)
    return eligible[0] if eligible else None


def extract(table,mapping,pam,short):
    ext,point,near=mapping
    row=table[ext]
    if short:
        centre=astro["centroid"](row["sci"],row["err"],row["dq"],point,CONFIG)
        if centre is None or np.linalg.norm(centre-point)>1.5:
            return None
    else:
        centre=point
    x,y=np.rint(centre).astype(int)
    ny,nx=row["sci"].shape
    if not (cap<=x<nx-cap and cap<=y<ny-cap):
        return None
    window=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
    sky,error,flags=(np.asarray(row[k].section[window]) for k in ("sci","err","dq"))
    p=pam[row["chip"]][window]
    require(p.shape==rr.shape and np.isfinite(p).all() and (p>0).all(),centre)
    numeric=np.isfinite(sky)&np.isfinite(error)&(error>0)
    return dict(values=sky.astype(float)*p/(30 if short else 360),
                dq=np.asarray(flags,dtype=np.uint16),numeric=numeric,
                centre=[int(x),int(y)],near=near,chip=row["chip"])


def component(flags):
    sat=(flags&256)!=0
    seeds=[tuple(z) for z in np.argwhere(sat&core)]
    if not seeds:
        return "NO_FULL_WELL_AT_CORE",None
    seen=set()
    queue=deque(seeds[:1])
    ny,nx=sat.shape
    while queue:
        y,x=queue.popleft()
        if (y,x) in seen or not (0<=y<ny and 0<=x<nx) or not sat[y,x]:
            continue
        seen.add((y,x))
        queue.extend((y+dy,x+dx) for dy in (-1,0,1) for dx in (-1,0,1) if dx or dy)
    if any(m not in seen for m in seeds):
        return "MULTIPLE_FULL_WELL_COMPONENTS",None
    owned=np.zeros_like(sat)
    y,x=np.array(sorted(seen)).T
    owned[y,x]=True
    if (sat&aperture&~owned).any():
        return "OTHER_FULL_WELL_IN_APERTURE",owned
    if np.any(rr[owned]>11):
        return "TRAIL_NOT_CONTAINED",owned
    if np.any((flags[aperture]&2048)!=0):
        return "ADC_CLIPPING",owned
    return None,owned


def compare(long,short,owned):
    stamps=[long,*short]
    if any(s["near"] is not None and s["near"]<=12 for s in stamps):
        return dict(status="CROWDING")
    good=[np.isin(s["dq"],[0,64])&s["numeric"] for s in stamps]
    require(len(good)==3,"Two independent short exposures required")
    owned_good=owned&np.isin(long["dq"],[256,320])&long["numeric"]
    common=np.logical_and.reduce([good[0]|owned_good,*good[1:]])
    include=common&aperture
    count=int(include.sum())
    y,x=np.nonzero(owned)
    diagnostic=dict(trailPixels=len(y),trailSpanY=int(np.ptp(y)+1),
        included=count,skyCentres=[s["centre"] for s in stamps],
        chips=[s["chip"] for s in stamps],minNeighbourPx=min(
            (s["near"] for s in stamps if s["near"] is not None),default=None),
        dq4096LongInAperture=int(np.count_nonzero((long["dq"][aperture]&4096)!=0)))
    if not common[core].all() or not common[owned].all() or count<.97*aperture.sum():
        return dict(diagnostic,status="INSUFFICIENT_COMMON_SUPPORT")
    if any(np.any((s["dq"][aperture]&(256|2048))!=0) for s in short):
        return dict(diagnostic,status="SHORT_REFERENCE_SATURATED")
    values=[]
    for lo,hi in annuli:
        sky=np.logical_and.reduce(good)&(rr>=lo)&(rr<=hi)
        if sky.sum()<100:
            return dict(diagnostic,status="INSUFFICIENT_COMMON_SKY")
        rate=[float((s["values"][include]-np.median(s["values"][sky])).sum()) for s in stamps]
        if min(rate)<=0:
            return dict(diagnostic,status="NONPOSITIVE_SIGNAL")
        repeat=200*(rate[2]-rate[1])/(rate[2]+rate[1])
        errors=[100*(rate[0]/v-1) for v in rate[1:]]
        values.append(dict(annulus=[lo,hi],rates=rate,repeatShortPct=repeat,errorsPct=errors))
    status="MEASURED" if all(abs(v["repeatShortPct"])<=5 for v in values) else "SHORT_REFERENCES_DISAGREE"
    return dict(diagnostic,status=status,annuli=values,
                longAgreesWithinFivePct=status=="MEASURED" and all(
                    max(map(abs,v["errorsPct"]))<=5 for v in values))


def main():
    global CONFIG
    args=sys.argv[1:]
    require(args in (["14398"],["17656"],["14398","--verify"],["17656","--verify"]),"Invalid arguments")
    program=args[0]
    p=prior/"protocollo-astrometria-ngc104.json"
    CONFIG=json.loads(p.read_bytes())
    ids,values=ast["catalogue"](ast["prior"]/"gaia-dr3.csv",CONFIG)
    mag=values[:,5]
    footprint=base/"riscontro-impronte-f502n-storico.json"
    a=json.loads(footprint.read_bytes())
    roots=tuple(a["selected"][program])
    files={r["root"]:r for r in a["files"] if str(r["program"])==program}
    require(len(set(roots))==4 and set(roots)==set(files),"Unexpected cohort")
    shorts=tuple(r for r in roots if files[r]["seconds"]==30)
    longs=tuple(r for r in roots if files[r]["seconds"]==360)
    require(len(shorts)==len(longs)==2,"Unexpected durations")
    pairs={frozenset(row["roots"]):row["minimum"] for row in a["overlaps"] if set(row["roots"])<=set(roots)}
    require(len(pairs)==6 and min(pairs.values())>=.8,"Frame geometry below 80 percent")
    regions={}
    pins=json.loads((pam_base/"protocollo.json").read_bytes())["files"]
    for chip in (1,2):
        path=pam_base/f"wfc{chip}_newpam.fits"
        require(sha(path)==pins[path.name],path)
        regions[chip]=fits.getdata(path)
    rows=[]
    with ExitStack() as stack:
        tables={}
        for root in roots:
            folder="flc"
            path=base/folder/f"{root}_flc.fits"
            require(sha(path)==files[root]["sha256"],root)
            hdus=stack.enter_context(fits.open(path,memmap=False))
            require(hdus[0].header["ROOTNAME"].lower()==root and hdus[0].header["FILTER1"]=="F502N" and
                    hdus[0].header["EXPTIME"]==(360 if root in longs else 30),root)
            tables[root]=positions(hdus,values,CONFIG)
        stats={r:{str(row["chip"]):row["stats"] for row in tab.values()} for r,tab in tables.items()}
        for i in np.flatnonzero((mag>=11)&(mag<=18)):
            projected={r:position(tables[r],i,mag,mag[i]) for r in roots}
            for root in longs:
                if projected[root] is None:
                    continue
                long=extract(tables[root],projected[root],regions,False)
                state,owned=component(long["dq"])
                if state=="NO_FULL_WELL_AT_CORE":
                    continue
                result=dict(gaiaDR3=str(ids[i]),g=float(mag[i]),long=root,centerXY=long["centre"])
                if state is not None:
                    rows.append(dict(result,status=state))
                    continue
                if any(projected[r] is None for r in shorts):
                    rows.append(dict(result,status="NO_SHORT_FOOTPRINT"))
                    continue
                short=[extract(tables[r],projected[r],regions,True) for r in shorts]
                if any(x is None for x in short):
                    rows.append(dict(result,status="SHORT_CENTRE_NOT_VERIFIED"))
                    continue
                rows.append(dict(result,**compare(long,short,owned)))
    counts=Counter(x["status"] for x in rows)
    passed=[r for r in rows if r.get("longAgreesWithinFivePct")]
    result=dict(program=program,footprintSha256=sha(footprint),filter="F502N",exposures=roots,pins={r:files[r]["sha256"] for r in roots},astrometry=stats,
                catalogueSha256=CONFIG["catalogueSha256"],fitProtocolSha256=sha(p),
                candidateMagnitudeG=[11,18],aperturePx=12,minimumCommonSupport=.97,
                statuses=counts,withinFivePct=len(passed),uniquePassingSources=len({r["gaiaDR3"] for r in passed}),
                sources=rows,scientificClosures=0)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/f"riscontro-carica-{program}.json"
    if args[1:]==["--verify"]:
        require(out.read_bytes()==data,"Replay differs")
    else:
        with out.open("xb") as stream:
            stream.write(data)
    print(json.dumps(dict(statuses=counts,passed=len(passed),
        fits={r:{c:[q["status"],q.get("holdoutP90Px")] for c,q in a.items()} for r,a in stats.items()})))


if __name__=="__main__":
    main()
