from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

raw_dir, flt_dir, cohort_path, out, packages=map(Path,sys.argv[1:])
sys.path.insert(0,str(packages))
import numpy as np
from astropy.io import fits

def pinned_json(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name} pin mismatch")
    return json.loads(raw)

cohort=pinned_json(cohort_path,"3d52eaa8c6de6eee8c53fea4088b249ca2e5eb3b089441fe0df16e50573ecd0a")
flt={r["root"]:r for r in pinned_json(flt_dir/"fits-manifest.json",
      "6ae76c59202eb6993b78bbd94444a63172d8b8f9ce00996e45f7e3cf1b626ae5")}
raw={r["root"]:r for r in json.loads((raw_dir/"raw-manifest.json").read_bytes())}
roots=("j6ko02hlq","j6ko02hmq","j6ko02huq","j6ko02hvq")
if set(raw)!=set(flt) or set(raw)!=set(roots):
    raise ValueError("Different exposure IDs")

def read(path,row,root,kind):
    with path.open("rb") as source:
        if file_digest(source,"sha256").hexdigest()!=row["sha256"]:
            raise ValueError(f"{path.name} digest mismatch")
    with fits.open(path,memmap=False) as ff:
        primary=ff[0].header
        sci=ff["SCI",1]
        h=sci.header
        if primary["ROOTNAME"].lower()!=root or primary["PROPOSID"]!=9560 or primary["CCDGAIN"]!=2 or int(h["CCDCHIP"])!=1:
            raise ValueError(f"{path.name} binding")
        if h["BUNIT"]!=("COUNTS" if kind=="raw" else "ELECTRONS"):
            raise ValueError(f"{path.name} units")
        data=sci.data.astype(np.float64)
        dq=ff["DQ",1].data.astype(np.uint16) if kind=="flt" else None
        return data,dq,(primary["EXPSTART"],primary["EXPTIME"],h["LTV1"],h["LTV2"],h["LTM1_1"],h["LTM2_2"])

arrays={}
data_report={}
for root in roots:
    r,_,rr=read(raw_dir/raw[root]["file"],raw[root],root,"raw")
    f,d,fr=read(flt_dir/flt[root]["file"],flt[root],root,"flt")
    if rr!=fr or r.shape!=f.shape or not np.isfinite(r).all() or r.min()<0 or r.max()>65535:
        raise ValueError(f"{root} detector coordinates or raw range mismatch")
    # Use common good pixels over the entire high-signal field with a shifted negative control.
    y,x=np.nonzero((d[1:-1,1:-1]==0)&(f[1:-1,1:-1]>=2000))
    y,x=y+1,x+1
    corr=lambda dy,dx: float(np.corrcoef(r[y+dy,x+dx],f[y,x])[0,1])
    zero=corr(0,0)
    shifted=max(corr(dy,dx) for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)))
    if zero<.995 or zero-shifted<.03:
        raise ValueError(f"{root} no unique RAW/FLT pixel correspondence")
    arrays[root]=(r,f,d)
    data_report[root]={"rawMaxDn":int(r.max()),"rawAt65535":int(np.count_nonzero(r==65535)),
                       "rawAtOrAbove64000":int(np.count_nonzero(r>=64000)),
                       "goodBrightPixelPairs":len(y),"correlationSamePixel":zero,
                       "bestCorrelationOnePixelAway":shifted,"shape":list(r.shape)}

selected=[s for s in cohort["sources"] if s["status"]=="REPEATED_COLUMN_PLATEAU_CANDIDATE"]
if len(selected)!=7:
    raise ValueError("Frozen cohort count")
rows=[]
for source in selected:
    b=np.array(source["referencePixel"])
    result={}
    for root in roots:
        motion=cohort["registration"][root]
        x,y=np.rint(b+np.asarray(motion["translationPx"] if motion else (0,0))).astype(int)
        r,f,d=arrays[root]
        rw=r[y-16:y+17,x-4:x+5]
        fw=f[y-16:y+17,x-4:x+5]
        dw=d[y-16:y+17,x-4:x+5]
        core=np.s_[13:20,1:8]
        candidate=(fw>=80000)&(dw==0)
        pairs=np.argwhere(candidate[:-1]&candidate[1:])
        linked=[(int(u),int(v)) for u,v in pairs if 13<=u<=18 and 2<=v<=6]
        peak=int(rw[core].max())
        trailed=[(int(rw[u,v]),int(rw[u+1,v])) for u,v in linked]
        result[root]={"rawCorePeakDn":peak,
                      "rawValuesAtAdjacentFltPlateauPixels":trailed,
                      "rawLocalMedianDn":float(np.median(np.r_[rw[:,0],rw[:,-1]]))}
    valid=all(any(min(ab)>=35000 and max(ab)<64000 for ab in result[root]["rawValuesAtAdjacentFltPlateauPixels"])
              for root in roots[2:])
    rows.append({"referencePixel":source["referencePixel"],"adjacentRawHighSignalInBothLongs":valid,"records":result})
report={"rawManifestSha256":sha256((raw_dir/"raw-manifest.json").read_bytes()).hexdigest(),
        "frames":data_report,"candidates":rows,"candidateCount":len(rows),
        "repeatedRawColumnPairs":sum(r["adjacentRawHighSignalInBothLongs"] for r in rows),
        "scientificClosures":0,
        "scope":"Native RAW/FLT detector-coordinate binding. ADC code ceiling tested; RAW/FLT plateaux do not establish a validated full-well calibration map."}
(out/"raw-crosscheck.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"repeat":report["repeatedRawColumnPairs"],"data":data_report}))