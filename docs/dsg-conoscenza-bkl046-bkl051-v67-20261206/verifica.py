"""Bind the historical flat and synthetic F06 time controls to project status."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "2d6d5223583995ea5490ff87c840fd497eae452c"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v67-20261206/conoscenza.json"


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


def cases(items,key):
    return [case for session in items for case in key(session) if case["exclusions"]==2]


def main(directory):
    matrix_pin,matrix=remote("docs/project/bkl046-matrice-chiusura-riscontri-v30-20261206/matrice.json")
    previous,knowledge=remote("docs/dsg-conoscenza-bkl046-bkl051-v66-20261206/conoscenza.json")
    assert matrix_pin["sha256"]=="ac274fef56c53dbedd702ccdcd2022a4cf7192953838f5be3fd9a0e747516bf0"
    assert previous["sha256"]=="dd8ddfd4ac6803f2ea3fcb2b3a8ff2e4c60c29a5086b07fb4dff757e9707c5db"
    assert matrix["latestKnowledgeReconciliation"]==previous
    specs=(
        ("profilo-trasferimento-disgiunto","a0a2845825775faca8b769af2464a394d60fa6c847e5a06221a6ed48d3cd5c5d"),
        ("profilo-modi-spaziali","26390fdd936aeecbb6c2d5bb02164cd4c54f172111905172832a3efe9b146cba"),
        ("proiezione-deriva-temporale-336","0749da2c8b34823daa861be4ac3fbef9b0237ff9c395084a049350057f261d8e"),
        ("contrasti-aggiustati-tempo-336","5251b70b7375b70ce31ac1d49fbaba10cc0f5042c7bf06d8e33d60e2d53c1331"),
        ("contrasti-tempo-esclusioni-336","05058520f071c1af1ffbec70da728fb147e955e9ebe423e6baa0ad16839cc67b"),
        ("contrasti-tempo-modelli-parziali-336","8c127e8718fbede4a8a4513d581addbb23ea81d0c8430da3efd710746712459b"),
    )
    refs=[]
    values=[]
    for folder,digest in specs:
        ref,value=remote(f"docs/project/bkl051-f06-{folder}-20261206/riscontro.json")
        assert ref["sha256"]==digest
        refs.append(ref)
        values.append(value)
    flat,modes,projection,adjusted,missing,partial=values
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"])==(7,25,19,0,0)
    assert not knowledge["establishedScientificClosuresByTheseRecords"] and not knowledge["BKL051"]["canonicalAdmission"]
    assert modes["priorTransferSha256"]==refs[0]["sha256"]
    assert adjusted["priorProjectionSha256"]==refs[2]["sha256"]
    assert missing["priorAdjustmentSha256"]==refs[3]["sha256"]
    assert partial["priorExclusionsSha256"]==refs[4]["sha256"]
    assert not any(v["productionQualified"] for v in values)
    assert flat["observedFlatFiles"]==modes["observedFlatFiles"]==16
    assert flat["observedDarkFiles"]==modes["observedDarkFiles"]==20
    assert not flat["physicalMonitorUsed"] and not modes["physicalMonitorUsed"]
    assert all(not d["physicalAcquisitionRead"] and d["usesSyntheticClock"] for d in values[2:])
    mode_summary={}
    for group,others in zip(modes["byFilter"],flat["byFilter"],strict=True):
        assert group["filter"]==others["filter"] and group["pairs"]==others["pairs"]
        mode_summary[group["filter"]]={
            "full":others["improvesBothDirections"],
            **{name:value["improvesBothDirections"] for name,value in group["modes"].items()},
        }
    assert mode_summary["Blu"]["rows"]==48 and mode_summary["Blu"]["full"]==2
    aliases=[
        p["projections"]["quadraticElapsedAtFirstResponse"]["maxAbs"] for p in projection["profiles"]
    ]
    baseline=cases(missing["sessions"],lambda row:row["models"]["unadjusted"]["cases"])
    all_terms=cases(missing["sessions"],lambda row:row["models"]["threeTimeTerms"]["cases"])
    assert sum(c["scenarios"] for c in baseline)==1104 and sum(c["casesWithLoss"] for c in baseline)==2
    assert sum(c["casesWithLoss"] for c in all_terms)==2
    comparisons={}
    for name in partial["sessions"][0]["variants"]:
        summary=cases(partial["sessions"],lambda row:row["variants"][name]["varianceAndEstimability"]["cases"])
        inherited=[r for row in partial["sessions"] for r in row["variants"][name]["leakage"] if r["exclusions"]==2]
        assert sum(r["casesWithLoss"] for r in summary)==2
        comparisons[name]={
            "maximumFactorVsSameCompleteModel":max(r["maxFiniteVarianceFactorSameModel"] for r in summary),
            "maximumResidualDriftProjection":max(max(r["largestAbsoluteRemainingProjection"].values()) for r in inherited),
        }
    maximum=lambda items:max(c["maxFiniteVarianceFactorSameModel"] for c in items)
    knowledge["BKL051"]["f06HistoricalSpatialModeTransfer"]=dict(
        archiveFlatCount=16,archiveDarkCount=20,assignmentsPerFilter=120,
        bidirectionalImprovementCounts=mode_summary,physicalMonitorUsed=False,evidence=refs[:2])
    knowledge["BKL051"]["f06SyntheticTimeAndResponseLoss"]=dict(
        casesWithTwoMissingPerDesign=1104,
        unadjustedMaximum=maximum(baseline),allTimeTermsMaximum=maximum(all_terms),
        worstUnadjustedQuadraticProjection=max(aliases),partialModels=comparisons,
        evidence=refs[2:],frozenPlanChanged=False,physicalTimesVerified=False,productionQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V67",inputHeadCommit=HEAD,
                     annexedClosureMatrix=matrix_pin,evidence=[matrix_pin,previous,*refs])
    directory.mkdir()
    with (directory/"conoscenza.json").open("xb") as file:
        raw=encoded(knowledge)
        file.write(raw)
    print("conoscenza.json",hashlib.sha256(raw).hexdigest())


if __name__=="__main__":
    main(Path(sys.argv[1]))
