"""Reconcile recorded trail charge with the conditional exposure-scaled A8 reference."""

from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT=Path(__file__).resolve().parent
PLAN="5f6c4e5d8843495ab86d020d1d9fe635ea4b623f7aecbd0f5c39b589bf075230"
TRAIL="723ac490fa92bfc36460ed4e8d32980a38ad4c67b2c4c962465ea1bf759a5aa9"
A8="d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
KEYS={"component":"allRecordedElectrons","only256":"only256RecordedElectrons"}


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def compare(counts,measurement):
    if measurement["status"]!="measured" or measurement["electrons"]<=0:
        raise ValueError("A8 reference not qualified")
    scaled=340*measurement["electrons"]
    relative=measurement["conditionalSigmaElectrons"]/measurement["electrons"]
    ratios={model:{name:row[key]/scaled for name,key in KEYS.items()} for model,row in counts.items()}
    return {"conditionallyExpectedElectrons":scaled,"countToScaledA8":ratios,
            "primaryRatioSigmaFromA8Only":{name:value*relative for name,value in ratios["primary"].items()},
            "backgroundSensitivityRangeNotConfidenceInterval":{
                name:[min(row[name] for row in ratios.values()),max(row[name] for row in ratios.values())]
                for name in KEYS}}


def main(output):
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    long_dir=ROOT.parent/"BKL046-GO9433-Scie-Fondo-Bilaterale-20261210"
    short_dir=ROOT.parent/"BKL046-GO9433-A8-Fotometria-20261210"
    long_raw=checked(long_dir/"riscontro.json",TRAIL)
    short_raw=checked(short_dir/"riscontro-0.json",A8)
    if long_raw!=(long_dir/"replica.json").read_bytes() or short_raw!=(short_dir/"riscontro-1.json").read_bytes():
        raise ValueError("Physical replay inconsistent")
    photo=json.loads(short_raw)
    short={row["ordinal"]:row for row in photo["rows"]}
    if not photo["sameA8Peak1079And1152"] or photo["fluxRecoveryValidated"] or len(short)!=4:
        raise ValueError("A8 result differs")
    rows=[]
    all_counts={}
    for row in json.loads(long_raw)["observations"]:
        ordinal=row["ordinal"]
        primary,=[item for item in row["countDiagnostic"] if item["flankGap"]==10]
        alterations,=[item for item in row["backgroundAlternatives"] if item["gap"]==10]
        if primary["status"]!="DIAGNOSTIC_COUNTS_ONLY" or alterations["status"]!=primary["status"]:
            raise ValueError("Unexpected trail status")
        counts={"primary":primary,**alterations["backgroundModels"]}
        all_counts[ordinal]=counts
        apertures=short[ordinal]["apertures"]
        radii=("5","9") if ordinal==284 else ("5",)
        rows.append({"visit":row["visit"],"ordinal":ordinal,"peakA8":short[ordinal]["peakXY"],
                     "apertures":{radius:compare(counts,apertures[radius]) for radius in radii}})
    first,second=(all_counts[ordinal] for ordinal in (1079,1152))
    if short[1079]["apertures"]["5"]!=short[1152]["apertures"]["5"]:
        raise ValueError("Shared reference photometry differs")
    repeat={model:{name:second[model][key]/counts[key] for name,key in KEYS.items()}
            for model,counts in first.items()}
    report={"schema":"BKL046_GO9433_A8_TRAIL_CHARGE_CONDITIONAL_V1","protocolSha256":PLAN,
            "trailSha256":TRAIL,"a8PhotometrySha256":A8,"conditionalTimeScale":340,
            "rows":rows,"sameA8PeakSecondVisitToFirstCounts":repeat,
            "independentA8ErrorsForSamePeak":False,"physicalRecoveryValidated":False,
            "nativeExecutions":0,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["ordinal"],[(r,v["countToScaledA8"]["primary"],
                                v["backgroundSensitivityRangeNotConfidenceInterval"]["component"])
                               for r,v in row["apertures"].items()])
    print("repeat",repeat)


if __name__=="__main__":
    main(Path(sys.argv[1]))
