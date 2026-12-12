from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).parent
PREVIOUS = Path("O:/BKL046-DECam-XP-esterno-indipendente-v296")

def pinned(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path}")
    return raw

def summarize(values):
    absolute = list(map(abs, values))
    return {"count":len(absolute), "medianAbsoluteMag":statistics.median(absolute), "maxAbsoluteMag":max(absolute)}

plan = json.loads(pinned(ROOT/"protocollo.json","f49cf01d2b9b15773d8bc11e59a3476cf046826ad5e62238bd24cff0a6456866"))
prev = json.loads(pinned(PREVIOUS/"riscontro.json",plan["previousReportSha256"]))
code_path = PREVIOUS/"calcola.py"
code = pinned(code_path,"dd18283ea81b9b9c133d74004e83cf15dc8f87346a5192af2827f51668be4cf1").decode().split("\np = prior/",1)
if len(code) != 2:
    raise ValueError("Pinned synthesis boundary missing")
scope = {"__file__":str(code_path),"__name__":"pinned_synthesis"}
exec(compile(code[0],str(code_path),"exec"),scope)

results = {}
for field, group in scope["frozen"]["fields"].items():
    phot = prev["fields"][field]["visits"]
    visits = group["visits"]
    ccd = {str(r[c]):r["ccd"] for r in group["pairs"] for c in ("blue","red")}
    complete = sorted(set.intersection(*(set(phot[v]["methods"]["referenceAtmosphere"]["pooled"]["residualsMag"]) for v in visits)))
    if len(complete) != prev["fields"][field]["complete"]:
        raise ValueError("Cohort mismatch")
    by_ccd = {}
    for chip in sorted({ccd[s] for s in complete}):
        stars = [s for s in complete if ccd[s] == chip]
        if len(stars)<2:
            by_ccd[chip]={"stars":len(stars),"pairs":0}
            continue
        observed, external = {}, {}
        synthetic = {s:scope["synthesis"]["results"][s]["referenceAtmosphere"]["syntheticPhotonFlux"] for s in stars}
        for v in visits:
            observed[v], external[v] = {}, {}
            for a,b in combinations(stars,2):
                key=f"{a}/{b}"
                m=phot[v]["measurements"]
                observed[v][key]=-2.5*math.log10(m[a]["flux"]/m[b]["flux"])
                external[v][key]=observed[v][key]+2.5*math.log10(synthetic[a]/synthetic[b])
        comparisons = {}
        for first,second in combinations(visits,2):
            values={k:x-observed[first][k] for k,x in observed[second].items()}
            if not all(math.isclose(x,external[second][k]-external[first][k],abs_tol=1e-12) for k,x in values.items()):
                raise ValueError("Gaia cancellation failed")
            row={"summary":summarize(values.values()),"valuesMag":values}
            if chip == "S12" and len(stars)>=3:
                triples=[max(abs(values[f"{a}/{b}"]) for a,b in combinations(triple,2)) for triple in combinations(stars,3)]
                row["allTripleMaxima"]={"count":len(triples),"rangeMag":[min(triples),max(triples)]}
            comparisons[f"{first}/{second}"]=row
        by_ccd[chip]={"stars":len(stars),"pairs":math.comb(len(stars),2),
            "externalByVisit":{v:summarize(values.values()) for v,values in external.items()},
            "doubleDifference":comparisons}
    results[field]=by_ccd
report={"schema":plan["schema"],"fields":results,"scientificClosures":0}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
