"""Reconcile public WFI spatial controls for source 617 in NGC 1850."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "623e857de7520d270330e7866f5f5a4dc0c18815"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v55-20261205/conoscenza.json"


def pin(path, raw):
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    return dict(path=path, gitBlob=blob, length=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def remote(path):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=20))
    raw = base64.b64decode(item["content"])
    record = pin(path, raw)
    if (item["path"], item["size"], item["sha"]) != (path, record["length"], record["gitBlob"]):
        raise ValueError(f"{path}: GitHub readback differs")
    return record, json.loads(raw)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def main():
    previous, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v54-20261205/conoscenza.json")
    joint, fit = remote("docs/project/bkl046-wfi-fit-congiunto-617-20261205/riscontro.json")
    prefix = "docs/project/bkl046-wfi-controlli-fit-617-20261205"
    plan_pin, plan = remote(f"{prefix}/piano-controlli.json")
    controls_pin, controls = remote(f"{prefix}/riscontro.json")
    assert plan["fitResultSha256"] == joint["sha256"]
    assert controls["planSha256"] == plan_pin["sha256"]
    assert controls["poseOrder"] == fit["poseOrder"]
    cases = controls["cases"]
    assert len(cases) == controls["targetFitsExactlyReplayed"] == 18
    assert len(controls["controlEastNorthArcsec"]) == 48 and not controls["overlapWithinPose"]
    pairs = list(zip(cases,fit["cases"],strict=True))
    assert all(r["targetADU"] == f["commonAmplitudeADU"] for r,f in pairs)
    for row in cases:
        target = row["targetADU"]
        data = row["controlsADU"]
        assert row["rankDenominator"] == len(data)+1 == 49
        assert row["targetLowerRankNumerator"] == 1+sum(d<=target for d in data)
        assert row["targetUpperRankNumerator"] == 1+sum(d>=target for d in data)
        assert row["positiveControls"] == sum(d>0 for d in data)
        for value in row["analyticalInjections"]:
            level = value["levelADU"]
            thresholds = [max(0,*data[:i],*data[i+1:]) for i in range(len(data))]
            assert value["controlExceedances"] == sum(d+level>th for d,th in zip(data,thresholds))
            assert value["targetExceedsAllControlsAndZero"] == (target+level>max(0,*data))
    assert not controls["independentSpectrumQualified"] and not controls["statisticalDetectionLimitQualified"]
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    levels = {}
    for value in plan["injectedAdU"]:
        rows = [next(x for x in row["analyticalInjections"] if x["levelADU"]==value) for row in cases]
        counts = [r["controlExceedances"] for r in rows]
        levels[str(value)] = dict(controlExceedanceCountRange=[min(counts),max(counts)],
            targetExceedanceModels=sum(r["targetExceedsAllControlsAndZero"] for r in rows))
    ranks = [r["targetLowerRankNumerator"] for r in cases]
    knowledge["BKL046"]["ngc1850Source617IndependentReference"]["wfiSpatialControls"] = dict(
        controlsPerPose=48, nonoverlappingWithinPose=True, exactSciencePositionReplayModels=18,
        targetLowerRankNumeratorRange=[min(ranks),max(ranks)], rankDenominator=49,
        analyticalTemplateInjectionsADU=levels, empiricalRanksInterpretedAsProbability=False,
        statisticalDetectionLimitQualified=False, independentSpectrumQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V55", inputHeadCommit=HEAD,
                     evidence=[previous,joint,plan_pin,controls_pin])
    raw = encoded(knowledge)
    with Path(sys.argv[1]).open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
