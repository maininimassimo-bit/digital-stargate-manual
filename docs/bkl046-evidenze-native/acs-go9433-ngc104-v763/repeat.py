from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

base, match_file, out, packages, pam_dir, engine_file, baseline_file, exposure_headers, extras_dir = map(Path,sys.argv[1:])
def pinned(path, digest):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"{path.name} pin mismatch")
    return data

engine=pinned(engine_file,"2130da9dd4f42a0911ca1369203c583a4608bcd0a03a9bb6de11ce6e27161285").decode()
baseline=json.loads(pinned(baseline_file,"4d8edb3dc8ac871446fc1383db8514eb098f7b371a555e1d66fbdf76e8fd2b7c"))
separator="\none,reg1=visit("
if engine.count(separator)!=1:
    raise ValueError("Pinned engine boundary absent")
declarations=engine.split(separator)[0]
sys.argv=[str(engine_file),str(base),str(match_file),str(out),str(packages),str(pam_dir)]
namespace={"__name__":"fixed_engine"}
exec(compile(declarations,str(engine_file),"exec"),namespace)
np=namespace["np"]
inputs=json.loads(exposure_headers.read_bytes())
header_pins={x["root"]:x for x in inputs["exposures"]}
new=json.loads((extras_dir/"fits-manifest.json").read_bytes())
selected={
    "visit01":("j6mf01b0q","first","sourceExtension",("j6mf01bbq","j6mf01bdq")),
    "visit95":("j6mf95l3q","second","targetExtension",("j6mf95l8q","j6mf95laq")),
}
expected={root for spec in selected.values() for root in spec[3]}
if len(new)!=4 or {r["root"] for r in new}!=expected:
    raise ValueError("Unexpected extra exposures")
for item in new:
    root=item["root"]
    header=header_pins[root]
    if header["sha256"]!=item["prefixSha256"] or header["url"]!=item["url"] or item["file"]!=f"{root}_flt.fits":
        raise ValueError(f"{root} extra manifest disagrees with catalog")
    path=extras_dir/item["file"]
    with path.open("rb") as stream:
        if sha256(stream.read(28800)).hexdigest()!=header["sha256"]:
            raise ValueError(f"{root} extra prefix changed")
    namespace["manifest"][root]=item | {"file":str(path.resolve())}

cohort={r["sourceOrdinal"]:r for r in baseline["sources"]
        if all(r[v]["status"]=="SATURATED_CORE" for v in selected)
        and all(p["relativeCoreFlux"]<.01 for v in selected for p in r[v]["neighbourPeaks"])}
if len(cohort)!=59:
    raise ValueError("Fixed cohort differs")
registrations={}
results={}
for v,(short,pos,chip,longs) in selected.items():
    for long in longs:
        measurements,registration=namespace["visit"](short,long,pos,chip)
        registrations[long]=registration
        results[long]={i:measurements[i] for i in cohort}

def p90(values):
    return float(np.quantile(values,.9)) if len(values) else None

stats={}
for v,(_,_,_,longs) in selected.items():
    for root in longs:
        rows=results[root]
        ratios=[r["ratioNormalized"] for r in rows.values() if r["status"]=="SATURATED_CORE"]
        stats[root]={"statusCounts":dict(Counter(r["status"] for r in rows.values())),
                     "p90DeviationFromOne":p90([abs(r-1) for r in ratios]),
                     "p90DeviationFromBaseline":p90([abs(r["ratioNormalized"]-cohort[i][v]["ratioNormalized"])
                         for i,r in rows.items() if r["status"]=="SATURATED_CORE"])}
    a,b=longs
    common=[i for i in cohort if results[a][i]["status"]==results[b][i]["status"]=="SATURATED_CORE"]
    stats[v]={"bothExtras":len(common),"p90DifferenceBetweenMatchedOffsetFrames":p90([
        abs(results[a][i]["ratioNormalized"]-results[b][i]["ratioNormalized"]) for i in common])}

common=[i for i in cohort if all(result[i]["status"]=="SATURATED_CORE" for result in results.values())]
spreads=[]
for i in common:
    values=[cohort[i][v]["ratioNormalized"] for v in selected]+[data[i]["ratioNormalized"] for data in results.values()]
    spreads.append(max(values)-min(values))
report={"cohortSize":len(cohort),"additionalFrames":new,"registration":registrations,"summary":stats,
        "retainedOnAllSixLongFrames":len(common),"allSixP90Range":p90(spreads),
        "sources":results,"scientificClosures":0,
        "scope":"Two additional long frames per visit. Within a visit, every long-frame comparison shares the same short-frame denominator."}
(out/"repeat-ledger.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"summary":stats,"retainedOnAllSixLongFrames":len(common),"allSixP90Range":p90(spreads)}))