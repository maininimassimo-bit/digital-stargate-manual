"""Check M42 green-band transfer against independently measured APASS B and V."""
import csv
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
from statistics import median
import sys

PINS={
    "gaia":"6768a871e92c1a74e1517e90ca42f0f445bf1e8f9f7e3d19f335357c9e62b46f",
    "cohort":"00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676",
    "apass_xmatch":"704d11d15cb75161e6bfa8a6920b494747f5ccb8bb7481b662034bca56d0b112",
    "ps1_xmatch":"cf30995e94c88edf358074fd81ad49837b21a402ad46968e646e6c9b3038c53a",
    "apass":"8615b4cb4c30f74b566bd72de54a0dab7fb605a813b28a9607a6e110c40ab1d9",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Pin differs for {name}")
    return raw.decode("utf-8-sig")


def quantile(values,fraction):
    values=sorted(values)
    index=(len(values)-1)*fraction
    k=int(index)
    return values[k]+(values[min(k+1,len(values)-1)]-values[k])*(index-k)


def stars(text):
    lines=[line for line in text.splitlines() if line and not line.startswith("#")]
    if lines[0].split("\t")!=["RAJ2000","DEJ2000","nobs","mobs","Bmag","e_Bmag","Vmag","e_Vmag"]:
        raise ValueError("Unexpected APASS columns")
    return [tuple(float(value) if value.strip() else None for value in line.split("\t"))
            for line in lines[3:] if line.strip()]


def separation(a,b,x,y):
    # The decision radii are under a few arcseconds. The haversine retains precision here.
    ra,dec,dra,ddec=map(math.radians,(a,b,x-a,y-b))
    h=math.sin(ddec/2)**2+math.cos(dec)*math.cos(dec+ddec)*math.sin(dra/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,h))))*3600


def summary(train,test):
    if len(train)<5 or len(test)<5:
        return {"train":len(train),"held":len(test),"status":"INSUFFICIENT_COHORT"}
    color_median=median(s[0] for s in train)
    limit=(min(s[0] for s in train),max(s[0] for s in train))
    held=[s for s in test if limit[0]<=s[0]<=limit[1]]
    if len(held)<5:
        return {"train":len(train),"held":len(test),"heldInsideColorRange":len(held),
                "status":"INSUFFICIENT_IN_RANGE"}
    zero=median(s[1] for s in train)
    slope=median((y2-y1)/(x2-x1) for i,(x1,y1) in enumerate(train) for x2,y2 in train[:i]
                 if abs(x2-x1)>.05)
    baseline=median(y-slope*(x-color_median) for x,y in train)
    return {"train":len(train),"held":len(test),"heldInsideColorRange":len(held),
            "heldP90AbsoluteVResidualFixedMag":quantile([abs(y-zero) for x,y in held],.9),
            "heldP90AbsoluteVResidualColorTermMag":quantile([abs(y-baseline-slope*(x-color_median)) for x,y in held],.9),
            "fittedColorTerm":slope}


def main():
    directory,source,output=map(Path,sys.argv[1:])
    gaia={row["source_id"]:row for row in csv.DictReader(StringIO(pinned(source/"gaia-dr3-orion-cone.csv","gaia")))}
    c=json.loads(pinned(source/"dettaglio-fotometria-gaia.json","cohort"))
    if c["axes"]!=["source","frame","rawOrDark","radius","greenPhase"]:
        raise ValueError("Unexpected measured flux axes")
    matches={name:list(csv.DictReader(StringIO(pinned(directory/file,name)))) for name,file in
             (("apass_xmatch","apassdr9.csv"),("ps1_xmatch","panstarrs1.csv"))}
    catalog=stars(pinned(directory/"apass-cone.tsv","apass"))
    ap={row["source_id"]:row for row in matches["apass_xmatch"]}
    rows=[]
    funnel=dict(uniqueGaiaCrossmatch=0,isolatedOnSky=0,separationConsistent=0,completePhotometry=0,photometryAccepted=0)
    for i,sourceid in enumerate(c["sourceIds"]):
        match=ap.get(sourceid)
        if not match or (match["number_of_neighbours"],match["number_of_mates"])!=("1","0"):
            continue
        funnel["uniqueGaiaCrossmatch"]+=1
        coords=gaia[sourceid]
        ra,dec=float(coords["ra"]),float(coords["dec"])
        nearby=sorted((separation(ra,dec,row[0],row[1]),j) for j,row in enumerate(catalog)
                      if abs(ra-row[0])<.003 and abs(dec-row[1])<.003)
        if not nearby or nearby[0][0]>1.5 or (len(nearby)>1 and nearby[1][0]<3):
            continue
        funnel["isolatedOnSky"]+=1
        recorded_distance=float(match["angular_distance"])
        if abs(nearby[0][0]-recorded_distance)>1:
            continue
        funnel["separationConsistent"]+=1
        _,j=nearby[0]
        _,_,nobs,_,b,be,v,ve=catalog[j]
        if any(value is None for value in (b,be,v,ve)):
            continue
        funnel["completePhotometry"]+=1
        if nobs<3 or not (0<be<=.05 and 0<ve<=.05):
            continue
        funnel["photometryAccepted"]+=1
        phases=[sum(frame[1][1])/2 for frame in c["fluxNativeADU"][i]]
        if min(phases)<=0:
            continue
        rows.append((j,c["trainingMask"][i],(b-v,v+2.5*math.log10(median(phases))),nearby[0][0]))
    if len({r[0] for r in rows})!=len(rows):
        raise ValueError("Duplicate catalogue match")
    results={}
    for radius in (1,1.5):
        usable=[r for r in rows if r[3]<=radius]
        results[str(radius)]=summary([r[2] for r in usable if r[1]],[r[2] for r in usable if not r[1]])
    findings={"catalogRows":len(catalog),"apassAttrition":funnel,"inputPins":PINS,"cohortSources":len(c["sourceIds"]),
              "officialApassMatches":len(matches["apass_xmatch"]),"officialPs1Matches":len(matches["ps1_xmatch"]),
              "ps1WithinOneArcsec":sum(float(r["angular_distance"])<=1 for r in matches["ps1_xmatch"]),
              "acceptanceRadiiArcsec":results,"externalBand":"Johnson V","detectorBand":"average of two green phases",
              "epochPropagationApplied":False,"passbandEquivalenceEstablished":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(findings,indent=2,sort_keys=True,allow_nan=False),file=out)


if __name__=="__main__":
    main()