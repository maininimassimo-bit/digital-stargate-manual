from collections import Counter
from hashlib import file_digest
from itertools import combinations,product
import json,math,sys,warnings
from pathlib import Path
from runpy import run_path
from statistics import median

BANDS=("F438W","F606W","F814W")
COLORS=tuple("-".join(x) for x in combinations(BANDS,2))
METHODS=("omit","localMedian","radialMedian")
PINS={
 "simulationCode":"bd2432dd6d407fa4ad32be0daf27ad9d8ced01108993e81ab1c430ac6247f3ce",
 "simulationProtocol":"3eaa1e7310094cf9677e312030dcfc583fa07fb10781535110d3720c07ace58f",
 "simulationReport":"f31a6f0846dee556dfdc2dbf0b24406d79b005e85a9af1bd83c3e016488f1416",
}
def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def need(ok,msg):
    if not ok:
        raise ValueError(msg)
def read(p,pin):
    need(sha(p)==pin,f"Pin differs: {p.name}")
    return json.loads(p.read_bytes())

def retain_metadata(original_probe):
    def make_probe(path,diagnostic):
        base=original_probe(path,diagnostic)
        source=path.read_text(encoding="utf-8")
        code=source[source.index("def measure("):source.index("\n\ndef main(")]
        entry=code.index("    flux={}")
        exit_line=code.index("    return dict(peak=")
        verifier=code[:entry]+'''    probe.update(data=data.copy(),valid=valid.copy(),peak=(int(px),int(py)),
                 center=(cx-px+radius,cy-py+radius),radius=radius,r2=r2,sky=sky,
                 quality=quality.copy(),measurableSCI=np.isfinite(data),measurableERR=np.isfinite(sig)&(sig>0),
                 centerOffsetPixels=float(np.hypot(cx-seed[0],cy-seed[1])))
    return None,"PROBE_CAPTURED"
'''
        verifier=verifier.replace("seed,p):","seed,p,probe):",1)
        need(verifier.count('    if (values[local]-sky>neighbor).any():')==1 and exit_line>entry,
             "Anchor photometry layout changed")
        if diagnostic:
            verifier=verifier.replace(
                '    if (values[local]-sky>neighbor).any():\n        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"',
                '    if not (values[local]-sky>neighbor).any():\n        raise ValueError("Expected neighbor veto")')
        env={"product":product}
        exec(compile(verifier,"actual-aperture-metadata","exec"),env)
        bounded=env["measure"]
        def measure(*args):
            result,flag=base(*args)
            metadata=args[-1]
            if metadata.get("region") not in ("aperture","valid"):
                return result,flag
            if metadata.get("region")=="aperture" and not metadata["pureHot"]:
                return result,flag
            _,probe_status=bounded(*args)
            need(probe_status=="PROBE_CAPTURED","Photometry provenance changed before apertures")
            return result,flag
        return measure
    return make_probe

def flux_for(np, record, methods, predictor, plan):
    region=record.get("region","otherVeto")
    if region not in ("aperture","valid"):
        return region,{}
    if region=="aperture" and not record["pureHot"]:
        return "apertureNonHot",{}
    if record["centerOffsetPixels"]>plan["centerOffsetPixels"]:
        return "centerOffset",{}
    r2=record["r2"]
    area=r2<=100
    sci=record["measurableSCI"]
    err=record["measurableERR"]
    quality=record["quality"]
    if not (sci[area]&err[area]).all():
        return "invalidSCIorERR",{}
    if not np.isin(quality[area],(0,16)).all():
        return "apertureNonHot",{}
    missing=[(int(x),int(y)) for y,x in np.argwhere(area&(quality==16))]
    samples=record["data"]-record["sky"]
    have=record["valid"]
    masks={str(r):r2<=r*r for r in (5,10)}
    clean={r:float(samples[region&have].sum()) for r,region in masks.items()}
    if not missing:
        need(region=="valid","A failed aperture should have flags")
        need(all(abs(clean[k]-record["flux"][k])<1e-8 for k in clean),"Unmodified aperture differs")
    out={}
    for method in methods:
        estimated=[predictor(np,method,record,have,x,y) for x,y in missing]
        if any(v is None for v in estimated):
            continue
        filled={r:clean[r]+sum(v for (x,y),v in zip(missing,estimated,strict=True) if g[y,x]) for r,g in masks.items()}
        if filled["10"]<=filled["5"] or filled["5"]<=0:
            continue
        out[method]=dict(flux=filled,growth=filled["10"]/filled["5"])
    return ("clean" if not missing else "hotOnly"),out

def measure_summary(values):
    abs_values=list(map(abs,values))
    return dict(n=len(values),medianAbsolute=median(abs_values) if values else None,
                maxAbsolute=max(abs_values) if values else None)

def main():
    root,base,repeat,tri,gaia,previous,simulation,dependency,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dependency))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Runtime differs")
    code=simulation/"collauda.py"
    need(sha(code)==PINS["simulationCode"],"Injection program differs")
    sim=read(simulation/"riscontro.json",PINS["simulationReport"])
    plan=read(simulation/"protocollo.json",PINS["simulationProtocol"])
    need(sim["protocolSha256"]==PINS["simulationProtocol"],"Injection provenance differs")
    seed=read(gaia/"protocollo.json",plan["parents"]["gaiaProtocol"])
    prior=read(previous/"riscontro.json",plan["parents"]["series"])
    spec=dict(schema="BKL046_WFC3_NATIVE_PIXELS_HOT_APERTURE_DIAGNOSTIC_V1",
              pins=PINS,methods=METHODS,keepCoreAndSaturationVeto=True,
              validOriginalSkyAndCentroidRequired=True,centerOffsetPixels=2,repairFlagExactly=16,
              fluxComparison="Reference exposure observed flux only; no assertion of underlying pixel truth",
              noFileChanges=True,quantifyMeasurementVersusBetweenExposureEffects=True)
    lib=run_path(str(code))
    lib["freeze"](root/"protocollo.json",spec)
    collect=lib["collect"]
    scope=collect.__globals__
    scope["make_probe"]=retain_metadata(scope["make_probe"])
    rows=collect(np,base,repeat,tri,prior,
                 {"pins":seed["inputs"],"newAcquisition":seed["inputs"]["threeBandAcquisition"]},(np,fits,WCS,Time))
    counts=Counter()
    measurements={}
    for key,val in rows.items():
        kind,result=flux_for(np,val,METHODS,lib["predict"],spec)
        counts[key[3]+":"+kind]+=1
        measurements[key]=dict(source=key[2],target=key[0],chip=key[1],epoch=key[3],band=key[4],
                               status=kind,methods=result)
    groups={key[:4] for key in measurements}
    epoch_counts={e:Counter() for e in ("early","late","reference")}
    color_errors={e:{m:{c:[] for c in COLORS} for m in METHODS} for e in epoch_counts}
    colors=[]
    for key in sorted(groups):
        g={b:measurements[key+(b,)] for b in BANDS}
        ref={b:measurements[key[:3]+("reference",b)] for b in BANDS}
        row=dict(target=key[0],chip=key[1],source=key[2],epoch=key[3],methods={})
        colors.append(row)
        for method in METHODS:
            if not all(method in item["methods"] for item in g.values()):
                continue
            epoch_counts[key[3]][method]+=1
            ref_growth={b:val["methods"][method]["growth"] for b,val in ref.items()}
            g1={b:val["methods"][method]["growth"] for b,val in g.items()}
            delta={f"{a}-{b}":-2500*math.log10((g1[a]/g1[b])/(ref_growth[a]/ref_growth[b])) for a,b in combinations(BANDS,2)}
            row["methods"][method]=delta
            for c,v in delta.items():
                color_errors[key[3]][method][c].append(v)
    method_deltas=[]
    for key in sorted(groups):
        if key[3]=="reference":
            continue
        sub=[x for x in colors if (x["target"],x["chip"],x["source"],x["epoch"])==key][0]
        options=sub["methods"]
        if all(m in options for m in METHODS):
            max_spread=max(max(options[m][c] for m in METHODS)-min(options[m][c] for m in METHODS) for c in COLORS)
            method_deltas.append(dict(source=key[2],epoch=key[3],maximumMethodSpreadMmag=max_spread))
    summary={epoch:{method:{c:measure_summary(vals) for c,vals in x.items()} for method,x in methods.items()}
             for epoch,methods in color_errors.items()}
    report=dict(protocolSha256=sha(root/"protocollo.json"),measurements=list(measurements.values()),
                testedBands=len(measurements),counts=counts,threeBandCounts=epoch_counts,colors=colors,
                apertureColorRepeatSummary=summary,methodSpreads=method_deltas,
                originalThresholdsPromoted=False,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(counts=counts,threeBand=epoch_counts,summary=summary),sort_keys=True),flush=True)
if __name__=="__main__":
    main()

