from collections import Counter
from hashlib import file_digest
import json,math
from itertools import combinations
from pathlib import Path
from runpy import run_path
import sys,warnings

VETO="NEIGHBOR_IN_ISOLATION_RADIUS"

def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def need(ok,msg):
    if not ok:
        raise ValueError(msg)
def read(path,pin):
    need(sha(path)==pin,f"Pinned file differs: {path.name}")
    return json.loads(path.read_bytes())
def finite(x):
    return x is not None and math.isfinite(x)
def wanted(g,p):
    vals=[g[k] for k in ("ruwe","pmra","pmdec","pmra_error","pmdec_error")]
    if not all(map(finite,vals)):
        return False
    r,a,b,x,y=vals
    return r<=p["maximumRUWE"] and x>0 and y>0 and max(abs(a)/x,abs(b)/y)>=p["minimumComponentPMSNR"]

def sky_sep(np,a,b):
    x,y=np.radians(a[:,0]),np.radians(a[:,1])
    z,w=np.radians(b[0]),np.radians(b[1])
    h=np.sin((y-w)/2)**2+np.cos(y)*np.cos(w)*np.sin((x-z)/2)**2
    return np.degrees(2*np.arcsin(np.sqrt(np.clip(h,0,1))))*3600

def analyze_band(np, sample, positions, anchor, repeats, parm, prior, photometry, originals):
    a_sci,a_err,a_dq,a_wcs,(ox,oy)=anchor
    h,w=a_sci.shape
    pam=originals[1][oy:oy+h,ox:ox+w]
    measure,hook=photometry
    x,wcs=positions,a_wcs
    zeros=np.zeros(len(x))
    state,amplitude=prior["check"](np,anchor,x,zeros,parm)
    world=np.stack(wcs.pixel_to_world_values(*x.T),axis=1)
    replica=[]
    for rep in repeats:
        xy=prior["coords_in"](np,rep,world)
        verdict,_=prior["check"](np,rep,xy,amplitude,parm)
        replica.append(verdict)
    result=[]
    for idx,z in enumerate(x):
        raw,strict=measure(np,a_sci,a_err,a_dq,pam,z,originals[0])
        diag=strict
        if strict==VETO:
            buf=[]
            value,old=prior["_begin"](np,a_sci,a_err,a_dq,pam,z,originals[0],buf)
            need(value is None and old==strict and len(buf)==1,"Isolation hook failed")
            raw,diag=hook(np,a_sci,a_err,a_dq,pam,z,originals[0],buf[0])
        rec=dict(gaiaSourceId=str(sample[idx]["source_id"]),strict=strict,afterNeighbor=diag,
                 anchorSupport=bool(state[idx]==prior["SUPPORT"]),
                 repeatSupport=[bool(rep[idx]==prior["SUPPORT"]) for rep in replica])
        if raw is not None:
            d=float(np.linalg.norm(np.asarray(raw["centroid"])-z))
            m=raw["electrons"]["10"]/raw["electrons"]["5"]
            rec.update(centerOffsetPx=d,growth=m)
        result.append(rec)
    return result

def main():
    root,base,repeat,tri,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    from astropy.time import Time
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Version")
    plan=json.loads((root/"protocollo.json").read_bytes())
    pin=plan["inputs"]
    design=read(tri/"protocollo.json",pin["design"])
    gaia=read(base/"gaia-catalogo.json",pin["gaia"])["data"]
    need(len({g["source_id"] for g in gaia})==len(gaia),"Gaia catalog repeats identifiers")
    old=read(base/"acquisizione.json",design["anchorAcquisitionSha256"])
    acq=read(tri/"acquisizione.json",pin["threeBandAcquisition"])
    prev=read(repeat/"acquisizione.json",design["existingRepeatAcquisitionSha256"])
    scope=read(repeat/"protocollo.json",design["repeatParametersSha256"])
    original=read(base/"protocollo.json",old["protocolSha256"])
    paths=dict(three=tri/"analizza.py",repeat=repeat/"analizza.py",base=base/"misura.py",gaia=base/"gaia-verifica.py")
    for k,path in paths.items():
        need(sha(path)==pin[k+"Code"],f"Dependent program differs {k}")
    t=run_path(str(paths["three"]))
    r=run_path(str(paths["repeat"]))
    g=run_path(str(paths["gaia"]))
    r["_begin"]=r["hook_measure"](paths["base"])
    frozen=run_path(str(paths["base"]))["measure"]
    continuation=t["refine_function"](paths["base"])
    pam={}
    for k in (1,2):
        path=base/f"UVIS{k}wfc3_map.fits"
        need(sha(path)==original["pam"][str(k)],"PAM")
        pam[k]=fits.getdata(path)
    capture={
        "base":{v["observation"]:v["entries"][0]["sha256"] for v in old["records"]},
        "repeat":t["entries"](prev),"three":t["entries"](acq),
    }
    rows=[]
    counts=Counter()
    for target,bands in sorted(design["pairs"].items()):
        by_chip={1:{},2:{}}
        for band,ids in sorted(bands.items()):
            def load(root,tag,obs):
                return t["load"](root/"source"/f"{obs}_flc.fits",capture[tag][obs],obs,target,band,(np,fits,WCS))
            anchor=load(base,"base",ids[0])
            reps=[load(*( (repeat,"repeat") if band=="F606W" else (tri,"three") ),obs) for obs in ids[1:]]
            epoch=float(Time(anchor[0],format="mjd",scale="utc").jyear)
            catalog=np.asarray([g["project"](row,epoch) for row in gaia])
            approved=[j for j,row in enumerate(gaia) if wanted(row,plan)
                      and int((sky_sep(np,catalog,catalog[j])<=plan["minimumGaiaNeighborArcsec"]).sum())==1]
            selected=[gaia[i] for i in approved]
            pos=catalog[approved]
            for chip in (1,2):
                a=anchor[1][chip]
                m=r["coords_in"](np,a,pos)
                by_chip[chip][band]=analyze_band(np,selected,m,a,[x[1][chip] for x in reps],
                     scope,r,(frozen,continuation),(original,pam[chip]))
        for chip,groups in by_chip.items():
            bucket=Counter()
            listed=[]
            for tests in zip(*(groups[b] for b in plan["bands"]),strict=True):
                need(len({x["gaiaSourceId"] for x in tests})==1,"Gaia identities differ by band")
                if not any(x["anchorSupport"] for x in tests):
                    continue
                entry=dict(source=tests[0]["gaiaSourceId"],bands=dict(zip(plan["bands"],tests,strict=True)))
                bucket["anchorInAnyBand"]+=1
                if all(x["anchorSupport"] for x in tests):
                    bucket["anchorAllBands"]+=1
                if all(x["anchorSupport"] and all(x["repeatSupport"]) for x in tests):
                    bucket["repeatSupportedInAllBands"]+=1
                    matched=all(x.get("growth",0)>1 and x.get("centerOffsetPx",math.inf)<=plan["maximumGaiaCenterOffsetPx"] for x in tests)
                    if matched:
                        key="originalAllBandsAndRepeated" if all(x["strict"]=="ACCEPTED" for x in tests) else "diagnosticAllBandsAndRepeated"
                        bucket[key]+=1
                        growth={band:item["growth"] for band,item in entry["bands"].items()}
                        entry["colorChangeMmag"]={f"{x}-{y}":-2500*math.log10(growth[x]/growth[y]) for x,y in combinations(plan["bands"],2)}
                listed.append(entry)
            counts.update(bucket)
            rows.append(dict(target=target,chip=chip,counts=bucket,sources=listed))
        print(target,flush=True)
    result=dict(protocolSha256=sha(root/"protocollo.json"),counts=counts,fields=rows,scientificClosures=0,
                nativeExecutions=0,fieldIndependentValidation=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(counts,sort_keys=True),flush=True)
if __name__=="__main__":
    main()

