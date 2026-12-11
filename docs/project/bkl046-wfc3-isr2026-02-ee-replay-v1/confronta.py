from collections import defaultdict
import csv
from hashlib import sha256
from itertools import combinations
from math import log10
from pathlib import Path
import json,sys
from statistics import median,quantiles

BANDS=("F438W","F606W","F814W")
COLORS=tuple("-".join(x) for x in combinations(BANDS,2))

def sha(b):
    return sha256(b).hexdigest()
def digest(path):
    return sha(path.read_bytes())
def pin(path,expected):
    b=path.read_bytes()
    if sha(b)!=expected:
        raise ValueError(f"Input fingerprint differs: {path.name}")
    return b
def calculate(row):
    return 2500*log10(row[1]/row[0])
def color(tab):
    a={k:calculate(tab[k]) for k in BANDS}
    return {f"{x}-{y}": a[y]-a[x] for x,y in combinations(BANDS,2)}
def score(obs,pred):
    vals=[a-pred for a in obs]
    aa=list(map(abs,vals))
    return dict(n=len(vals),medianSigned=median(vals),medianAbsolute=median(aa),
                p90Absolute=quantiles(aa,n=10,method="inclusive")[8] if len(vals)>1 else None)
def revised(tab,short,long):
    return dict(tab,F814W=[short,long])

def short_field(obs,physical,operational,old,new,bounds,empirical):
    metrics={}
    for c in COLORS:
        values=[s[c] for s in obs]
        choices={"noCorrection":0,
                 "oldPhysicalChip":old[physical][c],"revisedPhysicalChip":new[physical][c],
                 "oldSTScIPlacement":old[operational][c],"revisedSTScIPlacement":new[operational][c],
                 "frozenEmpirical":empirical[c]}
        results={label:score(values,pred) for label,pred in choices.items()}
        for label,chip in (("revisedPhysicalChip",physical),("revisedSTScIPlacement",operational)):
            lo,hi=bounds[chip][c]
            mid=choices[label]
            diff=max(abs(lo-mid),abs(hi-mid))
            v=results[label]["medianAbsolute"]
            results[label]["roundingMedianAbsoluteBounds"]=[max(0,v-diff),v+diff]
        metrics[c]=results
    return metrics

def main():
    root,cal,field,standard_empirical,pair,output=map(Path,sys.argv[1:])
    spec=json.loads((root/"protocollo.json").read_bytes())
    pins=spec["pins"]
    pdf=root/"WFC3-ISR-2026-02.pdf"
    pin(pdf,spec["source"]["sha256"])
    report=json.loads(pin(cal/"riscontro.json",pins["standard"]))
    field_data=json.loads(pin(field,pins["field"]))
    standard=json.loads(pin(standard_empirical,pins["empirical"]))
    paired=json.loads(pin(pair,pins["paired"]))
    tables={}
    for chip in ("1","2"):
        values=pin(cal/f"wfc3uvis{chip}_aper_007_syn.csv",pins["csv"+chip])
        tables[chip]={r["FILTER"]:[float(r[c]) for c in spec["oldColumns"]]
                      for r in csv.DictReader(values.decode().splitlines()) if r["FILTER"] in BANDS}
    if tables!=report["table"]:
        raise ValueError("The frozen 007 table and prior measurements disagree")
    old={chip:color(table) for chip,table in tables.items()}
    new={}
    bounds={}
    band_deltas={}
    for chip,t in tables.items():
        central=spec["f814wAppendixA"][chip]["ee"]
        new[chip]=color(revised(t,*central))
        v=spec["precisionHalfUnit"]
        lower=color(revised(t,central[0]+v,central[1]-v))
        upper=color(revised(t,central[0]-v,central[1]+v))
        bounds[chip]={c:sorted((lower[c],upper[c])) for c in COLORS}
        band_deltas[chip]=dict(old007Mmag=calculate(t["F814W"]),appendixAMmag=calculate(central),
                               changeMmag=calculate(central)-calculate(t["F814W"]),
                               changeRoundingBoundsMmag=[calculate([central[0]+v,central[1]-v])-calculate(t["F814W"]),
                                                         calculate([central[0]-v,central[1]+v])-calculate(t["F814W"])])
    groups=defaultdict(list)
    std_visits=[]
    for v in report["visits"]:
        a=v["geometry"]
        physical=str(a["chip"])
        operational="1" if a["aperture"]=="UVIS1-C512A-SUB" else "2"
        for c in COLORS:
            if abs(old[physical][c]-v["predictions"]["physicalChip"][c])>=1e-9:
                raise ValueError("Legacy color prediction did not replay")
        groups[v["star"],physical,operational].append(v["observed"])
        std_visits.append(dict(star=v["star"],visit=v["visit"],geometry=a,operationalTable=operational))
    std_groups=[dict(star=star,physicalChip=p,operationalTable=o,n=len(rows),
                    metrics=short_field(rows,p,o,old,new,bounds,standard["chips"][p]["prediction"]))
                for (star,p,o),rows in sorted(groups.items())]
    cluster,=[f for f in field_data["fields"] if f["target"]=="NGC104"]
    clusters=[]
    for c in cluster["chips"]:
        p=str(c["chip"])
        rows=[r["observed"] for r in c["sourceRows"]]
        clusters.append(dict(chip=p,n=len(rows),observationalUnit="One visit for both chips",
                  metrics=short_field(rows,p,"2",old,new,bounds,standard["chips"][p]["prediction"])))
    invariance=[]
    for p,chip in paired["chips"].items():
        valid=[r for r in chip["rows"] if "differenceMmag" in r]
        for name,correction in (("legacy",old["2"]),("updated",new["2"])):
            maxdiff=max(abs((r["longColorsMmag"][c]-correction[c])-(r["shortColorsMmag"][c]-correction[c])-r["differenceMmag"][c])
                        for r in valid for c in COLORS)
            if maxdiff>1e-10:
                raise ValueError("Fixed color correction should cancel within a pair")
            invariance.append(dict(chip=p,method=name,matches=len(valid),maxChangedDifferenceMmag=maxdiff))
    if len(std_visits)!=9 or sum(c["n"] for c in clusters)!=23 or sum(c["matchedAllBands"] for c in paired["chips"].values())!=14:
        raise ValueError("Frozen cohort size changed")
    result=dict(protocolSha256=digest(root/"protocollo.json"),f814wApertureCorrectionMmag=band_deltas,
                previousColorPredictionsMmag=old,updatedColorPredictionsMmag=new,
                colorPredictionChangeMmag={chip:{c:new[chip][c]-old[chip][c] for c in COLORS} for chip in old},
                standardVisits=std_visits,standardGroups=std_groups,field47Tuc=clusters,pairedDifferenceInvariance=invariance,
                scientificClosures=0,nativeExecutions=0,independentCalibrationVerified=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
if __name__=="__main__":
    main()

