from collections import Counter,defaultdict
from hashlib import file_digest
from itertools import combinations
import json,math,sys,warnings
from pathlib import Path
from runpy import run_path
from statistics import median

BANDS=("F438W","F606W","F814W")
PINS={
    "radial":"32e62cfd1ce1ae17c41172a9957ba5abb056c9bd31697c29d91faabbc22e4adf",
    "radialProtocol":"087f5c3379d5d2776fb18572835d01582439c957a4874bc4d82965d810e209b0",
    "skyDiagnostics":"9ac931e6b84045db62f9f9d320161e49e06544f7a8c3e2d9e351208eed476c98",
}
def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def need(ok,reason):
    if not ok:
        raise ValueError(reason)
def read(p,pin):
    need(sha(p)==pin,f"Input differs: {p.name}")
    return json.loads(p.read_bytes())

def maxima(np,view,baseline):
    data=view["data"]-view["sky"]
    r2=view["r2"]
    support=view["valid"] & (r2>25)&(r2<=100)
    expected=baseline["annulusUpperPixels"]
    ranked=sorted(((float(data[y,x]),int(y),int(x)) for y,x in np.argwhere(support)),key=lambda a:(-a[0],a[1],a[2]))
    q=ranked[3][0]
    replay_delta=float((np.asarray([v for v,_,_ in ranked[:3]][::-1],dtype=data.dtype)-q).sum())
    need([v for v,_,_ in ranked[:3]]==expected and replay_delta==baseline["fluxRemoved"],
         "Ranked annulus pixels do not replay")
    ox,oy=view["peak"]
    r=view["radius"]
    return [(ox+x-r,oy+y-r,v,float((data[y:y+1,x:x+1]-q)[0,0])) for v,y,x in ranked[:3]]

def origin_height(np,frame,x,y,offsets):
    sci,err,dq,_,_=frame
    sx,sy=offsets[:,0]+x,offsets[:,1]+y
    sky=sci[sy,sx]
    valid=np.isfinite(sky)&(dq[sy,sx]==0)
    if valid.sum()<0.7*len(valid) or dq[y,x]!=0:
        return None
    net=float(sci[y,x]-np.median(sky[valid]))
    if not math.isfinite(net) or not math.isfinite(float(err[y,x])) or err[y,x]<=0 or net<5*err[y,x]:
        return None
    return net

def classify_pixel(np,x,y,source,others,helper,rule,offsets):
    h=origin_height(np,source,x,y,offsets)
    if h is None or h<rule["minPeakSignalElectron"]:
        return dict(classification="anchorBelowThreshold",shifted="anchorBelowThreshold",originNetElectron=h)
    outcome=[]
    negative=[]
    for frame in others:
        real=(x,y)
        shifted=(x+rule["negativeControlShiftPx"],y)
        sky=np.stack(source[3].pixel_to_world_values(*(np.asarray([real,shifted]).T)),axis=1)
        pos=helper["coords_in"](np,frame,sky)
        states,_=helper["check"](np,frame,pos,np.array([h,h]),rule)
        outcome.append(int(states[0]))
        negative.append(int(states[1]))
    return dict(classification=helper["classify"](outcome),shifted=helper["classify"](negative),
                originNetElectron=h,repeatStatuses=outcome,shiftedStatuses=negative)

def main():
    root,ref,repeat,tri,gaia,prior,sim,real,radial,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np,astropy
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((np.__version__,astropy.__version__)==("2.3.5","7.2.0"),"Runtime pin differs")
    source=read(radial/"riscontro.json",PINS["radial"])
    p=read(radial/"protocollo.json",PINS["radialProtocol"])
    need(source["protocolSha256"]==PINS["radialProtocol"],"Attribution protocol differs")
    earlier=read(real/"riscontro.json",p["parents"]["realReport"])
    real_plan=read(real/"protocollo.json",p["parents"]["realProtocol"])
    sim_plan=read(sim/"protocollo.json",real_plan["pins"]["simulationProtocol"])
    gaia_plan=read(gaia/"protocollo.json",sim_plan["parents"]["gaiaProtocol"])
    overview=read(prior/"riscontro.json",sim_plan["parents"]["series"])
    need(sha(real/"verifica.py")==p["parents"]["realCode"] and sha(sim/"collauda.py")==real_plan["pins"]["simulationCode"],
         "Photo entry changed")
    need(sha(repeat/"analizza.py")==PINS["skyDiagnostics"],"WCS repeatability helper changed")
    gaia_files=gaia_plan["inputs"]
    dsg=read(tri/"protocollo.json",gaia_files["design"])
    measurements=read(ref/"acquisizione.json",dsg["anchorAcquisitionSha256"])
    repeat_rec=read(repeat/"acquisizione.json",dsg["existingRepeatAcquisitionSha256"])
    tri_rec=read(tri/"acquisizione.json",gaia_files["threeBandAcquisition"])
    rule=read(repeat/"protocollo.json",dsg["repeatParametersSha256"])
    protocol=dict(schema="BKL046_WFC3_ANNULUS_PEAK_SKY_REPEAT_V1",parents=PINS,annulus=[5,10],
                  rankedPeaksPerExposure=3,minOriginElectrons=rule["minPeakSignalElectron"],
                  sameBandTimingLimitDays=0.16,repeatGateFile=sha(repeat/"protocollo.json"),
                  repeatGate=dict(matchRadiusPx=rule["matchRadiusPx"],thresholdFraction=rule["minRepeatPeakFraction"],
                  minRepeatElectron=rule["minRepeatPeakElectron"],repeatSNR=rule["repeatMinimumSNR"],
                  shiftedControlPixels=rule["negativeControlShiftPx"]),
                  intervention="Counterfactual only. Limit only ranked peaks below the threshold in both repeats with sufficient support.")
    sim_tools=run_path(str(sim/"collauda.py"))
    sim_tools["freeze"](root/"protocollo.json",protocol)
    collect=sim_tools["collect"]
    scope=collect.__globals__
    real_tool=run_path(str(real/"verifica.py"))
    scope["make_probe"]=real_tool["retain_metadata"](scope["make_probe"])
    cutouts=collect(np,ref,repeat,tri,overview,
                   {"pins":gaia_files,"newAcquisition":gaia_files["threeBandAcquisition"]},(np,fits,WCS,Time))
    helper=run_path(str(repeat/"analizza.py"))
    need(sha(tri/"analizza.py")==gaia_files["threeCode"],"Image loader's pin differs")
    loader=run_path(str(tri/"analizza.py"))
    images={
      "ref":{r["observation"]:r["entries"][0]["sha256"] for r in measurements["records"]},
      "repeat":loader["entries"](repeat_rec),"tri":loader["entries"](tri_rec)
    }
    epochs={f["target"]:{e:row["observations"] for e,row in f["epochs"].items()} for f in overview["groups"]}
    target_peak_rows=defaultdict(dict)
    totals_flux={(i["target"],i["chip"],i["source"],i["epoch"],i["band"]):i["methods"]["omit"]["flux"]["10"]
                 for i in earlier["measurements"] if "omit" in i["methods"]}
    for row in source["results"]:
        t,c,sid,e=(row[k] for k in ("target","chip","source","epoch"))
        for b in BANDS:
            for role,which in (("reference","reference"),(e,"repeat")):
                key=(t,c,sid,role,b)
                px=maxima(np,cutouts[key],row["bands"][b]["tail"]["3"][which])
                if key in target_peak_rows[t,b]:
                    need(px==target_peak_rows[t,b][key],"Shared reference ranking differs")
                else:
                    target_peak_rows[t,b][key]=px
    offsets=np.asarray(helper["SKY"])
    evidence={}
    caps={}
    for (target,band),items in sorted(target_peak_rows.items()):
        frames={}
        for epoch,names in epochs[target].items():
            key="ref" if epoch=="reference" else ("repeat" if band=="F606W" else "tri")
            base={"ref":ref,"repeat":repeat,"tri":tri}[key]
            obs=names[band]
            frames[epoch]=loader["load"](base/"source"/f"{obs}_flc.fits",images[key][obs],obs,target,band,(np,fits,WCS))
        dates=[x[0] for x in frames.values()]
        need(max(dates)-min(dates)<=protocol["sameBandTimingLimitDays"],"Repeat time span differs")
        for key,px in items.items():
            _,chip,_,role,_=key
            anchor=frames[role][1][chip]
            others=[v[1][chip] for e,v in frames.items() if e!=role]
            obs=epochs[target][role][band]
            evidence[key]=[]
            for x,y,v,contribution in px:
                token=obs,chip,x,y
                if token not in caps:
                    caps[token]=classify_pixel(np,x,y,anchor,others,helper,rule,offsets)
                evidence[key].append(dict(observation=obs,chip=chip,x=x,y=y,netApertureElectron=v,
                                          winsorizationExcessElectron=contribution,**caps[token]))
    unique=Counter(v["classification"] for v in caps.values())
    negatives=Counter(v["shifted"] for v in caps.values())
    updated=[]
    counts=Counter()
    metrics=[]
    for row in source["results"]:
        t,c,sid,e=(row[k] for k in ("target","chip","source","epoch"))
        delta={}
        traces={}
        for band in BANDS:
            phases={}
            for phase in ("reference",e):
                selector=(t,c,sid,phase,band)
                pixels=evidence[selector]
                flux=totals_flux[selector]
                exc=sum(p["winsorizationExcessElectron"] for p in pixels if p["classification"]=="neither_with_support")
                need(flux>exc,"Conditional aperture signal became nonpositive")
                phases[phase]=2500*math.log10((flux-exc)/flux)
                traces[phase+"/"+band]=pixels
            delta[band]=phases[e]-phases["reference"]
        color={}
        for a,b in combinations(BANDS,2):
            ident=f"{a}-{b}"
            original=row["colors"][ident]["changeMmag"]
            gated=original+delta[b]-delta[a]
            color[ident]=dict(originalMmag=original,absenceGatedMmag=gated)
            if abs(original)>=100:
                counts["largeOriginal"]+=1
                counts["largeReducedBelowThreshold"]+=int(abs(gated)<100)
                metrics.append((abs(original),abs(gated)))
            elif abs(gated)>=100:
                counts["smallMadeLarge"]+=1
        updated.append(dict(target=t,chip=c,source=sid,epoch=e,colors=color,traces=traces))
    result=dict(protocolSha256=sha(root/"protocollo.json"),uniqueRankedPixels=len(caps),
                classification=unique,shiftedControl=negatives,colorThresholdCounts=counts,
                medianLargeOriginal=median(a for a,_ in metrics),medianLargeAbsenceGated=median(b for _,b in metrics),
                pairedSources=len(updated),cases=updated,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(unique=len(caps),classification=unique,negative=negatives,counts=counts,
                          medians=[result["medianLargeOriginal"],result["medianLargeAbsenceGated"]]),sort_keys=True),flush=True)
if __name__=="__main__":
    main()

