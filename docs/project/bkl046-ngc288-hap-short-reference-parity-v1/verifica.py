"""Compare short exposure alignment, DQ and flux in HAP and archival FLC variants."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys

root,runtime,parent,pam_dir,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits
import numpy as np


def pinned(path,expected):
    with path.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=expected:
        raise ValueError(f"Changed evidence {path.name}")
    return path


def detector(s):
    return (s.shape,*[float(s.header[k]) for k in ("LTV1","LTV2","LTM1_1","LTM2_2")])


def frames(stack,path):
    h=stack.enter_context(fits.open(path,memmap=False))
    return {s.header["CCDCHIP"]:(s,h["DQ",s.ver]) for s in h if s.name=="SCI"},h[0].header


def pair(seq,x,y,r,pam,chip):
    old,alt=seq
    a,b=old[chip]
    c,d=alt[chip]
    if detector(a)!=detector(c) or a.header["BUNIT"]!="ELECTRONS" or c.header["BUNIT"]!="ELECTRONS":
        raise ValueError("Detector geometry changed")
    if not (r<=x<a.shape[1]-r and r<=y<a.shape[0]-r):
        return None
    sec=np.s_[y-r:y+r+1,x-r:x+r+1]
    off=[-int(a.header[k]) for k in ("LTV1","LTV2")]
    area=pam[y+off[1]-r:y+off[1]+r+1,x+off[0]-r:x+off[0]+r+1]
    if area.shape!=(2*r+1,2*r+1) or np.any(area<=0) or not np.all(np.isfinite(area)):
        raise ValueError("Invalid PAM coverage")
    first,firstdq,second,seconddq=(z.section[sec] for z in (a,b,c,d))
    return first,firstdq,second,seconddq,area


def photometry(stamps,rr,cfg):
    common=np.logical_and.reduce([np.isin(p[3],cfg["allowedDQ"])&np.isfinite(p[2]) for p in stamps])
    core=rr<=cfg["coreRadius"]
    aperture=rr<=cfg["apertureRadius"]
    support=aperture&common
    coverage=float(support.sum()/aperture.sum())
    if not common[core].all() or coverage<cfg["minimumCoverage"]:
        return dict(status="NOT_MEASURABLE_HAP",commonCoverage=coverage,coreClean=bool(common[core].all()),results=[])
    results=[]
    for lo,hi in cfg["skyAnnuli"]:
        sky=(rr>=lo)&(rr<=hi)&common
        if sky.sum()<cfg["minimumSkyPixels"]:
            results.append(dict(sky=[lo,hi],status="INSUFFICIENT_BACKGROUND"))
            continue
        v=[p[2]*p[4]/10 for p in stamps]
        rates=[float((a[support]-np.median(a[sky])).sum()) for a in v]
        if min(rates)<=0:
            results.append(dict(sky=[lo,hi],status="NONPOSITIVE",rates=rates))
            continue
        diff=200*(rates[1]-rates[0])/sum(rates)
        results.append(dict(sky=[lo,hi],status="MEASURED",rates=rates,repeatDifferencePct=diff,
                            withinFivePct=abs(diff)<=cfg["maximumRepeatDifferencePct"]))
    return dict(status="HAP_DIAGNOSTIC",commonCoverage=coverage,coreClean=True,results=results)


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    if (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Runtime changed")
    incoming=json.loads(pinned(root/"manifest-hap.json",cfg["manifest"]).read_bytes())
    products=json.loads(pinned(parent/"manifest-full.json",cfg["parentManifest"]).read_bytes())
    prior=json.loads(pinned(parent/"riscontro.json",cfg["parent"]).read_bytes())
    originals={x["root"]:x for x in products if x["seconds"]==10}
    pams={int(chip):fits.getdata(pinned(pam_dir/f"wfc{chip}_newpam.fits",sha)) for chip,sha in cfg["pam"].items()}
    cap=max(x[-1] for x in cfg["skyAnnuli"])
    rr=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    disk=rr<=cfg["coreRadius"]
    rdr={}
    log=[]
    results=[]
    with ExitStack() as stack:
        for obj in incoming:
            path=pinned(root/obj["file"],obj["sha256"])
            if path.stat().st_size!=obj["bytes"] or obj["bytes"]!=obj["listedBytes"]:
                raise ValueError("Product size differs")
            if path.suffix==".txt":
                text=path.read_text(encoding="utf-8")
                log.append(dict(file=obj["file"],drizCrExplicitlyOff="Step 'Driz_CR' was turned off" in text))
                continue
            chap,hap=frames(stack,path)
            name=hap["ROOTNAME"]
            source=originals[name]
            classic,header=frames(stack,pinned(parent/source["file"],source["fullSha256"]))
            if any(header[k]!=hap[k] for k in ("ROOTNAME","EXPTIME","PROPOSID","PCTECORR","CCDGAIN")):
                raise ValueError("Exposure identity differs")
            rdr[name]=(classic,chap)
        if set(rdr)!=set(originals) or len(log)!=2:
            raise ValueError("Incomplete counterpart set")
        for record in prior["controls"]:
            detail=[]
            stamps=[]
            for short in record["short"]:
                chip=short["chip"]
                x,y=short["peakXY"]
                stamp=pair(rdr[short["root"]],x,y,cap,pams[chip],chip)
                if stamp is None:
                    raise ValueError("Source outside matched detector support")
                a,b,c,d,_=stamp
                old_flag,new_flag=int(b[cap,cap]),int(d[cap,cap])
                if old_flag!=short["peakFlag"]:
                    raise ValueError("Original DQ peak differs")
                same=bool(np.array_equal(a[disk],c[disk]))
                detail.append(dict(root=short["root"],chip=chip,xy=[x,y],classicPeakDQ=old_flag,hapPeakDQ=new_flag,
                                   sameCoreScience=same,equalCoreFlags=bool(np.array_equal(b[disk],d[disk])),
                                   classicCore4096=int(((b&cfg["astrodRejectBit"]!=0)&disk).sum()),
                                   hapCore4096=int(((d&cfg["astrodRejectBit"]!=0)&disk).sum())))
                stamps.append(stamp)
            results.append(dict(gaiaDR3=record["gaiaDR3"],short=detail,photometry=photometry(stamps,rr,cfg)))
    if sum(len(x["short"]) for x in results)!=cfg["expectedPositions"]:
        raise ValueError("Historical trial roster differs")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),
                       results=results,hapLog=log,scientificClosures=0,nativeExecutions=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
