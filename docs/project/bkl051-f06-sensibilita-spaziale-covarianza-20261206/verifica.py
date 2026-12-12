"""Spatial support sensitivity for the archived September F06 flat and dark covariance."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path, PureWindowsPath
import sys

KEYS=("0,1","0,2","1,0")
GRIDS=(4,8)
PINS={
    "prior":"5dc06829061ec3e1040638bd6c9827b02b9d7890a77087bc50b027ecd418e9e1",
    "flatCode":"15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754",
    "flatIndex":"80d218df02c905bb1bcdea41118c1d153b251f913cdca9d8d163746f43f1b2e0",
    "darkCode":"00307d090fbab4e3e1c5a78fcf3df1281b5a1ee93aaffbfb8da04d775a234206",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def program(path,name):
    scope={"__name__":"fixed_source","__file__":str(path)}
    exec(compile(pinned(path,name),str(path),"exec"),scope)
    return scope


def measure(np,a,b,q):
    z=a.astype(np.float64)-q*b
    z-=float(z.mean())
    h,w=z.shape
    z-=z.mean(axis=1)[:,None]+z.mean(axis=0)
    var=float(np.mean(z**2))
    results={}
    for key in KEYS:
        dy,dx=map(int,key.split(","))
        prediction=(-1/(h-1) if dy else 1)*(-1/(w-1) if dx else 1)
        correction=prediction*var
        full=float(np.mean(z[:h-dy,:w-dx]*z[dy:,dx:]))-correction
        by_grid={}
        for size in GRIDS:
            sums=[]; counts=[]
            edges_y=[i*h//size for i in range(size+1)]
            edges_x=[i*w//size for i in range(size+1)]
            for y0,y1 in zip(edges_y,edges_y[1:]):
                for x0,x1 in zip(edges_x,edges_x[1:]):
                    a0=z[y0:y1-dy,x0:x1-dx]
                    b0=z[y0+dy:y1,x0+dx:x1]
                    sums.append(float(np.sum(a0*b0)))
                    counts.append(a0.size)
            sums,counts=np.asarray(sums),np.asarray(counts)
            by_grid[size]={"tile":sums/counts-correction,
                           "leaveOne":(sum(sums)-sums)/(sum(counts)-counts)-correction,
                           "pairFraction":float(sum(counts)/((h-dy)*(w-dx)))}
        results[key]={"full":full,"grid":by_grid}
    return results


def interval(np,y):
    return [float(np.min(y)),float(np.max(y))]


def signs(domains):
    return {"positive":int((domains>0).sum()),"negative":int((domains<0).sum()),
            "zero":int((domains==0).sum()),"total":domains.size}


def compare_case(np,flat,darks,q,assignments,prior):
    d_out={}
    scale=(1+q*q)/2
    for lag,x in flat.items():
        history=prior["byLag"][lag]
        if not np.isclose(x["full"],history["flatCovarianceADU2"],rtol=1e-10,atol=1e-8):
            raise ValueError("Frozen full-frame flat covariance does not reproduce")
        d_full=[scale*(darks[a][lag]["full"]+darks[b][lag]["full"])/2 for a,b in assignments]
        if not np.allclose(interval(np,d_full),history["projectedDarkMinMaxADU2"],rtol=1e-10,atol=1e-8):
            raise ValueError("Frozen full-frame dark envelope does not reproduce")
        modes={}
        for grid,g in x["grid"].items():
            options={}
            for mode in ("tile","leaveOne"):
                d=np.stack([scale*(darks[a][lag]["grid"][grid][mode]+darks[b][lag]["grid"][grid][mode])/2
                            for a,b in assignments])
                corrected=g[mode][None,:]-d
                options[mode]={"flatRangeADU2":interval(np,g[mode]),"darkRangeADU2":interval(np,d),
                               "correctedRangeADU2":interval(np,corrected),"correctedSigns":signs(corrected),
                               "correctedMinByTileADU2":corrected.min(axis=0).tolist(),
                               "correctedMaxByTileADU2":corrected.max(axis=0).tolist()}
            modes[grid]={"retainedPixelPairFraction":g["pairFraction"],**options}
        d_out[lag]={"originalFullFrameReproduced":True,"grid":modes}
    return d_out


def run(root,runtime):
    prior=json.loads(pinned(root/"BKL051-F06-dark-flat-correlazioni-locali-20261206/riscontro.json","prior"))
    index=json.loads(pinned(root/"BKL051-F06-rumore-componenti-assi-20261206/riscontro.json","flatIndex"))
    f=program(root/"BKL051-F06-deriva-flat-M51-20261204/verifica.py","flatCode")
    d=program(root/"BKL051-F06-dark-abbinati-settembre-M51-20261204/verifica.py","darkCode")
    material=json.loads(f["pinned"](f["MATERIAL"]/"material.json",f["MATERIAL_SHA"]))
    contract=f["bound_json"](material["calibrationContract"])
    infos={r["inputRef"]:r for r in contract["snapshot"]["rows"]}
    raw=d["pinned"](d["INVENTORY"],"inventory")
    rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
    candidates=[r for r in rows if all(r["keywords"].get(k)==[val] for k,val in d["CAMERA"].items())]
    assert len(candidates)==20 and len(prior["filters"])==4
    prefix=PureWindowsPath("K:/DigitalStarGate/BKL051/work")
    flat_seen={}
    dark_seen=set()

    def flat_pixels(ref):
        info=infos[ref]
        assert ref not in flat_seen and info["sha256"]==index["flatFileSha256"][ref]
        relative=PureWindowsPath(info["path"]).relative_to(prefix)
        assert ".." not in relative.parts
        flat_seen[ref]=info["sha256"]
        return f["pixels"](np,info,dict(info,path=root.joinpath(*relative.parts)))

    sys.path.insert(0,str(runtime))
    import numpy as np
    pairs=list(combinations(range(5),2))
    assignments=[(a,b) for a,b in combinations(pairs,2) if len(set(a+b))==4]
    by_filter=[]
    for group in prior["filters"]:
        exposure=group["exposureSeconds"]
        selected=sorted((r for r in candidates if r["keywords"]["EXPTIME"]==[exposure]),
                        key=lambda r:r["keywords"]["DATE-OBS"][0])
        assert len(selected)==5 and all(r["keywords"]["DATE-OBS"][0][:10]=="2026-09-16" for r in selected)
        frames=[]
        for row,digest in zip(selected,group["darkFiles"],strict=True):
            image,found=d["decode"](row,np)
            assert found==digest and found not in dark_seen
            dark_seen.add(found)
            frames.append(image)
        dark={p:measure(np,frames[p[0]],frames[p[1]],1) for p in pairs}
        cases=[]
        for old in group["flatComparisons"]:
            r0,r1=old["flatInputRefs"]
            a,b=flat_pixels(r0),flat_pixels(r1)
            q=float(a.sum(dtype=np.uint64)/b.sum(dtype=np.uint64))
            assert q==old["q"]
            case=compare_case(np,measure(np,a,b,q),dark,q,assignments,old)
            cases.append({"sourceRefs":[r0,r1],"lag":case})
        by_filter.append({"filter":group["filter"],"exposureSeconds":exposure,"cases":cases})
    assert len(flat_seen)==16 and len(dark_seen)==20
    return {"schema":"BKL051_F06_SEPTEMBER_SPATIAL_SUPPORT_COVARIANCE_V1","inputs":PINS,
            "gridSides":GRIDS,"scope":"Tile-interior lag products, fixed full-frame row/column projection and IID correction.",
            "dropTilesDoesNotRefitProjection":True,"tilesAreNotIndependentReplicates":True,
            "darkAssignmentsPerFilter":len(assignments),"darkFrames":len(dark_seen),"flatFrames":len(flat_seen),
            "flatSha256":flat_seen,"darkSha256":sorted(dark_seen),"filters":by_filter,
            "scientificClosure":False,"physicalGainQualified":False,"admissionRequested":False}


if __name__=="__main__":
    root,runtime,out=map(Path,sys.argv[1:])
    report=run(root,runtime)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")
