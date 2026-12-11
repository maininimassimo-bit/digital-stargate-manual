"""Measure detector flag geometry and short-exposure support with pinned FITS ranges."""
import ast
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import io
import json
import math
from pathlib import Path
import sys
from urllib.request import Request,urlopen
import warnings

root,runtime,prior,reader,out=map(Path,sys.argv[1:6])
mode=sys.argv[6]
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np


def pinned(path,digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Changed {path.name}")
    return raw


@contextmanager
def open_frame(record,klass,expected,cfg):
    src=dict(root=record["root"],archiveUrl=record["url"],objectEtag=record["etag"],dataBytes=record["fileBytes"])
    view=klass(root/"ranges",src,cfg["blockBytes"],expected,mode=="acquire")
    raw=view.read(65536)
    if hashlib.sha256(raw).hexdigest()!=record["prefixSha256"]:
        raise ValueError("FITS prefix changed")
    view.seek(0)
    with fits.open(view,memmap=False,lazy_load_hdus=False) as h, warnings.catch_warnings():
        warnings.simplefilter("ignore",FITSFixedWarning)
        p=h[0].header
        if p["ROOTNAME"]!=record["root"] or p["EXPTIME"]!=record["seconds"] or p["PROPOSID"]!=10775:
            raise ValueError("FLC ID changed")
        chips={x.header["CCDCHIP"]:(x,h["DQ",x.ver],WCS(x.header,h).celestial) for x in h if x.name=="SCI"}
        if set(chips)!={1,2}:
            raise ValueError("Both chips required")
        yield chips,view.used


def components(dq):
    pixels={tuple(i) for i in np.argwhere((dq&256)!=0).tolist()}
    while pixels:
        start=min(pixels)
        pixels.remove(start)
        seen=[start]
        for y,x in seen:
            for p in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if p in pixels:
                    pixels.remove(p)
                    seen.append(p)
        arr=np.array(seen,dtype=int)
        yield arr[:,0],arr[:,1]


def short_support(chips,sky,cfg):
    candidates=[]
    for chip,(sci,dq,wcs) in chips.items():
        x,y=(float(a) for a in wcs.world_to_pixel(sky))
        if not np.isfinite([x,y]).all():
            continue
        qx,qy=round(x),round(y)
        height,width=sci.shape
        if 0<=qx<width and 0<=qy<height:
            candidates.append((chip,sci,dq,x,y,qx,qy))
    if len(candidates)!=1:
        return dict(status="OUTSIDE_OR_AMBIGUOUS_SHORT_CHIP")
    chip,sci,dq,x,y,qx,qy=candidates[0]
    search=cfg["shortPeakSearchRadiusPx"]
    radius=max(cfg["shortSupportRadiiPx"])
    cap=radius+search
    h,w=sci.shape
    if not (cap<=qx<w-cap and cap<=qy<h-cap):
        return dict(status="SHORT_EDGE")
    sec=np.s_[qy-cap:qy+cap+1,qx-cap:qx+cap+1]
    signal=sci.section[sec]
    q=dq.section[sec]
    c=np.arange(-cap,cap+1)
    yy,xx=np.meshgrid(c,c,indexing="ij")
    finite=np.isfinite(signal)
    search_mask=(xx*xx+yy*yy<=search*search)&finite
    if not search_mask.any():
        return dict(status="SHORT_PEAK_MISSING")
    iy,ix=np.unravel_index(np.argmax(np.where(search_mask,signal,-np.inf)),signal.shape)
    u,v=qx+int(xx[iy,ix]),qy+int(yy[iy,ix])
    offset=math.hypot(x-u,y-v)
    if offset>cfg["maximumShortPeakOffsetPx"]:
        return dict(status="SHORT_PEAK_TOO_FAR",shortChip=chip,shortXY=[u,v],offsetPx=offset)
    good=np.isin(q,cfg["acceptableCleanFlags"])&finite
    support={}
    for rad in cfg["shortSupportRadiiPx"]:
        where=(xx-xx[iy,ix])**2+(yy-yy[iy,ix])**2<=rad*rad
        support[str(rad)]=dict(total=int(where.sum()),clean=int((good&where).sum()),
                              fullWell=int((where&((q&256)!=0)).sum()),adc=int((where&((q&2048)!=0)).sum()))
    clean_core=support[str(min(cfg["shortSupportRadiiPx"]))]
    return dict(status="SHORT_CORE_CLEAN" if clean_core["clean"]==clean_core["total"] else "SHORT_CORE_FLAGGED",
                shortChip=chip,shortXY=[u,v],offsetPx=offset,support=support)


def analyze(target,records,klass,expected,cfg):
    frames=sorted(records,key=lambda r:(r["seconds"],r["startMjd"],r["root"]))
    short=frames[0]
    rows=[]
    used={}
    with open_frame(short,klass,expected,cfg) as (sframe,spins):
        for frame in frames[1:]:
            with open_frame(frame,klass,expected,cfg) as (chips,pins):
                for chip,(sci,quality,wcs) in sorted(chips.items()):
                    dq=quality.data
                    for y,x in components(dq):
                        span=int(y.max()-y.min()+1)
                        if span<cfg["minimumVerticalSpanPixels"]:
                            continue
                        flags=dq[y,x]
                        center=[float(np.median(x)),float(np.median(y))]
                        case=dict(long=frame["root"],longChip=chip,componentCenter=center,pixels=len(flags),
                                  verticalSpan=span,flags={str(k):int(v) for k,v in sorted(Counter(flags.tolist()).items())})
                        if not np.isin(flags,cfg["acceptableLongTrailFlags"]).all():
                            case["status"]="LONG_TRAIL_MIXED_FLAGS"
                        else:
                            sky=wcs.pixel_to_world(*center)
                            case.update(short_support(sframe,sky,cfg))
                        rows.append(case)
                used.update(pins)
            print(target,frame["root"],"observed",flush=True)
        used.update(spins)
    possible=[r for r in rows if r["status"]=="SHORT_CORE_CLEAN"]
    recurrent=[]
    for i,a in enumerate(possible):
        for b in possible[i+1:]:
            if a["long"]!=b["long"] and a["shortChip"]==b["shortChip"]:
                sep=math.dist(a["shortXY"],b["shortXY"])
                if sep<=cfg["maxCoincidencePixels"]:
                    recurrent.append(dict(longFrames=[a["long"],b["long"]],shortChip=a["shortChip"],
                                          shortPositions=[a["shortXY"],b["shortXY"]],offsetPx=sep))
    return dict(target=target,short=short["root"],longFrames=[r["root"] for r in frames[1:]],
                categoryCounts=dict(Counter(r["status"] for r in rows)),recurrentShortProjections=recurrent,rows=rows),used


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    records=json.loads(pinned(prior/"manifest.json",cfg["manifestSha256"]))
    if len(records)!=cfg["expectedFrames"] or mode not in ("acquire","replay") or (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("No exact cohort or runtime")
    node=next(n for n in ast.parse(pinned(reader,cfg["rangeReaderSha256"])).body if isinstance(n,ast.ClassDef) and n.name=="FitsRanges")
    env=dict(io=io,hashlib=hashlib,Request=Request,urlopen=urlopen)
    exec(compile(ast.Module(body=[node],type_ignores=[]),"pinned_fits_range_reader.py","exec"),env)
    grouped=defaultdict(list)
    for r in records:
        grouped[r["target"]].append(r)
    if sorted(len(g) for g in grouped.values())!=[5,5]:
        raise ValueError("Field roster differs")
    manifest=root/"range-sha256.json"
    if mode=="acquire":
        (root/"ranges").mkdir(exist_ok=True)
    expected={} if mode=="acquire" else json.loads(manifest.read_bytes())
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(analyze,k,grouped[k],env["FitsRanges"],expected,cfg) for k in sorted(grouped)]
        values=[j.result() for j in jobs]
    used={key:sha for _,pins in values for key,sha in pins.items()}
    if mode=="acquire":
        with manifest.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(used,f,indent=2,sort_keys=True)
            f.write("\n")
    elif used!=expected:
        raise ValueError("Replay ranges changed")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),
                       rangeManifestSha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
                       fields=[r for r,_ in values],nativeExecutions=0,scientificClosures=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
