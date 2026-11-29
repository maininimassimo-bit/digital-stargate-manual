from collections import Counter
from hashlib import file_digest
from itertools import combinations,product
import json
from math import log10
from pathlib import Path
from runpy import run_path
from statistics import median,quantiles
import sys,warnings

VETO="NEIGHBOR_IN_ISOLATION_RADIUS"

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def check(ok,message):
    if not ok:
        raise ValueError(message)
def record(path,pin):
    check(sha(path)==pin,f"Fingerprint changed: {path.name}")
    return json.loads(path.read_bytes())

def payload(folder,band,duration,ids,pins,program,pams,runtime):
    np,fits,WCS=runtime
    obs=ids[band]
    entry=pins[obs]
    path=folder/"source"/entry["file"]
    check(sha(path)==entry["sha256"],f"FLC differs: {obs}")
    with fits.open(path,memmap=False) as h:
        hdr=h[0].header
        wanted=(obs,band,duration,program["target"],program["proposal"],"NORMAL","N","COMPLETE","COMPLETE")
        actual=(hdr["ROOTNAME"].lower(),*(hdr[k] for k in ("FILTER","EXPTIME","TARGNAME","PROPOSID","EXPFLAG","SCAN_TYP","PCTECORR","FLUXCORR")))
        check(actual==wanted,f"Metadata changed: {obs}")
        result={}
        for sci in (x for x in h if x.name=="SCI"):
            index,chip=sci.header["EXTVER"],sci.header["CCDCHIP"]
            err,dq=h["ERR",index].data,h["DQ",index].data
            check(sci.header["BUNIT"]=="ELECTRONS" and sci.data.shape==err.shape==dq.shape,"SCI/ERR/DQ")
            off=tuple(abs(float(sci.header[k])) for k in ("LTV1","LTV2"))
            check(all(x.is_integer() for x in off),"PAM offset")
            x,y=map(int,off)
            m,n=err.shape
            pam=pams[chip][y:y+m,x:x+n]
            check(pam.shape==err.shape,"PAM geometry")
            result[chip]=(sci.data,err,dq,pam,WCS(sci.header,h).celestial)
        return result

def diagnostic(source):
    text=source.read_text(encoding="utf-8")
    l=text.index("def measure(")
    r=text.index("\n\ndef main()",l)
    s=text[l:r]
    a='''    if (values[local]-sky>neighbor).any():
        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"'''
    b='''    if not (values[local]-sky>neighbor).any():
        raise ValueError("Diagnostic path requires the strict neighbor veto")'''
    check(s.count(a)==1,"Pinned branch differs")
    env={"product":product}
    exec(compile(s.replace(a,b),"diagnostic-neighbor-stage","exec"),env)
    return env["measure"]

def metric(values):
    absolute=list(map(abs,values))
    return dict(n=len(values),medianSigned=median(values) if values else None,
                medianAbsolute=median(absolute) if values else None,
                p90Absolute=quantiles(absolute,n=10,method="inclusive")[8] if len(values)>1 else None)

def colors(growth):
    return {f"{a}-{b}":-2500*log10(growth[a]/growth[b]) for a,b in combinations(growth,2)}

def run(np,cohort,old,new,original,spec,measure,explore):
    bands=spec["bands"]
    count=Counter()
    output=[]
    for s in cohort:
        reference=s["referencePeak"]
        world=old["F606W"][4].pixel_to_world_values(*reference)
        result={}
        growth_short={}
        growth_long={}
        for band in bands:
            a,b=old[band],new[band]
            seed=reference if band=="F606W" else a[4].world_to_pixel_values(*world)
            v,status=measure(np,*a[:4],seed,original)
            check(status=="ACCEPTED" and v["peak"]==s["peaks"][band],"Short cohort reproduction differs")
            small=v["electrons"]["5"]
            growth_short[band]=v["electrons"]["10"]/small
            short_world=a[4].pixel_to_world_values(*v["centroid"])
            pointing=np.asarray(b[4].world_to_pixel_values(*short_world))
            q,strict=measure(np,*b[:4],pointing,original)
            follow=strict
            if strict==VETO:
                q,follow=explore(np,*b[:4],pointing,original)
            row=dict(strictStatus=strict,afterNeighborStatus=follow)
            eligible=False
            if q is not None:
                offset=float(np.linalg.norm(np.asarray(q["centroid"])-pointing))
                rate=((q["electrons"]["5"]/spec["longSeconds"])/(small/spec["shortSeconds"]))
                growth=q["electrons"]["10"]/q["electrons"]["5"]
                eligible=(offset<=spec["maximumWcsOffsetPx"] and abs(rate-1)<=spec["maximumFluxRateRelativeDifference"]
                          and growth>1 and growth_short[band]>1)
                row.update(offsetPixels=offset,fluxRateRatio5px=rate,growth=growth,
                           originalGrowth=growth_short[band])
                if eligible:
                    growth_long[band]=growth
            row["passesDiagnosticMatch"]=eligible
            result[band]=row
            count[f"{band}:{strict}"]+=1
            count[f"{band}:diagnostic-match"]+=int(eligible)
        replay=colors(growth_short)
        check(all(abs(replay[c]-v)<=1e-9 for c,v in s["observed"].items()),"Short measured colors differ")
        record=dict(referencePeak=reference,bands=result,shortColorsMmag=replay)
        if len(growth_long)==3:
            long_colors=colors(growth_long)
            record.update(longColorsMmag=long_colors,differenceMmag={k:long_colors[k]-replay[k] for k in replay})
        output.append(record)
    matched=[row for row in output if "differenceMmag" in row]
    summary={c:metric([m["differenceMmag"][c] for m in matched]) for c in output[0]["shortColorsMmag"]}
    return dict(counts=count,cohort=len(cohort),matchedAllBands=len(matched),differenceMmag=summary,rows=output)

def main():
    root,small,big,dependency,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dependency))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    check((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Libraries differ")
    spec=json.loads((root/"protocollo.json").read_bytes())
    f=spec["pins"]
    original=record(small/"protocollo.json",f["shortProtocol"])
    short=record(small/"riscontro.json",f["shortReport"])
    long=record(big/"riscontro.json",f["longReport"])
    refs=[x for x in short["fields"] if x["target"]=="NGC104"]
    base,=refs
    reference_long,=[r for r in long["fields"] if r["target"]=="NGC104"]
    check(base["visit"]==reference_long["visit"]==spec["visit"] and sum(c["qualifiedSources"] for c in reference_long["chips"])==0,
          "Frozen report binding")
    p=small/"misura.py"
    check(sha(p)==f["shortProgram"]==short["programSha256"],"Measurement executable binding")
    measure=run_path(str(p))["measure"]
    explore=diagnostic(p)
    pin1=record(small/"acquisizione.json",f["shortAcquisition"])
    pin2=record(big/"acquisizione.json",f["longAcquisition"])
    pams={}
    for chip in (1,2):
        image=small/f"UVIS{chip}wfc3_map.fits"
        check(sha(image)==original["pam"][str(chip)],"PAM changed")
        pams[chip]=fits.getdata(image)
    obs=lambda p:{r["observation"]:r["entries"][0] for r in p["records"] if r["entries"]}
    def image(folder,length,ids,source):
        return {b:payload(folder,b,length,ids,obs(source),spec,pams,(np,fits,WCS)) for b in spec["bands"]}
    short_images=image(small,spec["shortSeconds"],spec["shortIds"],pin1)
    long_images=image(big,spec["longSeconds"],spec["longIds"],pin2)
    result={}
    for c in base["chips"]:
        chip=c["chip"]
        a={b:n[chip] for b,n in short_images.items()}
        b={b:n[chip] for b,n in long_images.items()}
        result[str(chip)]=run(np,c["sourceRows"],a,b,original,spec,measure,explore)
        print(chip,result[str(chip)]["matchedAllBands"],flush=True)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(protocolSha256=sha(root/"protocollo.json"),measurementSha256=sha(Path(__file__)),
                       analyzedCohort=sum(c["cohort"] for c in result.values()),chips=result,
                       scientificClosures=0,nativeExecutions=0,fieldIndependence=False),
                  f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
if __name__=="__main__":
    main()

