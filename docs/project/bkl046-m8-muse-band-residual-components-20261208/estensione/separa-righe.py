"""Exploratory decomposition of the line-only disagreement into Halpha and [N II]."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from misura import POLICY_PIN, analyze, metric_order, read


def main(source, producer, output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"), POLICY_PIN))
    original = json.loads(read(source, policy["sourceSha256"]))
    metrics = metric_order(read(producer, policy["producerSha256"]))
    policy = dict(policy, bandField="NB659Lines", lineField="NB659HalphaOnly")
    assert len(original["pairs"]) == policy["pairCount"]
    pairs = []
    for pair in original["pairs"]:
        assert [x["phaseArcsec"] for x in pair["grids"]] == policy["gridPhasesArcsec"]
        pairs.append(dict(left=pair["left"], right=pair["right"],
                          grids=[analyze(grid,policy,metrics) for grid in pair["grids"]]))
    report = dict(schema="BKL046_M8_MUSE_HALPHA_NII_RESIDUAL_COMPONENT_V1", pairs=pairs,
                  parentProtocolSha256=POLICY_PIN, sourceSha256=policy["sourceSha256"],
                  componentLabels=dict(band="NB659 weighted lines only", lines="Halpha", remainder="[N II] doublet"),
                  exploratory=True, independentUncertaintyCoverage=False, exactPsfMatchQualified=False,
                  absoluteCalibrationAccepted=False, scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))