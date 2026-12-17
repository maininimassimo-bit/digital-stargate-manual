from contextlib import ExitStack
from hashlib import file_digest, sha256
from pathlib import Path
import json
import sys

sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
import astropy
from astropy.io import fits
import numpy as np

base=Path(__file__).resolve().parent
roots=("j9l9abyoq","j9l9ada9q")


def require(ok,info):
    if not ok:
        raise ValueError(info)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def detectors(h,root,mode):
    p=h[0].header
    require(p["ROOTNAME"].lower()==root and p["EXPTIME"]==10 and p["CCDGAIN"]==2
            and "F606W" in (p["FILTER1"],p["FILTER2"]),root)
    require(p["PCTECORR"]==mode,(root,p["PCTECORR"],mode))
    result={}
    for s in (ext for ext in h if ext.name=="SCI"):
        require(s.shape==(2048,4096) and s.header["BUNIT"].upper()=="ELECTRONS",root)
        require(all(s.header[k]==0 for k in ("LTV1","LTV2")) and
                all(s.header[k]==1 for k in ("LTM1_1","LTM2_2")),root)
        chip=s.header["CCDCHIP"]
        result[chip]=(s,h["ERR",s.ver],h["DQ",s.ver])
    require(set(result)=={1,2},root)
    return result


def array_delta(a,b):
    aa=a.data
    bb=b.data
    same=(aa==bb)|(np.isnan(aa)&np.isnan(bb))
    finite=np.isfinite(aa)&np.isfinite(bb)
    delta=np.subtract(aa,bb,dtype=np.float64,where=finite,out=np.zeros(aa.shape))
    return dict(equal=int(same.sum()),pixels=aa.size,
                finiteMismatch=int((finite&~same).sum()),nonFiniteMismatch=int((~finite&~same).sum()),
                maxAbsFinite=float(np.max(np.abs(delta))))


def dq_delta(a,b):
    aa=np.asarray(a.data,dtype=np.uint16)
    bb=np.asarray(b.data,dtype=np.uint16)
    diff=aa^bb
    return dict(pixels=int(diff.size),changed=int(np.count_nonzero(diff)),
                exclusively4096=int(np.count_nonzero(diff==4096)),
                otherBitsChanged=int(np.count_nonzero(diff&np.uint16(0xefff))))


def read_stamp(exts, area, coords, cap, cfg):
    sx,sy=coords
    s,e,dq=exts
    if not (cap<=sx<s.shape[1]-cap and cap<=sy<s.shape[0]-cap):
        return None
    sl=np.s_[sy-cap:sy+cap+1,sx-cap:sx+cap+1]
    v,err,q=(x.section[sl] for x in (s,e,dq))
    area=area[sl]
    require(area.shape==q.shape and np.isfinite(area).all() and np.all(area>0),coords)
    require(q[cap,cap]==0,coords)
    yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
    search=(xx*xx+yy*yy<=cfg["maxPeakDistance"]**2)&np.isfinite(v)
    require(search.any(),coords)
    peak_y,peak_x=np.unravel_index(np.argmax(np.where(search,v,-np.inf)),v.shape)
    displacement=[int(peak_x-cap),int(peak_y-cap)]
    good=np.isin(q,cfg["allowedDQ"])&np.isfinite(v)&np.isfinite(err)&(err>0)
    return dict(v=v.astype(float)*area/10, e=err.astype(float)*area/10, valid=good,
                peakOffsetXY=displacement)


def photometry(stamps, rr, cfg):
    good=stamps[0]["valid"]&stamps[1]["valid"]
    core=rr<=cfg["coreRadius"]
    complete=bool(good[core].all())
    result=[]
    for low,high in cfg["skyAnnuli"]:
        sky=good&(rr>=low)&(rr<=high)
        for radius in cfg["apertures"]:
            nominal=rr<=radius
            measure=nominal&good
            count=int(measure.sum())
            ratio=count/int(nominal.sum())
            item=dict(sky=[low,high],radius=radius,commonSupport=ratio,coreComplete=complete,
                      usedPixels=count,skyPixels=int(sky.sum()))
            if not complete or ratio<cfg["minimumSupport"] or sky.sum()<cfg["minimumSky"]:
                result.append(dict(item,status="INSUFFICIENT_SUPPORT"))
                continue
            background=[float(np.median(t["v"][sky])) for t in stamps]
            net=[float((t["v"][measure]-b).sum()) for t,b in zip(stamps,background,strict=True)]
            if min(net)<=0:
                result.append(dict(item,status="NONPOSITIVE_SIGNAL",netElectronsPerSecond=net))
                continue
            pct=200*(net[1]-net[0])/sum(net)
            result.append(dict(item,status="MEASURED",netElectronsPerSecond=net,skyElectronsPerSecond=background,
                               symmetricDifferencePct=pct,withinFivePct=abs(pct)<=cfg["maxDifferencePct"]))
    return result


def main():
    protocol=(base/"protocollo.json").read_bytes()
    cfg=json.loads(protocol)
    require((astropy.__version__,np.__version__)==("7.2.0","2.3.5"),"Runtime differs")
    for name,digest in cfg["files"].items():
        require(sha(base/name)==digest,name)
    positions=json.loads((base/"posizioni.json").read_bytes())["samples"]
    samples={}
    for row in positions:
        by_root=samples.setdefault(row["gaiaDR3"],{})
        require(row["root"] not in by_root,row)
        by_root[row["root"]]=row
    require(len(samples)==12 and all(set(v)==set(roots) for v in samples.values()),"Roster differs")
    pam={chip:fits.getdata(base/f"wfc{chip}_newpam.fits") for chip in (1,2)}
    cap=max(v[1] for v in cfg["skyAnnuli"])
    rr=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    arrays,results={},[]
    with ExitStack() as st:
        new={}
        for root in roots:
            archive=st.enter_context(fits.open(base/f"inputs/{root}-mast.fits",memmap=False))
            flt=st.enter_context(fits.open(base/f"inputs/{root}.fits",memmap=False))
            old=detectors(archive,root,"PERFORM")
            new[root]=detectors(flt,root,"OMIT")
            arrays[root]={str(chip):dict(SCI=array_delta(new[root][chip][0],old[chip][0]),
                                         ERR=array_delta(new[root][chip][1],old[chip][1]),
                                         DQ=dq_delta(new[root][chip][2],old[chip][2])) for chip in (1,2)}
        for oid, per_root in sorted(samples.items()):
            stamps=[]
            for root in roots:
                s=per_root[root]
                chip=s["chip"]
                stamps.append(read_stamp(new[root][chip],pam[chip],s["flcXY"],cap,cfg))
            if any(s is None for s in stamps):
                results.append(dict(gaiaDR3=oid,status="EDGE",comparisons=[]))
            else:
                results.append(dict(gaiaDR3=oid,status="COMPARED",
                                    localPeakOffsets=[s["peakOffsetXY"] for s in stamps],
                                    comparisons=photometry(stamps,rr,cfg)))
    summary=[]
    for rad in cfg["apertures"]:
        per_obj=[[c for c in r["comparisons"] if c["radius"]==rad] for r in results]
        measured=[x for x in per_obj if len(x)==len(cfg["skyAnnuli"]) and
                  all(c["status"]=="MEASURED" for c in x)]
        summary.append(dict(radius=rad,measuredBothBackgrounds=len(measured),
                            withinFivePctBoth=sum(all(c["withinFivePct"] for c in x) for x in measured),
                            maximumAbsolutePct=max((abs(c["symmetricDifferencePct"]) for x in measured for c in x),
                                                   default=None)))
    report=dict(protocolSha256=sha256(protocol).hexdigest(),roots=roots,arrayReadback=arrays,
                comparisons=results,summary=summary,noCTE=True,
                absoluteFluxQualified=False,saturationRecoveryQualified=False)
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
