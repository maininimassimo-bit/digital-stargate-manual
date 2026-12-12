"""Verify the historical BackgroundNeutralization report sequence."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

CAPSULE = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
REPORTS = (
 (305,"Protocollo-BackgroundNeutralization-RGB-v1.json","29c58ecd364efe39ec99a3201969c2c32a9927ec14a21df93c87e9a057c4d6c6"),
 (306,"Studio-BackgroundNeutralization-RGB-v1.json","466212587d3f9d7743b761e5f88568731ce44d73e3391dacf7614fc2c9dad3ac"),
 (307,"Verifica-BackgroundNeutralization-RGB-v1.json","fe31c2081672d83ad935986b3891cefa6fe0d7611f0cdd0cc64034e57ed6733b"),
 (308,"Verifica-riproduzione-BackgroundNeutralization-RGB-v1.json","6c6ddd8fa94ce547c3d17775fcd11a90ad236f9d3ea6fd90f6a5a5f430fa7b6b"),
 (309,"Protocollo-BackgroundNeutralization-statistiche-v1.json","bfbfa24d24c57b56e7e0389c7392fdfe93ca26448871c2d24ae34e32bea912d7"),
 (310,"Studio-BackgroundNeutralization-statistiche-v1.json","479a34e3a938a7dd60eabb2ae8d8a004c506f2bbc88a161f9e207cb11b201434"),
 (311,"Verifica-BackgroundNeutralization-statistiche-v1.json","91f747170854af2a300801e09349ccd951ee1d645e97b674087c3ca7c4c020d4"),
 (312,"Verifica-riproduzione-BackgroundNeutralization-statistiche-v1.json","b4884b518023b6730fbd768cc919f574326e6632e401306d9e9dc74023a9a704"),
 (313,"Protocollo-BackgroundNeutralization-soglie-v1.json","2e2bec1f10b3031b9f5c72f6515da932b2e51ce24e393ff223d365a5f09f13d3"),
 (314,"Studio-BackgroundNeutralization-soglie-v1.json","9e8045f058e7d675468878d5f613f40101d85865f348e113cfd6eb0d56982a62"),
 (315,"Verifica-BackgroundNeutralization-soglie-v1.json","b475c2d47d816431a5c97878eadc2e41180a942ab7ee82227b779eb033bd4652"),
 (316,"Verifica-riproduzione-BackgroundNeutralization-soglie-v1.json","f45627d90a72fde51c9d790bb72818a5f898215cebeea59978da6ebc8297302f"),
)
PRIVATE_PATH = re.compile(rb'"(?:[A-Za-z]:(?:\\\\|/)|\\\\\\\\)')
MAIL = re.compile(rb'[A-Za-z0-9._+-]{1,64}@[A-Za-z0-9-]{1,63}\.[A-Za-z]{2,12}')


def store(path,value):
    if not path.exists():
        with path.open("xb") as f:
            f.write(value)
    if path.read_bytes()!=value:
        raise ValueError(f"Readback differs: {path.name}")


def load(root,capsule):
    if capsule:
        with capsule.open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=CAPSULE:
                raise ValueError("Archive pin differs")
        with ZipFile(capsule) as z:
            index = {x["ordinal"]:x for x in json.loads(z.read("manifest.json"))["reports"]}
            for number,leaf,pin in REPORTS:
                if index[number]["filename"]!=leaf or index[number]["sha256"]!=pin:
                    raise ValueError("Ordinal mapping differs")
                value = z.read(f"objects/{pin}.json")
                if sha256(value).hexdigest()!=pin or PRIVATE_PATH.search(value) or MAIL.search(value):
                    raise ValueError(f"Unexpected historical bytes: {leaf}")
                store(root/leaf,value)
    result = {}
    for number,leaf,pin in REPORTS:
        value = (root/leaf).read_bytes()
        if sha256(value).hexdigest()!=pin:
            raise ValueError(f"Original bytes differ: {leaf}")
        result[number] = json.loads(value)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capsule",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    records = load(root,args.capsule)
    pins = {n:pin for n,_,pin in REPORTS}
    studies = [records[n] for n in (306,310,314)]
    for n,r in zip((305,309,313),studies,strict=True):
        if r["protocolSha256"]!=pins[n] or r["build"]!=1706 or r["completeStudy"]:
            raise ValueError("Unexpected historical build, baseline or protocol")
    rgb,stat,bounds = studies
    if (records[309]["parentReceiptSha256"]!=rgb["receiptSha256"]
            or records[313]["parentReceiptSha256"]!=stat["receiptSha256"]):
        raise ValueError("Historical receipt chain differs")
    if any(records[n]["secondNativeRun"] for n in (308,312,316)):
        raise ValueError("Unexpected extra native run")
    counts = [len(r["outcomes"]) for r in studies]
    if counts!=[20,14,6] or any(r["nativeCases"]!=n for r,n in zip(studies,counts,strict=True)):
        raise ValueError("Historical cases differ")
    if any(r["reopenedPixelDifference"]!=0 for r in rgb["outcomes"]) or not all(
            r["exactReopen"] for s in (stat,bounds) for r in s["outcomes"]):
        raise ValueError("Saved reopen count differs")
    empty = rgb["emptyEligibleReferenceCases"]
    if len(empty)!=4 or not all(r["successfulReturn"] and r["documentedBoundsEligibleSamplesPerChannel"]==[0,0,0] for r in empty):
        raise ValueError("Empty reference scope differs")
    modified = [r["mode"] for r in empty if r["pixelChange"]>records[305]["computationalPixelTolerance"]]
    fraction = [r for r in stat["outcomes"] if r["caseID"].startswith("fraction_")]
    medians = sum(r["medianCandidateMatches"] for r in fraction)
    arithmetic_misses = sum(not r["arithmeticCandidateMatches"] for r in fraction)
    if (medians,arithmetic_misses)!=(stat["fractionMedianCompatibleCases"],stat["fractionArithmeticIncompatibleCases"]):
        raise ValueError("Reference hypotheses differ")

    fixture = records[313]["sameReferenceValue"]
    tol = records[313]["computationalTolerance"]
    threshold = {}
    for c in bounds["outcomes"]:
        lower,upper = (c["parameters"][k] for k in ("backgroundLow","backgroundHigh"))
        exclusive = fixture if lower<fixture<upper else 0
        inclusive_upper = fixture if lower<fixture<=upper else 0
        observed = c["effectiveAdditiveBackground"]
        if max(abs(x-exclusive) for x in observed)>tol:
            raise ValueError("Historical threshold diagnostic differs")
        threshold[c["caseID"]] = {"lower":lower,"upper":upper,
          "additiveBackground":observed,"inclusiveUpperCandidateMatches":all(abs(x-inclusive_upper)<=tol for x in observed)}
    if threshold["upper_equal"]["inclusiveUpperCandidateMatches"] or bounds["pixelMembershipDirectlyObserved"]:
        raise ValueError("Upper equality diagnostic differs")
    output = {"schema":"BKL046-historical-background-neutralization-v1","historicalOrdinalBase":0,
              "archiveSha256":CAPSULE,"reports":[{"ordinal":n,"file":leaf,"sha256":pin} for n,leaf,pin in REPORTS],
              "historicalBuild":1706,"historicalOutcomeRows":sum(counts),"outcomeCounts":counts,
              "emptyReferenceModesChangingPixels":modified,
              "medianCompatibleFractionCases":medians,"arithmeticIncompatibleFractionCases":arithmetic_misses,
              "threshold":threshold,"archivedPixelArraysRecomputedThisTurn":False,
              "effectiveBehaviorLimitedToHistoricalFixture":True,"nativeCalls":0,"scientificClosures":0}
    out = (json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    store(root/"riscontro-v591.json",out)
    print(json.dumps({"sha256":sha256(out).hexdigest(),"reports":len(REPORTS),"outcomes":sum(counts),"threshold":threshold}))


if __name__ == "__main__":
    main()
