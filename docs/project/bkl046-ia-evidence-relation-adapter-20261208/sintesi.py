"""Audit paired decisions and retain all failures under the fixed roster."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(report, output):
    raw=report.read_bytes()
    source=json.loads(raw)
    assert source["schema"]=="BKL046_LOCAL_RELATION_ADAPTER_COMPARISON_V1"
    assert all(source[key]==0 for key in ("independentConfirmatoryUnits","paidProviderCalls",
                                          "nativeExecutions","scientificClosures"))
    rows=source["replies"]
    grouped={(row["case"],row["seed"],row["arm"]):row for row in rows}
    assert len(grouped)==len(rows)==72
    confusion={}
    for arm in ("structured","sentence"):
        matrix=Counter((row["expected"],row["decision"] or "INVALID") for row in rows if row["arm"]==arm)
        confusion[arm]={truth:{observed:matrix[truth,observed] for observed in ("YES","NO","UNKNOWN","INVALID")}
                        for truth in ("YES","NO","UNKNOWN")}
        assert all(sum(counts.values())==12 for counts in confusion[arm].values())

    directions=Counter()
    changed_cases=set()
    for principal in source["pairs"]:
        case,seed=principal["case"],principal["seed"]
        a,b=(grouped[case,seed,arm] for arm in ("structured","sentence"))
        assert a["expected"]==b["expected"] and (a["left"],a["right"])==(b["left"],b["right"])
        assert a["promptSha256"]!=b["promptSha256"]
        if a["decision"]!=b["decision"]:
            changed_cases.add(case)
        directions[str(a["decision"]==a["expected"])+"/"+str(b["decision"]==b["expected"])]+=1
    assert sum(directions.values())==36
    results=dict(reportSha256=sha256(raw).hexdigest(),confusion=confusion,changedCases=sorted(changed_cases),
                 changedPairedDecisions=sum(row["labelChanged"] for row in source["pairs"]),
                 pairedCorrectness=dict(directions),sourceCases=12,replicatedSeedsPerCase=3,
                 productionRiskEstimated=False)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(results,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
