from hashlib import file_digest,sha256
import itertools
import json
from pathlib import Path
import re
import sys


def verified(path,pin):
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=pin:
            raise ValueError(f"Different content at {path}")
    return path


def section(text):
    match=re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]",text)
    if not match:
        raise ValueError("Malformed detector section")
    x0,x1,y0,y1=map(int,match.groups())
    if not (x0<=x1 and y0<=y1):
        raise ValueError("Reversed detector section")
    return slice(y0-1,y1),slice(x0-1,x1)


def main():
    directory,runtime,masters=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits

    master_pin="1e9e41fefc22b2d8888ade3072d6224e65fe853053a6224d1a6ee628059a3272"
    received=json.loads(verified(masters/"master-verificati.json",master_pin).read_bytes())
    raw=(directory/"ingressi.json").read_bytes()
    capture=json.loads(raw)
    if capture["masterReportSha256"]!=master_pin:
        raise ValueError("Different referred master inventory")

    def cleaned(hdu):
        data=hdu.data
        sy,sx=section(hdu.header["DATASEC"])
        result=np.empty(data[sy,sx].shape,dtype=float)
        used=np.zeros(result.shape,dtype=bool)
        for amp in ("A","B"):
            zy,zx=section(hdu.header["DATASEC"+amp])
            by,bx=section(hdu.header["BIASSEC"+amp])
            if (zy.start,zy.stop)!=(by.start,by.stop):
                raise ValueError("Overscan row coverage differs")
            target=(slice(zy.start-sy.start,zy.stop-sy.start),slice(zx.start-sx.start,zx.stop-sx.start))
            bias=np.median(data[by,slice(bx.start+5,bx.stop-5)],axis=1)
            result[target]=data[zy,zx]-bias[:,None]
            used[target]=True
        if not used.all() or not np.isfinite(result).all():
            raise ValueError("Incomplete RAW calibration active region")
        return result

    def feature(plane):
        q=4*plane[1:-1,1:-1]-plane[:-2,1:-1]-plane[2:,1:-1]-plane[1:-1,:-2]-plane[1:-1,2:]
        q=q.ravel()-np.median(q)
        cap=np.quantile(np.abs(q),.99)
        q=np.clip(q,-cap,cap)
        norm=np.linalg.norm(q)
        if norm<=0:
            raise ValueError("Cannot register a constant patch")
        return q/norm

    def align(source,target):
        ny,nx=target.shape
        my,mx=source.shape[0]-ny,source.shape[1]-nx
        if (mx,my)!=(8,8):
            raise ValueError("Unexpected reduced master shape")
        stamps=[(y,x) for x in (160,1400) for y in (320,1440,2600,3400)]
        truth=[feature(target[y:y+96,x:x+96]) for y,x in stamps]
        scores=[[] for _ in stamps]
        for fy,fx in itertools.product((False,True),repeat=2):
            current=source[::(-1 if fy else 1),::(-1 if fx else 1)]
            for dy,dx in itertools.product(range(my+1),range(mx+1)):
                for index,(v,(y,x)) in enumerate(zip(truth,stamps,strict=True)):
                    test=feature(current[y+dy:y+dy+96,x+dx:x+dx+96])
                    scores[index].append((float(v@test),dx,dy,fx,fy))
        top=[sorted(r,reverse=True)[:2] for r in scores]
        accepted=[i for i,r in enumerate(top) if r[0][0]>=.15 and r[0][0]-r[1][0]>=.04]
        locations={top[i][0][1:] for i in accepted}
        has_both_amplifiers=len({stamps[j][1] for j in accepted})==2
        qualified=len(locations)==1 and has_both_amplifiers
        placement=list(next(iter(locations))) if qualified else None
        return dict(qualified=qualified,rawPlacementDxDyFlipXFlipY=placement,
             acceptedStamps=len(accepted),stamps=[dict(x=x,y=y,passed=i in accepted,topTwo=top[i])
             for i,(y,x) in enumerate(stamps)])

    all_rows={}
    for product in received["assets"]:
        label=product["label"]
        input_assets=[r for r in capture["rawConstituents"] if r["master"]==label]
        length=10 if label.endswith("BIASFIL") else 2
        if len(input_assets)!=length or [r["historyToken"] for r in input_assets]!=capture["masters"][label]["selected"]:
            raise ValueError("Constituent selection differs")
        cumulative={}
        serial={}
        for item in input_assets:
            with fits.open(verified(directory/item["file"],item["sha256"]),memmap=False) as ff:
                for ccd in ("N5","N17"):
                    h=ff[ccd]
                    value=cleaned(h)
                    if ccd not in cumulative:
                        cumulative[ccd]=np.zeros_like(value)
                        serial[ccd]=h.header["DETECTOR"]
                    if serial[ccd]!=h.header["DETECTOR"]:
                        raise ValueError("Constituent detector serial differs")
                    cumulative[ccd]+=value/length
        by_ccd={}
        with fits.open(verified(masters/product["file"],product["sha256"]),memmap=False) as ff:
            for ccd in ("N5","N17"):
                h=ff[ccd]
                if serial[ccd]!=h.header["DETECTOR"]:
                    raise ValueError("Master detector serial differs")
                by_ccd[ccd]=align(cumulative[ccd],h.data)
        all_rows[label]=dict(constituents=length,detectors=by_ccd)
    report=dict(schema="BKL046_ORION_MASTER_RAW_REGISTRATION_V1",
                constituentReportSha256=sha256(raw).hexdigest(),masterReportSha256=master_pin,
                acceptance=dict(minimumPeak=.15,minimumMargin=.04,bothAmplifiers=True),
                results=all_rows,pixInsightStarted=False,scientificClosures=0)
    with (directory/"geometria.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    for label,row in all_rows.items():
        print(label,{ccd:(check["rawPlacementDxDyFlipXFlipY"],check["acceptedStamps"])
              for ccd,check in row["detectors"].items()})


if __name__=="__main__":
    main()

