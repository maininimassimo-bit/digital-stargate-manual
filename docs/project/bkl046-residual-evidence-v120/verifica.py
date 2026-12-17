from collections import defaultdict
from hashlib import sha256
import json
from math import fsum,isclose
from pathlib import Path
from statistics import median
import sys


def pin(raw):
    return sha256(raw).hexdigest()


def main(root,flux_reference):
    plan=json.loads((root/"protocollo.json").read_bytes())
    spec=flux_reference.read_bytes()
    assert pin(spec)==plan["spectralReportSha256"]
    references=json.loads(spec)["prediction"]["composite"]["bands"]
    rr=(root/"riepilogo.json").read_bytes()
    dd=(root/"predizioni.json").read_bytes()
    assert rr==(root/"replay"/"riepilogo.json").read_bytes()
    assert dd==(root/"replay"/"predizioni.json").read_bytes()
    report=json.loads(rr)
    assert pin(dd)==report["detailsSha256"]
    group=defaultdict(list)
    count=0
    for row,detail in zip(report["rows"],json.loads(dd),strict=True):
        assert row["file"]==detail["file"]
        spectral=references[row["band"]]["countRate"]
        assert row["calSpecRate"]==spectral
        wing=detail["observedWingElectrons"]
        assert len(wing)==row["wingPixels"]
        count+=len(wing)
        observed=fsum(wing)/detail["exposureSeconds"]
        assert isclose(observed,row["measuredWingRate"],abs_tol=1e-8,rel_tol=0)
        for role in ("circular","elliptic"):
            pred=detail[role]["predictedWingElectrons"]
            assert len(pred)==len(wing)
            assert isclose(fsum(pred)/detail["exposureSeconds"]/observed-1,
                           row[role]["relativeWingFluxError"],abs_tol=1e-12,rel_tol=0)
            assert isclose(row[role]["totalRate"]/spectral-1,row[role]["relativeTotalToCalSpec"],
                           abs_tol=1e-12,rel_tol=0)
        group[row["band"]].append((row,detail))
    bands={}
    for band,rows in group.items():
        aggregate=report["byBand"][band]
        assert len(rows)==aggregate["n"]
        outcome=dict(exposures=len(rows),measuredR10CorrectedMedianAbsCalSpec=median(
                     abs(r["eeCorrectedR10RelativeToCalSpec"]) for r,_ in rows))
        for role in ("circular","elliptic"):
            expected=aggregate[role]
            for key,metric in (("absWingMedian","relativeWingFluxError"),
                               ("absTotalCalSpecMedian","relativeTotalToCalSpec")):
                actual=median(abs(r[role][metric]) for r,_ in rows)
                assert isclose(actual,expected[key],abs_tol=1e-12,rel_tol=0)
            outcome[role]=dict(expected,
                centerGridBoundary=sum(max(abs(x) for x in d[role]["psf"][-2:])==.5 for _,d in rows),
                wingUnderpredicted=sum(r[role]["relativeWingFluxError"]<0 for r,_ in rows))
        bands[band]=outcome
    assert report["selectedExposures"]==20 and report["visits"]==4 and not report["scientificClosure"]
    verification=dict(reportSha256=pin(rr),exposures=20,visits=4,wingPixels=count,bands=bands,
        byteIdenticalReplay=True,verifiedPhysicalReferencePin=True,absoluteCenterTruth=False,
        scientificClosure=False)
    with (root/"verifica.json").open("x",encoding="ascii") as stream:
        json.dump(verification,stream,sort_keys=True,indent=2)
    print(json.dumps(verification))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
