from hashlib import file_digest
from itertools import combinations
import json,math,sys,warnings
from pathlib import Path
from runpy import run_path
from statistics import median
from collections import Counter

BANDS=("F438W","F606W","F814W")
PINS={
 "realReport":"a2e62c82d6dfb69d0f685c08a185efb8f961b1608d5930ef6a80d5edde061ddf",
 "realProtocol":"563964e8ac928372e991a3fb86fb011be9bb46e82429ecda2ef9a3e07dd982e3",
 "realCode":"b53ad3c0f7efd6ae69ea575b0b872bbb59671962f2bb322c2dc4e7e40f1316df",
}
def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def need(ok,msg):
    if not ok:
        raise ValueError(msg)
def read(p,pin):
    need(sha(p)==pin,f"Fingerprint differs: {p.name}")
    return json.loads(p.read_bytes())
def potential(core,ring):
    return 2500*math.log10(1+ring/core)
def split(first,second):
    c0,t0=(first[n] for n in ("5","10"))
    c1,t1=(second[n] for n in ("5","10"))
    r0,r1=t0-c0,t1-c1
    need(min(c0,c1,r0,r1)>0,"Invalid flux for radial partition")
    y00,y01,y10,y11=(potential(c,r) for c,r in ((c0,r0),(c0,r1),(c1,r0),(c1,r1)))
    core=((y10-y00)+(y11-y01))/2
    ring=((y01-y00)+(y11-y10))/2
    total=y11-y00
    need(abs(total-core-ring)<1e-10,"Exact decomposition failed")
    return dict(coreRelativeFlux=c1/c0-1,ringRelativeFlux=r1/r0-1,coreMmag=core,ringMmag=ring,changeMmag=total)

def tail(np,frame,expected,k):
    valid=frame["valid"]
    r2=frame["r2"]
    net=frame["data"]-frame["sky"]
    specimen=net[valid&(r2>25)&(r2<=100)]
    core=float(net[valid&(r2<=25)].sum())
    f10=float(net[valid&(r2<=100)].sum())
    need(abs(core-expected["5"])<1e-8 and abs(f10-expected["10"])<1e-8,"Omitted aperture differs from exact baseline")
    q=np.sort(specimen)
    need(len(q)>k and k>=1,"Annulus support")
    cutoff=float(q[-k-1])
    delta=float((q[-k:]-cutoff).sum())
    adjusted=f10-delta
    need(adjusted>0,"Clipped total lacks signal")
    return dict(changeFromRaw=2500*math.log10(adjusted/f10),
                annulusUpperPixels= [float(x) for x in q[-k:][::-1]],fluxRemoved=delta)

def main():
    root,ref,repeat,three,gaia,prior,sim,real,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np,astropy
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Runtime")
    raw=read(real/"riscontro.json",PINS["realReport"])
    plan=read(real/"protocollo.json",PINS["realProtocol"])
    need(raw["protocolSha256"]==PINS["realProtocol"] and sha(real/"verifica.py")==PINS["realCode"],"Study provenance")
    sim_plan=read(sim/"protocollo.json",plan["pins"]["simulationProtocol"])
    need(sha(sim/"collauda.py")==plan["pins"]["simulationCode"],"Injection code changed")
    gaia_spec=read(gaia/"protocollo.json",sim_plan["parents"]["gaiaProtocol"])
    history=read(prior/"riscontro.json",sim_plan["parents"]["series"])
    support=run_path(str(sim/"collauda.py"))
    procedure=run_path(str(real/"verifica.py"))
    protocol=dict(schema="BKL046_WFC3_APERTURE_COLOR_RADIAL_ATTRIBUTION_V1",parents=PINS,
                  largeDifferenceMmag=100,upperTailCounts=[1,3],maskMode="Frozen treatment omit",
                  tailInterpretation="Winsorize only the fixed number of brightest valid annulus pixels in both source and reference exposures, post hoc diagnostic only.")
    support["freeze"](root/"protocollo.json",protocol)
    collect=support["collect"]
    env=collect.__globals__
    env["make_probe"]=procedure["retain_metadata"](env["make_probe"])
    pixels=collect(np,ref,repeat,three,history,
                   {"pins":gaia_spec["inputs"],"newAcquisition":gaia_spec["inputs"]["threeBandAcquisition"]},(np,fits,WCS,Time))
    key=lambda x:(x["target"],x["chip"],x["source"],x["epoch"])
    rows={key(x)+(x["band"],):x["methods"].get("omit") for x in raw["measurements"]}
    results=[]
    summary=Counter()
    for record in raw["colors"]:
        if record["epoch"]=="reference" or "omit" not in record["methods"]:
            continue
        k=key(record)
        b=k[:3]+("reference",)
        observed=record["methods"]["omit"]
        bands={}
        for band in BANDS:
            i,j=b+(band,),k+(band,)
            a,c=rows[i]["flux"],rows[j]["flux"]
            band_result=split(a,c)
            checks={}
            for n in protocol["upperTailCounts"]:
                t0=tail(np,pixels[i],a,n)
                t1=tail(np,pixels[j],c,n)
                checks[n]=dict(reference=t0,repeat=t1,paired=t1["changeFromRaw"]-t0["changeFromRaw"])
            bands[band]=dict(band_result,tail=checks)
        colors={}
        for a,z in combinations(BANDS,2):
            ref_col=f"{a}-{z}"
            components={part:bands[z][part]-bands[a][part] for part in ("coreMmag","ringMmag","changeMmag")}
            need(abs(components["changeMmag"]-observed[ref_col])<1e-9,"Color difference did not replay")
            v=components["changeMmag"]
            hot=abs(v)>=protocol["largeDifferenceMmag"]
            colors[ref_col]=dict(components,largeDifference=hot,
                                 annulusDominates=abs(components["ringMmag"])>abs(components["coreMmag"]),
                                 winsorizedMmag={n:v+bands[z]["tail"][n]["paired"]-bands[a]["tail"][n]["paired"]
                                                for n in protocol["upperTailCounts"]})
            summary["colors"]+=1
            if hot:
                summary["large"]+=1
                summary["annulusDominatesAmongLarge"]+=int(colors[ref_col]["annulusDominates"])
                for n,val in colors[ref_col]["winsorizedMmag"].items():
                    summary[f"largeBelow100AfterTop{n}"]+=int(abs(val)<protocol["largeDifferenceMmag"])
        results.append(dict(target=k[0],chip=k[1],source=k[2],epoch=k[3],bands=bands,colors=colors))
    need(len(results)==10,"Matched repeat source inventory differs")
    large=[c for x in results for c in x["colors"].values() if c["largeDifference"]]
    medians={"original":median(abs(r["changeMmag"]) for r in large)}
    for n in protocol["upperTailCounts"]:
        medians["winsorized"+str(n)]=median(abs(r["winsorizedMmag"][n]) for r in large)
    result=dict(protocolSha256=sha(root/"protocollo.json"),pairedSourceEpochs=len(results),counts=summary,
                largeColorMedianAbsoluteMmag=medians,results=results,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(summary=summary,medians=medians),sort_keys=True),flush=True)
if __name__=="__main__":
    main()

