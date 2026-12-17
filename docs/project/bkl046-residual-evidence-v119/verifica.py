from collections import defaultdict
from hashlib import sha256
import json
from math import isclose,sqrt
from pathlib import Path
from statistics import median,mean
import sys


def main(root):
    report=(root/"riepilogo.json").read_bytes()
    rows=(root/"predizioni.json").read_bytes()
    assert report==(root/"replay"/"riepilogo.json").read_bytes()
    assert rows==(root/"replay"/"predizioni.json").read_bytes()
    summary=json.loads(report)
    assert sha256(rows).hexdigest()==summary["detailsSha256"]
    calculated=defaultdict(list)
    pairs=set()
    total=0
    for expected,row in zip(summary["rows"],json.loads(rows),strict=True):
        assert expected["file"]==row["file"]
        pairs.add(tuple(sorted([expected["file"],expected["peer"]])))
        measured=row["measuredOverPeak"]
        assert len(measured)==expected["testCount"] and measured
        total+=len(measured)
        values={}
        for role in ("circular","elliptic"):
            fit=row[role]
            assert fit["scale"]>0 and (role!="circular" or fit["profile"][2]==1)
            predicted=fit["predictedOverPeak"]
            residual=[p-o for p,o in zip(predicted,measured,strict=True)]
            values[role]=sqrt(mean(x*x for x in residual))
            assert isclose(values[role],expected[role]["rmse"],abs_tol=1e-12,rel_tol=0)
            assert isclose(mean(residual),expected[role]["signedMean"],abs_tol=1e-12,rel_tol=0)
        calculated[expected["band"]].append(values)
    for band,items in calculated.items():
        row=summary["byBand"][band]
        assert row["n"]==len(items)
        assert sum(x["elliptic"]<x["circular"]-1e-12 for x in items)==row["ellipticLower"]
        for role in ("circular","elliptic"):
            assert isclose(median(x[role] for x in items),row[role+"Median"],abs_tol=1e-12,rel_tol=0)
    assert len(pairs)==11 and summary["observedExposures"]==22 and summary["visitCount"]==4
    result=dict(reportSha256=sha256(report).hexdigest(),pairs=11,visits=4,targets=1,
                heldoutPixels=total,byteIdenticalReplay=True,verifiedBands=summary["byBand"],
                scientificClosure=False,measuredAbsoluteFluxTruth=False,measuredAbsoluteCentroidTruth=False)
    with (root/"verifica.json").open("x",encoding="ascii") as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
    print(json.dumps(result))


if __name__=="__main__":
    main(Path(sys.argv[1]))
