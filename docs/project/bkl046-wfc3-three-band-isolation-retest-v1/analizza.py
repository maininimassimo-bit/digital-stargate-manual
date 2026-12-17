from collections import Counter
import csv
from hashlib import file_digest
from itertools import combinations, product
import json
from pathlib import Path
from runpy import run_path
from statistics import median, quantiles
import sys, warnings
from math import log10

BANDS=("F438W","F606W","F814W")
DUR={"F438W":1100,"F606W":450,"F814W":600}
VETO="NEIGHBOR_IN_ISOLATION_RADIUS"

def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def need(cond,msg):
    if not cond:
        raise ValueError(msg)

def record(path, pin):
    need(sha(path)==pin,f"Fingerprint differs: {path.name}")
    return json.loads(path.read_bytes())

def entries(data):
    return {r["observation"]:r["sha256"] for r in data["records"]}

def load(path, pin, obs, target, band, runtime):
    np,fits,WCS=runtime
    need(sha(path)==pin,f"FLC altered: {obs}")
    with fits.open(path,memmap=False) as hdus:
        h=hdus[0].header
        keys=("ROOTNAME","PROPOSID","TARGNAME","FILTER","EXPTIME","EXPFLAG","SCAN_TYP","PCTECORR","FLUXCORR")
        expected=(obs,11502,target,band,DUR[band],"NORMAL","N","COMPLETE","COMPLETE")
        need(tuple(h[k].lower() if k=="ROOTNAME" else h[k] for k in keys)==expected,f"Header identity: {obs}")
        chips={}
        for sci in (x for x in hdus if x.name=="SCI"):
            v=sci.header["EXTVER"]
            err,dq=hdus["ERR",v],hdus["DQ",v]
            need(sci.header["BUNIT"]=="ELECTRONS" and sci.data.shape==err.data.shape==dq.data.shape,"SCI/ERR/DQ")
            xy=tuple(abs(float(sci.header[k])) for k in ("LTV1","LTV2"))
            need(all(x.is_integer() for x in xy),"PAM offset not integral")
            chips[sci.header["CCDCHIP"]]=(sci.data,err.data,dq.data,WCS(sci.header,hdus).celestial,tuple(map(int,xy)))
        need(set(chips)=={1,2},f"Expected two physical chips: {obs}")
        return float(h["EXPSTART"]),chips

def refine_function(source):
    text=source.read_text(encoding="utf-8")
    start=text.index("def measure(")
    end=text.index("\n\ndef main()",start)
    body=text[start:end].replace("seed,p):","seed,p,expected_hits):",1)
    old='''    if (values[local]-sky>neighbor).any():
        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"'''
    new='''    hits=local & (values-sky>neighbor)
    if hits.any():
        iy,ix=np.nonzero(hits)
        current=tuple((int(px+x-radius+1),int(py+y-radius+1),int(quality[y+1,x+1])) for y,x in zip(iy,ix,strict=True))
        if current!=expected_hits:
            raise ValueError("The veto changed before the diagnostic rerun")
    else:
        raise ValueError("A previously observed veto was not reproduced")'''
    need(body.count(old)==1,"Original neighbor stage differs")
    env={"product":product}
    exec(compile(body.replace(old,new),"pinned-continuation","exec"),env)
    return env["measure"]

def vectors(np, base, others, indexed_veto, prior, rule):
    pixels=sorted({(x,y) for hits in indexed_veto.values() for x,y,dq in hits if dq==0})
    if not pixels:
        return set(),Counter()
    points=np.asarray(pixels,dtype=float)
    check,coords_in,classify=(prior[x] for x in ("check","coords_in","classify"))
    status,amplitude=check(np,base,points,np.zeros(len(points)),rule)
    comparable=(status==prior["SUPPORT"])&(amplitude>=rule["minPeakSignalElectron"])
    world=np.stack(base[3].pixel_to_world_values(*points.T),axis=1)
    observations=[]
    for exposure in others:
        recovered=check(np,exposure,coords_in(np,exposure,world),amplitude,rule)[0]
        recovered[~comparable]=prior["UNAVAILABLE"]
        observations.append(recovered)
    labels={p:classify(states) for p,states in zip(pixels,zip(*observations),strict=True)}
    safe={n for n,hits in indexed_veto.items() if all(dq==0 and labels[x,y]=="neither_with_support" for x,y,dq in hits)}
    return safe,Counter(labels.values())

def compare_band(np, band, package, seeds, worlds, chip, pams, original, prior, rule, begin, load_repeat):
    a=package[1][chip]
    data,err,dq,wcs,(dx,dy)=a
    h,w=data.shape
    pam=pams[chip][dy:dy+h,dx:dx+w]
    need(pam.shape==data.shape,"PAM footprint")
    positions=seeds if band=="F606W" else np.stack(wcs.world_to_pixel_values(*worlds.T),axis=1)
    veto={}
    results={}
    failures={}
    for n,point in enumerate(positions):
        hits=[]
        value,status=begin(np,data,err,dq,pam,point,original,hits)
        if status==VETO:
            need(len(hits)==1 and bool(hits[0]),"Empty original-neighbor veto")
            veto[n]=hits[0]
        if value is None:
            failures[n]=status
        else:
            results[n]=value
    repeats=load_repeat()
    held=[frame[1][chip] for frame in repeats]
    safe,labels=vectors(np,a,held,veto,prior,rule)
    return dict(results=results,failures=failures,veto=veto,safe=safe,labels=labels,positions=positions,
                baselineCounts=Counter(failures.values()),args=(data,err,dq,pam),epochs=[package[0],*(f[0] for f in repeats)])

def reduce_rows(rows,std,tab):
    ans={}
    for b,r in combinations(BANDS,2):
        color=f"{b}-{r}"
        t=-2500*log10((tab[b][1]/tab[b][0])/(tab[r][1]/tab[r][0]))
        grouped={"noCorrection":[], "frozenChipTable":[], "frozenStdStarMedian":[]}
        for x in rows:
            g=x["growth"]
            v=-2500*log10(g[b]/g[r])
            for name,offset in zip(grouped,(0,t,std[color]),strict=True):
                grouped[name].append(v-offset)
        ans[color]={k:dict(medianAbsolute=median(map(abs,a)) if a else None,
                     p90Absolute=quantiles(list(map(abs,a)),n=10,method="inclusive")[8] if len(a)>1 else None) for k,a in grouped.items()}
    return ans

def chip_test(np, target, chip, anchors, load_repeat, pams, original, previous, prior, rule, begin, cont, peaks, design):
    f=anchors["F606W"][1][chip]
    seeds=peaks(np,f[0],original["localMaxSignalElectron"],original["edgeMargin"])
    worlds=np.stack(f[3].pixel_to_world_values(*seeds.T),axis=1)
    bands={}
    for b in BANDS:
        bands[b]=compare_band(np,b,anchors[b],seeds,worlds,chip,pams,original,prior,rule,begin,lambda:load_repeat(b))
        need(max(bands[b]["epochs"])-min(bands[b]["epochs"])<=design["maxDiagnosticSpanDays"],
             f"Same-filter diagnostic span exceeds fixed limit: {target} {chip} {b}")
    rows=[]
    vetoed_products=Counter()
    baseline_chip, prior_repeat=previous
    expected=Counter({k:v for k,v in baseline_chip["bandVetoCounts"].items() if ":" in k})
    actual=Counter({f"{b}:{s}":v for b in BANDS for s,v in bands[b]["baselineCounts"].items()})
    need(len(seeds)==baseline_chip["candidates"] and actual==expected and baseline_chip["qualifiedSources"]==0,
         f"Frozen baseline not reproduced: {target} {chip}")
    need(len(bands["F606W"]["safe"])==prior_repeat["perVeto"].get("allOriginalNeighborsAbsentAtBothRepeats",0),
         f"Single-band repeat diagnostic differs: {target} {chip}")
    seen={b:set() for b in BANDS}
    for n,one in enumerate(seeds):
        if any(n not in bands[b]["results"] and n not in bands[b]["safe"] for b in BANDS):
            continue
        passed={}
        changed=[]
        for b in BANDS:
            band=bands[b]
            current=band["results"].get(n)
            if current is None:
                current, status=cont(np,*band["args"],band["positions"][n],original,band["veto"][n])
                vetoed_products[f"{b}:{status}"]+=1
                changed.append(b)
            if current is not None:
                passed[b]=current
        if len(passed)!=3:
            continue
        keys={b:tuple(passed[b]["peak"]) for b in BANDS}
        if any(keys[b] in seen[b] for b in BANDS):
            vetoed_products["DUPLICATE_IMAGE_PEAK"]+=1
            continue
        for b,k in keys.items():
            seen[b].add(k)
        g={b:v["electrons"]["10"]/v["electrons"]["5"] for b,v in passed.items()}
        rows.append(dict(referencePeak=one.tolist(),peakPixels=keys,continuedBands=changed,growth=g))
    return dict(chip=chip,candidates=len(seeds),strictEligible=0,diagnosticEligible=len(rows),rows=rows,
                continuationOutcomes=vetoed_products,bandCounts={b:dict(strictVetoes=len(v["veto"]),
                repeatAbsenceContinues=len(v["safe"]),labels=v["labels"],epochs=v["epochs"]) for b,v in bands.items()})

def main():
    root,base,earlier,dep,standard,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    import astropy
    import numpy as np
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Libraries differ")
    runtime=np,fits,WCS
    protocol=root/"protocollo.json"
    design=json.loads(protocol.read_bytes())
    std=record(standard,design["pins"]["standard"])["chips"]
    new_capture=json.loads((root/"acquisizione.json").read_bytes())
    need(new_capture["protocolSha256"]==sha(protocol),"New acquisition protocol binding")
    new=entries(new_capture)
    old_repeat=entries(record(earlier/"acquisizione.json",design["existingRepeatAcquisitionSha256"]))
    base_capture=record(base/"acquisizione.json",design["anchorAcquisitionSha256"])
    original_path=base/"misura.py"
    old_repeat_path=earlier/"analizza.py"
    need(sha(original_path)==design["pins"]["anchorMeasurement"] and
         sha(old_repeat_path)==design["pins"]["repeatMeasurement"],"Original executables changed")
    captured={r["observation"]:r["entries"][0]["sha256"] for r in base_capture["records"]}
    original=record(base/"protocollo.json",base_capture["protocolSha256"])
    initial=record(base/"riscontro.json",design["pins"]["anchorReport"])["fields"]
    earlier_records=record(earlier/"riscontro.json",design["pins"]["repeatReport"])["fields"]
    lookup=lambda data:{f["target"]:{c["chip"]:c for c in f["chips"]} for f in data}
    strict,previous_repeat=map(lookup,(initial,earlier_records))
    rule=record(earlier/"protocollo.json",design["repeatParametersSha256"])
    prior=run_path(str(old_repeat_path))
    peaks=run_path(str(original_path))["peaks"]
    begin=prior["hook_measure"](original_path)
    cont=refine_function(original_path)
    pams={}
    tables={}
    for c in (1,2):
        p=base/f"UVIS{c}wfc3_map.fits"
        t=base/f"wfc3uvis{c}_aper_007_syn.csv"
        need(sha(p)==original["pam"][str(c)] and sha(t)==original["csv"][str(c)],"Frozen PAM or EE CSV changed")
        pams[c]=fits.getdata(p)
        with t.open(encoding="utf-8",newline="") as f:
            tables[c]={r["FILTER"]:[float(r[k]) for k in original["apertureColumns"]] for r in csv.DictReader(f)
                       if r["FILTER"] in BANDS}
    fields=[]
    for target,bands in sorted(design["pairs"].items()):
        anchors={b:load(base/"source"/f"{ids[0]}_flc.fits",captured[ids[0]],ids[0],target,b,runtime)
                 for b,ids in bands.items()}
        starts=[v[0] for v in anchors.values()]
        span=max(starts)-min(starts)
        need(span<=design["originalThreeBandLimitDays"],"Original three-band time constraint")
        def loader(b):
            folder, fingerprints=(earlier,old_repeat) if b=="F606W" else (root,new)
            return [load(folder/"source"/f"{obs}_flc.fits",fingerprints[obs],obs,target,b,runtime) for obs in bands[b][1:]]
        rows=[]
        for c in (1,2):
            chip=chip_test(np,target,c,anchors,loader,pams,original,
                           (strict[target][c],previous_repeat[target][c]),prior,rule,begin,cont,peaks,design)
            chip["errorsMmag"]=reduce_rows(chip["rows"],std[str(c)]["prediction"],tables[c])
            rows.append(chip)
            print(target,c,chip["diagnosticEligible"],flush=True)
        fields.append(dict(target=target,observationIds=bands,originalSpanDays=span,chips=rows))
    result=dict(protocolSha256=sha(protocol),acquisitionSha256=sha(root/"acquisizione.json"),programSha256=sha(Path(__file__)),
                fields=fields,scientificClosures=0,nativeExecutions=0,confirmatory=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
if __name__=="__main__":
    main()

