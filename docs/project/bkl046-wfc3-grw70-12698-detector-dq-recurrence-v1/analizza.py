from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

REPORT="bc7f2939b8bf34bc184f18a658f40fd33579e64d61287f70d024faf07ad677bf"
CAPTURE="a0b9712f203f17a530238033c210775810a77d26c7a22e064cab9cd921a2f62c"
HOT=16
SATURATED=256|2048


def pinned(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Input changed: {path}")
    return raw


def freeze(path,obj):
    data=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as out:
            out.write(data)
    return sha256(data).hexdigest()


def main():
    root,parent,deps,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    report=json.loads(pinned(parent/"riscontro-gaia.json",REPORT))
    captured=json.loads(pinned(parent/"acquisizione.json",CAPTURE))
    files={r["file"]:r["sha256"] for a in captured["records"] for r in a["entries"]}
    spec=freeze(root/"protocollo.json",dict(schema="BKL046_GRW70_12698_HOT_PIXEL_RECURRENCE_V1",
        report=REPORT,capture=CAPTURE,axis="FILTER_COLOR/2",hotPixelBit=HOT,saturationBits=[256,2048],
        measurement="Re-read the exact 7 by 7 pixel cores used by the cross-band center code.",
        coordinates="Chip, zero-based detector coordinates, using the signed LTV transform and no resampling.",
        scope="Coordinate recurrence is conditional on cores rejected for DQ. No repair, mask relaxation, or inference about the origin of detector defects."))
    seen=set()
    frames=[]
    support=defaultdict(list)
    for group in report["groups"]:
        chip=group["chip"]
        for band,r in sorted(group.get("crossBandStates",{}).items()):
            if r["state"]!="CORE_DQ":
                continue
            leaf=r["file"]
            if leaf in seen:
                raise ValueError("Repeated exposure")
            seen.add(leaf)
            with fits.open(BytesIO(pinned(parent/"source"/leaf,files[leaf])),memmap=False) as hd:
                primary=hd[0].header
                if (primary["PROPOSID"],primary["FILTER"])!=(12698,band) or leaf[:6]!=group["visit"]:
                    raise ValueError("Unexpected exposure identity")
                sci,=[h for h in hd if h.name=="SCI" and h.header["CCDCHIP"]==chip]
                h=sci.header
                q=hd["DQ",h["EXTVER"]].data
                shifts=[float(h[k]) for k in ("LTV1","LTV2")]
                scale={"LTM1_1":1,"LTM2_2":1,"LTM1_2":0,"LTM2_1":0}
                if any(not v.is_integer() for v in shifts) or any(float(h.get(k,v))!=v for k,v in scale.items()):
                    raise ValueError("Unexpected detector transform")
                dx,dy=map(int,shifts)
                x,y=r["peakXY"]
                core=q[y-3:y+4,x-3:x+4]
                if core.shape!=(7,7) or int(np.count_nonzero(core))!=r["coreDqPixels"] or int(np.bitwise_or.reduce(core.ravel()))!=r["coreDqOr"]:
                    raise ValueError("Archived DQ core did not replay")
                affected=[]
                for j,i in zip(*np.nonzero(core),strict=True):
                    value=int(core[j,i])
                    position=(chip,x+int(i)-3-dx,y+int(j)-3-dy)
                    affected.append(dict(x=position[1],y=position[2],dq=value))
                    if value&HOT:
                        support[position].append(dict(visit=group["visit"],file=leaf,band=band,dither=group["dither"]))
            frames.append(dict(visit=group["visit"],file=leaf,band=band,chip=chip,peakXY=[x-dx,y-dy],affected=affected))
    if len(frames)!=41:
        raise ValueError("Historical core-rejection cohort differs")
    pixels=[dict(chip=c,x=x,y=y,frames=len(rr),visits=sorted({r["visit"] for r in rr}),
                 bands=sorted({r["band"] for r in rr}),evidence=rr)
            for (c,x,y),rr in sorted(support.items())]
    repeat=[r for r in pixels if len(r["visits"])>1]
    summary=dict(frames=len(frames),differentHotPixels=len(pixels),
                 occurrences=sum(r["frames"] for r in pixels),repeatAcrossVisits=len(repeat),
                 repeatedChipCounts=dict(Counter(str(r["chip"]) for r in repeat)),
                 affectedFramesRepeatedAcrossVisits=len({item["file"] for r in repeat for item in r["evidence"]}),
                 maxDistinctVisits=max(map(lambda r:len(r["visits"]),pixels)),
                 hotAcrossBands=sum(len(r["bands"])>1 for r in pixels),
                 saturatedFrames=sum(any(a["dq"]&SATURATED for a in r["affected"]) for r in frames))
    pin=freeze(out,dict(protocolSha256=spec,summary=summary,frames=frames,hotPixels=pixels,
                           scientificClosures=0,nativeExecutions=0))
    print(pin,json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()

