"""Measure geometry-error effects on matched-scale CFA reconstruction."""
from contextlib import redirect_stdout
import gzip
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path
import runpy
import sys


def pin(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(wfc,ztf,phase,direct,baseline,offsets,out):
    root=Path(__file__).parent
    plan=json.loads(pin(root/"protocollo.json","a6ef7fa2163fefaffcec6c3c29e3640be2a6cf8067f0f089e783f6a1531c9b0f"))
    script=baseline/"debayer-confronto.py"
    pin(script,plan["formerCode"])
    expected=json.loads(pin(baseline/"riscontro.json",plan["formerReport"]))
    shifts=json.loads(pin(offsets/"riscontro.json",plan["offsetReport"]))
    assert shifts["historicalReportExact"] and shifts["matchedFourVisitStars"]==79
    argv=sys.argv
    try:
        sys.argv=[str(script),*(str(p) for p in (wfc,ztf,phase,direct))]
        text=StringIO()
        with redirect_stdout(text):
            original=runpy.run_path(str(script))
    finally:
        sys.argv=argv
    assert json.loads(text.getvalue())==expected
    q=original["reconstruct"].__globals__
    np=q["np"]
    source_signal=q["source_signal"]
    pattern_list=q["PATTERNS"]
    truth=q["TRUTH"]
    modes=("directCfa","strictBilinear")
    refs=list(q["ztf_ids"])
    assert refs==shifts["refs"]
    frames=[q["ztf_frame"](ref) for ref in refs]
    wcs=[f[0] for f in frames]
    orion,=[g for g in expected["groups"] if g["instrumentRegion"]=="ZTF/Orion CCD8 q1"]
    pixels=np.array([p["pixel"] for p in orion["points"]])
    assert len(pixels)==83
    lo,hi=pixels.min(axis=0),pixels.max(axis=0)
    targets=np.array(list(product((.15,.5,.85),repeat=2)))
    selected=[int(np.argmin(np.sum((pixels-(lo+t*(hi-lo)))**2,axis=1))) for t in targets]
    assert len(set(selected))==9
    scenarios=shifts["models"]["empirical"]["scenarios"]
    assert sum(row["boundary"] for row in scenarios)==6
    detail=[]

    def stack(exposures, displacement, pattern, mode):
        numerator={ch:np.zeros_like(q["GX"]) for ch in "RGB"}
        coverage={ch:np.zeros_like(q["GX"]) for ch in "RGB"}
        for exposure,(dx,dy) in zip(exposures,displacement,strict=True):
            actual_x,actual_y,*other=exposure
            shifted=(actual_x-dx,actual_y-dy,*other)
            q["source_signal"]=lambda x,y,ch:source_signal(x+dx,y+dy,ch)
            try:
                numer,cov=q["reconstruct"]([shifted],pattern,mode)
            finally:
                q["source_signal"]=source_signal
            for ch in "RGB":
                numerator[ch]+=numer[ch]
                coverage[ch]+=cov[ch]
        return numerator,coverage

    def compare(base, stressed):
        variants=(base,stressed)
        valid={ch:np.logical_and.reduce([item[mode][1][ch]>1e-8 for item in variants for mode in modes])
               for ch in "RGB"}
        color_support=np.logical_and.reduce(list(valid.values()))
        row=dict(channels={},colors={})
        for ch,region in valid.items():
            n=int(region.sum())
            data=dict(common=n)
            if n>=plan["minCommon"]:
                target=truth[ch][region]
                for label,result in zip(("nominal","shifted"),variants,strict=True):
                    data[label]={}
                    for mode in modes:
                        num,cov=result[mode]
                        vals=num[ch][region]/cov[ch][region]
                        data[label][mode]=dict(rms=float(np.sqrt(np.mean((vals-target)**2))),
                                               bias=float(vals.sum()/target.sum()-1))
            row["channels"][ch]=data
        n=int(color_support.sum())
        for ch in "RB":
            color=dict(common=n)
            if n>=plan["minCommon"]:
                target=truth[ch][color_support]-truth["G"][color_support]
                for label,result in zip(("nominal","shifted"),variants,strict=True):
                    color[label]={}
                    for mode in modes:
                        num,cov=result[mode]
                        r=color_support
                        vals=num[ch][r]/cov[ch][r]-num["G"][r]/cov["G"][r]
                        color[label][mode]=float(np.sqrt(np.mean((vals-target)**2)))
            row["colors"][ch+"-G"]=color
        return row

    for idx in selected:
        pixel=pixels[idx]
        exposures=q["geometry"](wcs[0],frames,pixel)
        world=wcs[0].pixel_to_world_values(*pixel)
        native=[np.array(w.world_to_pixel_values(*world)) for w in wcs]
        nominal={p:{m:q["reconstruct"](exposures,p,m) for m in modes} for p in pattern_list}
        zero=np.zeros((4,2))
        for mode in modes:
            a,b=stack(exposures,zero,pattern_list[0],mode)
            aa,bb=nominal[pattern_list[0]][mode]
            assert all(np.array_equal(a[ch],aa[ch]) and np.array_equal(b[ch],bb[ch]) for ch in "RGB")
        for record in scenarios:
            translated=[]
            for w,origin,delta in zip(wcs,native,record["detectorOffsets"],strict=True):
                shifted=np.array(wcs[0].world_to_pixel_values(*w.pixel_to_world_values(*(origin+delta))))
                translated.append(shifted-pixel)
            relative=np.array(translated)-translated[0]
            for pattern in pattern_list:
                data=compare(nominal[pattern],{m:stack(exposures,relative,pattern,m) for m in modes})
                detail.append(dict(pixel=pixel.tolist(),pattern=pattern,star=record["sourceId"],
                                   boundary=record["boundary"],**data))
    assert len(detail)==9*79*4
    stats={}
    for pattern in pattern_list:
        subset=[r for r in detail if r["pattern"]==pattern]
        endpoint={}
        for color in ("R-G","B-G"):
            rows=[r["colors"][color] for r in subset if "shifted" in r["colors"][color]]
            deltas={m:[r["shifted"][m]-r["nominal"][m] for r in rows] for m in modes}
            preferred=[r["shifted"]["strictBilinear"]<r["shifted"]["directCfa"] for r in rows]
            endpoints=sum((r["nominal"]["strictBilinear"]<r["nominal"]["directCfa"])!=p
                         for r,p in zip(rows,preferred,strict=True))
            endpoint[color]=dict(comparable=len(rows),medianRmsChange={m:float(np.median(v)) for m,v in deltas.items()},
                                 changedPreferredMethod=endpoints,shiftedStrictBetter=sum(preferred))
        for ch in "RGB":
            rows=[r["channels"][ch] for r in subset if "shifted" in r["channels"][ch]]
            endpoint[ch]=dict(comparable=len(rows),medianAbsFluxBiasChange={
                m:float(np.median([abs(r["shifted"][m]["bias"])-abs(r["nominal"][m]["bias"]) for r in rows]))
                for m in modes})
        stats[pattern]=endpoint
    raw=(json.dumps(detail,sort_keys=True,allow_nan=False,separators=(",",":"))+"\n").encode()
    details_path=out.with_suffix(".json.gz")
    with details_path.open("xb") as file:
        file.write(gzip.compress(raw,mtime=0))
    result=dict(schema="BKL046_CFA_ORION_MEASURED_CENTROID_TRANSFER_V1",historicalReportExact=True,
        protocolSha256="a6ef7fa2163fefaffcec6c3c29e3640be2a6cf8067f0f089e783f6a1531c9b0f",detailSha256=sha256(raw).hexdigest(),rows=len(detail),
        checkedSites=[pixels[i].tolist() for i in selected],scenarios=len(scenarios),summary=stats,
        syntheticSource=True,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))