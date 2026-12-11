"""Check the exact primary endpoint directly from sealed stellar rows."""
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys


def main(root):
    report_bytes=(root/"riepilogo.json").read_bytes()
    rows=(root/"misure.json").read_bytes()
    report=json.loads(report_bytes)
    assert sha256(rows).hexdigest()==report["detailsSha256"]
    metrics=json.loads(rows)
    pairs=report["fields"]
    assert len(pairs)==8 and len({f["night"] for f in pairs})==8
    assert len({run for f in pairs for run in f["runs"]})==16
    assert set(metrics)=={f["field"] for f in pairs}
    medians=[]
    for f in pairs:
        field=f["field"]
        sample=[row for row in metrics[field]["scored"] if row["ccd"]==2]
        assert len(sample)==len({row["sourceId"] for row in sample})
        assert len(sample)==f["byCCD"][1]["n"]
        if sample:
            value=median((r["fluxA"]-r["scale"]*r["fluxB"])/((r["fluxA"]+r["scale"]*r["fluxB"])/2)
                         for r in sample)
            assert value==f["byCCD"][1]["medianSignedFractionalDifference"]
        else:
            value=None
        medians.append((field,len(sample),value))
    eligible=[v for _,n,v in medians if n>=12]
    negative=sum(v<0 for v in eligible)
    assert report["eligiblePairs"]==len(eligible) and report["negativeEligiblePairs"]==negative
    assert report["evaluable"]==(len(eligible)==8)
    outcomes=list(product((0,1),repeat=8))
    critical=Fraction(sum(sum(x)>=7 for x in outcomes),len(outcomes))
    assert critical==Fraction(9,256)
    if len(eligible)==8:
        probability=Fraction(sum(sum(x)>=negative for x in outcomes),len(outcomes))
        assert float(probability)==report["oneSidedExactP"]
    else:
        assert report["oneSidedExactP"] is None
    assert report["directionalReplication"]==(len(eligible)==8 and negative>=7)
    answer=dict(reportSha256=sha256(report_bytes).hexdigest(),primaryEndpointVerified=True,
                perPair=medians,eligiblePairs=len(eligible),negativeEligiblePairs=negative,
                directionalReplication=report["directionalReplication"],
                independentEnumeration=True,scientificClosure=False)
    with (root/"verifica.json").open("x",encoding="ascii") as out:
        json.dump(answer,out,sort_keys=True,indent=2)
    print(json.dumps(answer))


if __name__=="__main__":
    main(Path(sys.argv[1]))
