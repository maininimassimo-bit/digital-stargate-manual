from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

REJECTED="e2c8cfc39b2d192dfb02e5782de2de6b5051a903df1b7712105345c4adc4a260"
CAPTURE="bb1da29d2c2b0bbf9c57721df25f8bbfc539b4215c381aecd367474b002867b5"


def pin(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Input changed: {path}")
    return raw


def freeze(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as file:
            file.write(raw)
    return sha256(raw).hexdigest()


def main():
    root,parent,deps,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import astropy
    import numpy as np
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Numerical runtime differs")
    previous=json.loads(pin(root/"riscontro-nuclei.json",REJECTED))
    source=json.loads(pin(parent/"acquisizione.json",CAPTURE))
    independent=json.loads(pin(parent/"riscontro-gaia.json","e875980faddb7a215bfa3b578ddae2b61f7dedfa2710934157397461b8ff3a99"))
    rejected={r["file"]:r for g in independent["groups"] for r in g.get("crossBandStates",{}).values() if r["state"]=="CORE_DQ"}
    positions={(p["chip"],p["x"],p["y"]):{r["file"] for r in p["evidence"]}
               for p in previous["hotPixels"] if len(p["visits"])>1}
    serial=[list(k) for k in sorted(positions)]
    protocol=freeze(root/"protocollo.json",dict(schema="BKL046_12333_HOT_PIXEL_FOOTPRINT_TRANSFER_V1",
        inputCapture=CAPTURE,rejectedCores=REJECTED,positions=serial,hotBit=16,
        method="Check exact detector location in every captured FLC on the same chip. Count coverage before interpreting absent flags.",
        scope="Coordinates fixed in a disjoint, later program 12698. Descriptive cross-campaign comparison, not a forward forecast."))
    exposures={}
    for group in source["records"]:
        for e in group["entries"]:
            if e["file"] in exposures:
                raise ValueError("Repeated FITS")
            exposures[e["file"]]=(group,e)
    if len(positions)!=3 or len(exposures)!=120 or len(rejected)!=48:
        raise ValueError("Cohort differs")
    cases=defaultdict(list)
    for leaf,(row,entry) in sorted(exposures.items()):
        with fits.open(BytesIO(pin(parent/"source"/leaf,entry["sha256"])),memmap=False) as image:
            primary=image[0].header
            if (primary["PROPOSID"],primary["FILTER"],primary["ROOTNAME"].lower())!=(12333,row["band"],leaf.removesuffix("_flc.fits")):
                raise ValueError("Unexpected FITS identity")
            chips={h.header["CCDCHIP"]:h for h in image if h.name=="SCI"}
            for position in sorted(positions):
                chip,x,y=position
                item=dict(file=leaf,visit=row["visit"],band=row["band"],state="NO_CHIP")
                cases[position].append(item)
                if chip not in chips:
                    continue
                h=chips[chip].header
                dx,dy=(float(h[k]) for k in ("LTV1","LTV2"))
                scale={"LTM1_1":1,"LTM2_2":1,"LTM1_2":0,"LTM2_1":0}
                if not dx.is_integer() or not dy.is_integer() or any(float(h.get(k,v))!=v for k,v in scale.items()):
                    raise ValueError("Unexpected footprint geometry")
                ix,iy=x+int(dx),y+int(dy)
                ny,nx=chips[chip].shape
                item["state"]="OUTSIDE_FOOTPRINT"
                if not 0<=ix<nx or not 0<=iy<ny:
                    continue
                if leaf in rejected:
                    peak_x,peak_y=rejected[leaf]["peakXY"]
                    item["insideRejectedCore"]=abs(ix-peak_x)<=3 and abs(iy-peak_y)<=3

                dq=image["DQ",h["EXTVER"]].data
                flag=int(dq[iy,ix])
                item.update(state="HOT" if flag&16 else "NO_HOT_BIT",dq=flag,timeMjd=float(primary["EXPSTART"]),
                            dark=primary.get("DRKCFILE",primary.get("DARKFILE")),badPixelReference=primary.get("BPIXTAB"))
    if set(rejected)&{leaf for rr in positions.values() for leaf in rr}:
        raise ValueError("The two campaigns overlap")
    results=[]
    for (chip,x,y),rows in sorted(cases.items()):
        counts=Counter(r["state"] for r in rows)
        available=[r for r in rows if "dq" in r]
        by_visit=defaultdict(set)
        for r in available:
            by_visit[r["visit"]].add(r["state"])
        results.append(dict(chip=chip,x=x,y=y,covered=len(available),coveredVisits=len(by_visit),
                            hot=counts["HOT"],differentStatesWithinVisit=sum(len(s)>1 for s in by_visit.values()),
                            hotVisits=sum("HOT" in s for s in by_visit.values()),
                            hotInsideRejectedCores=sum(r["state"]=="HOT" and r.get("insideRejectedCore",False) for r in rows),
                            distinctDarkReferences=len({r["dark"] for r in available}),
                            states=dict(counts),frames=rows))

    digest=freeze(out,dict(protocolSha256=protocol,summary=[{k:v for k,v in row.items() if k!="frames"} for row in results],
                           locations=results,scientificClosures=0,nativeExecutions=0))
    print(digest,json.dumps([{k:v for k,v in row.items() if k!="frames"} for row in results]))


if __name__=="__main__":
    main()


