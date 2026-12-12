"""Measure geometric Square support after censoring invalid native M42 samples."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

ROOT=Path(__file__).parent.parent
DATA=ROOT/"BKL046-CFA-M42-originali-controllo-20261204"
GEOMETRY=ROOT/"BKL046-CFA-M42-Square-supporto-locale-20261205"
PINS={
    "acquisizione.json":"64a6940383b2b337ac5f21b5c67cce9f67211304f1850f4e334cd8b8a7363568",
    "riscontro-gaia-dr3-avanzato.json":"98b46ea6fd386c24cb28933e5433b0f16989c167185407865b8804e45de052d3",
    "geometry-code":"e69130e5706b3d5aa266feab3e966cbea492cc0ed22ba90939be4ea7ca796df0",
    "geometry-result":"d01aa90de80c9b565f780b53aeb85db92eb7fee8bc1695790708b504fc6ea2eb",
    "decoder":"fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def axis(np, samples, offsets, width):
    coord=samples[:,None]+offsets[None,:]
    index=np.floor(coord).astype(np.int64)[...,None]+np.arange(-1,3)
    weights=np.maximum(0,np.minimum(coord[...,None]+.25,index+width/2)-
                       np.maximum(coord[...,None]-.25,index-width/2))
    return index,weights


def footprint(np, coords, raw, phase_black, white, width):
    v=np.arange(-7,8,2,dtype=float)*.25
    x,y=np.meshgrid(v,v)
    ix,wx=axis(np,coords[:,0],x.ravel(),width)
    iy,wy=axis(np,coords[:,1],y.ravel(),width)
    h,w=raw.shape
    x,y=ix[...,None],iy[...,None,:]
    weight=wx[...,None]*wy[...,None,:]
    inside=(x>=0)&(x<w)&(y>=0)&(y<h)
    bad_geometry=(weight>0)&~inside
    data=raw[np.clip(y,0,h-1),np.clip(x,0,w-1)]
    black=phase_black[y%2,x%2]
    black_mask=(data<=black)&inside
    white_mask=(data>=white-16)&inside
    valid=inside & ~black_mask & ~white_mask
    colors=(x+y)%2
    channels=(colors==0)&(y%2==0),colors==1,(colors==0)&(y%2==1)
    full=np.stack([np.where(mask,weight,0).sum(axis=(-1,-2)) for mask in channels],axis=1)
    masked=np.stack([np.where(mask & valid,weight,0).sum(axis=(-1,-2)) for mask in channels],axis=1)
    rejects=[int((mask & (weight>0)).sum()) for mask in (bad_geometry,black_mask,white_mask)]
    return full,masked,rejects


def main():
    decoder,runtime,vc,out=map(Path,sys.argv[1:])
    packages=decoder/"packages"
    wheel=decoder/"rawpy-0.25.1-cp312-cp312-win_amd64.whl"
    pinned(wheel,PINS["decoder"])
    with ZipFile(wheel) as bundle:
        for name in bundle.namelist():
            if name.startswith("rawpy/") and not name.endswith("/") and bundle.read(name)!=(packages/name).read_bytes():
                raise ValueError(f"Decoder differs: {name}")
    pinned(vc/"msvcp140.dll","38ea04a8369a8d578f194d50f9d050cd04821ce09ee1bc92aff755d12e8421ed")
    pinned(vc/"vcruntime140.dll","578472ddb6ca711f866b4b355198989348d7c62348fcc9c314c20aea48f5434f")
    pinned(vc/"vcruntime140_1.dll","68b277fd42d3a482e8284ca3fc0d68644857283b76eaaee33297c6d30b142e4a")
    dlls=[os.add_dll_directory(str(path)) for path in (packages/"rawpy",vc)]
    sys.path[:0]=[str(packages),str(runtime)]
    import numpy as np
    import rawpy
    pinned(GEOMETRY/"verifica.py",PINS["geometry-code"])
    prior_methods=runpy.run_path(str(GEOMETRY/"verifica.py"))
    baseline=json.loads(pinned(GEOMETRY/"riscontro.json",PINS["geometry-result"]))
    gaia=json.loads(pinned(DATA/"riscontro-gaia-dr3-avanzato.json",PINS["riscontro-gaia-dr3-avanzato.json"]))
    manifest=json.loads(pinned(DATA/"acquisizione.json",PINS["acquisizione.json"]))
    frames=gaia["results"]
    positions=[{r["sourceId"]:r["xyGreen"] for r in frame["matches"]} for frame in frames]
    ids=sorted(set.intersection(*(set(f) for f in positions)))
    originals={row["name"]:row for row in manifest["originals"]}
    if len(ids)!=187 or len(frames)!=16:
        raise ValueError("Unexpected trajectory scope")
    exposures={width:{"full":[],"masked":[],"rejects":[0,0,0]} for width in (.7,1.0)}
    for frame,positions_by_id in zip(frames,positions,strict=True):
        name=frame["name"]
        source=DATA/name
        row=originals[name]
        pinned(source,row["sha256"])
        if (row["iso"],row["exposureFraction"])!=(1600,"30/1"):
            raise ValueError("Frozen ISO or exposure differs")
        coords=2*np.asarray([positions_by_id[sid] for sid in ids])+0.5
        with rawpy.imread(str(source)) as image:
            raw=image.raw_image_visible
            indexes=image.raw_colors_visible[:2,:2]
            labels="".join(chr(image.color_desc[int(i)]) for i in indexes.flat)
            if raw.shape!=(2602,3908) or labels!="RGGB":
                raise ValueError("Unexpected Bayer geometry")
            black=np.asarray(image.black_level_per_channel)[indexes]
            for width,data in exposures.items():
                full,masked,counts=footprint(np,coords,raw,black,int(image.white_level),width)
                data["full"].append(full)
                data["masked"].append(masked)
                data["rejects"]=[a+b for a,b in zip(data["rejects"],counts,strict=True)]
    result={}
    for width,data in exposures.items():
        full,masked=(np.stack(data[k],axis=-1) for k in ("full","masked"))
        if (masked-full > 1e-14).any():
            raise ValueError("Censoring increases a weight")
        for idx,c in enumerate("RGB"):
            known=prior_methods["summary"](np,full[:,idx])
            target=baseline["result"][str(width)][c]
            if any(known[k]!=v for k,v in target.items() if k!="medianEffectiveFrames"):
                raise ValueError("Unmasked frozen coverage differs")
            if abs(known["medianEffectiveFrames"]-target["medianEffectiveFrames"])>1e-12:
                raise ValueError("Unmasked effective coverage differs")
        rows={c:prior_methods["summary"](np,masked[:,idx]) for idx,c in enumerate("RGB")}
        counts=(masked>1e-14).sum(axis=-1)
        rows["allColours"]=dict(completeSourceApertures=int((counts>0).all(axis=(1,2)).sum()),
                               completeAfterAnySingleFrameRemoval=int((counts>=2).all(axis=(1,2)).sum()))
        result[str(width)]=dict(afterCensoring=rows,dropIntersectionsOutsideSensor=data["rejects"][0],
                               dropIntersectionsAtOrBelowBlack=data["rejects"][1],
                               dropIntersectionsNearSaturation=data["rejects"][2])
    report=dict(schema="BKL046_M42_SQUARE_NATIVE_VALUE_CENSORING_V1",sourceCount=187,frames=16,
                unmaskedBaselineReproduced=PINS["geometry-result"],decoderSha256=PINS["decoder"],
                librawVersion=str(rawpy.libraw_version),result=result,
                censoring="inside sensor and black < raw < white - 16",masterCalibrationApplied=False,
                realFlatOrDqMaskQualified=False,pixInsightStarted=False,scientificClosures=0)
    with out.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")
    for handle in dlls:
        handle.close()


if __name__=="__main__":
    main()
