"""Reconcile public WFI crowding and joint fit for source 617 in NGC 1850."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "c226561bed1b3163e4bf3a4ffceb626ffa62f73d"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v54-20261205/conoscenza.json"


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
    previous, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v53-20261205/conoscenza.json")
    injected, injection = remote("docs/project/bkl046-ngc1850-wfi-halpha-20261205/iniezioni-riscontro.json")
    crowded, crowd = remote("docs/project/bkl046-ngc1850-wfi-affollamento-617-20261205/riscontro.json")
    fit_pin, fit = remote("docs/project/bkl046-wfi-fit-congiunto-617-20261205/riscontro.json")
    fit_plan_pin, fit_plan = remote("docs/project/bkl046-wfi-fit-congiunto-617-20261205/piano.json")
    trace_pin, trace = remote("docs/project/bkl046-ngc1850-wfi-halpha-20261205/riscontro-traccia-locale.json")
    assert fit["planSha256"] == fit_plan_pin["sha256"]
    assert fit_plan["crowdingSha256"] == crowded["sha256"]
    assert fit_plan["traceSha256"] == trace_pin["sha256"]
    assert [row["id"] for row in trace["poses"]] == fit["poseOrder"]
    assert fit["poseOrder"] == [row["id"] for row in fit["inputs"]]
    companions = {row["id"]: len(row["knownHstNeighbours"]) for row in crowd["frames"]}
    assert companions == dict.fromkeys(fit["poseOrder"], 3)
    cases = fit["cases"]
    assert len(cases) == 18 and all(len(row["poses"]) == len(row["leaveOnePoseOutADU"]) == 4 for row in cases)
    shared = [row["commonAmplitudeADU"] for row in cases]
    omitted = [v for row in cases for v in row["leaveOnePoseOutADU"]]
    vif = [pose["varianceInflationGeometryOnly"] for row in cases for pose in row["poses"]]
    by_pose = [sum(row["poses"][i]["withNeighboursADU"] > 0 for row in cases) for i in range(4)]
    assert max(shared + omitted) < 0 and by_pose == [0, 12, 0, 0]
    assert not any((fit["physicalFluxCalibrated"], fit["lineIdentified"],
                    fit["independentSpectrumQualified"], crowd["independentSpectrumQualified"]))
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    knowledge["BKL046"]["ngc1850Source617IndependentReference"]["wfiCrowdingAndJointFit"] = dict(
        empiricalInjectionReportSha256=injected["sha256"],
        fixedNeighboursPerPose=3, sharedAmplitudeRangeADU=[min(shared), max(shared)],
        positiveSharedModels=0, sharedModels=len(shared), positiveLeaveOnePoseOutModels=0,
        leaveOnePoseOutModels=len(omitted), positiveModelsByPose=by_pose,
        poseOrder=fit["poseOrder"], geometricVarianceInflationRange=[min(vif), max(vif)],
        independentSpectrumQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V54", inputHeadCommit=HEAD,
                     evidence=[previous, injected, crowded, fit_pin, fit_plan_pin, trace_pin])
    raw = encoded(knowledge)
    with Path(sys.argv[1]).open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
