"""Measure unresolved and HSC-control forced flux after predefined core exclusions."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SOURCE = BASE / "BKL046-GO9433-flusso-forzato-picchi-20261204"
PINS = {
    "verifica.py":"b7050d90a56488b6c8dd6210f5af25001c19d96e213bbdb9963965d1c78f3b46",
    "riscontro.json":"7f245666ae456fe26dc34cbbe3143f9631420862b06423d05b2a5e0fad263560",
}
MASKS = {
    "baseline": (0.0,0.0),
    "primary_1p5": (1.5,0.0),
    "primary_2p5": (2.5,0.0),
    "pair_1p5": (1.5,1.5),
}


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unexpected source anchor: {old}")
    return source.replace(old,new)


def read(name):
    raw=(SOURCE/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Changed input {name}")
    return raw


def summarize(records, variant):
    result = {}
    for kind in sorted({record["evidenceClass"] for record in records}):
        rows = [record for record in records if record["evidenceClass"]==kind]
        result[kind] = {}
        for sec in (10,340):
            entries = [item["variants"][variant] for row in rows for item in row["measurements"]
                       if item["seconds"]==sec]
            good = [item for item in entries if item["state"]=="MEASURED"]
            rates = [item["signedElectronsPerSecond"] for item in good]
            scale = [item["nominalAmpOverDiagonalError"] / item["reducedDiagonalChiSquare"]**.5 for item in good]
            result[kind][str(sec)] = dict(measured=len(good), total=len(entries),
                positive=sum(rate>0 for rate in rates), medianElectronsPerSecond=median(rates) if rates else None,
                medianReducedDiagonalChiSquare=median(item["reducedDiagonalChiSquare"] for item in good) if good else None,
                descriptiveRatioMinMax=[min(scale),max(scale)] if scale else None)
    return result


def main():
    report=Path(sys.argv[1])
    scratch=Path(sys.argv[2])
    if scratch.drive!="O:" or scratch.exists():
        raise ValueError("Scratch must be a new file on O:")
    module = read("verifica.py").decode("utf-8")
    module = replace(module,"    def fit(spec,centres,exposure):","    def fit(spec,centres,exposure,core):")
    module = replace(module,"        n=int(use.sum())",'''        for i,radius in enumerate(core):
            if radius:
                use &= distance[i] > radius*radius
        n=int(use.sum())''')
    module = replace(module,"    records=[]",'''    def variants(spec,centres,exposure):
        return dict(variants={name:fit(spec,centres,exposure,core) for name,core in MASKS.items()})

    records=[]''')
    module = replace(module,"**fit(short_data[visit][chip],centres,10)","**variants(short_data[visit][chip],centres,10)")
    module = replace(module,"**fit(images[chip],guess,340)","**variants(images[chip],guess,340)")
    start = module.index("    summary={}")
    end = module.index('\n\nif __name__=="__main__":',start)
    module = module[:start]+'''    with report.open("x", encoding="utf-8") as file:
        json.dump(records, file, allow_nan=False)
'''+module[end:]
    scope = {"__file__":str(SOURCE/"verifica.py"),"__name__":"core_sensitivity","MASKS":MASKS}
    exec(compile(module,scope["__file__"],"exec"),scope)
    old_args=sys.argv
    try:
        sys.argv=[old_args[0],str(scratch)]
        scope["main"]()
        records=json.loads(scratch.read_bytes())
    finally:
        sys.argv=old_args
        scratch.unlink(missing_ok=True)
    reference=json.loads(read("riscontro.json"))
    paired = []
    for row in records:
        clean = dict(row)
        clean["measurements"] = [dict(exposure=entry["exposure"],seconds=entry["seconds"],**entry["variants"]["baseline"])
                                 for entry in row["measurements"]]
        paired.append(clean)
    if paired!=reference["records"]:
        raise ValueError("Frozen baseline measurement changed")
    result=dict(schema="BKL046_GO9433_CORE_EXCLUSION_SENSITIVITY_V1", pins=PINS, masksPixels=MASKS,
                baselineExact=True, summary={variant:summarize(records,variant) for variant in MASKS},
                records=records, fullNoiseCovarianceQualified=False, falseSplitRateQualified=False,
                scientificClosures=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as output:
        json.dump(result,output,indent=2,sort_keys=True,allow_nan=False)
        output.write("\n")
    print(json.dumps(result["summary"],separators=(",",":")))


if __name__=="__main__":
    main()
