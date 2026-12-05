
from collections import Counter
import hashlib,json,math,statistics,sys,zipfile
from pathlib import Path
fixture,archive=map(Path,sys.argv[1:])
def pin(raw):
    return hashlib.sha256(raw).hexdigest()
raw=fixture.read_bytes()
assert pin(raw)=="5f84d7d057dc8b731e2239a64b5eea8cee86594531372f2aa9fccf803ebd3dd3"
assert pin(archive.read_bytes())=="bf3e44ac365f5e49eaf537bcaf006cc3ec86587ef10424ce025cb6f71f517020"
data=json.loads(raw)
cases=data["scenarios"]
with zipfile.ZipFile(archive) as z:
    measured=json.loads(z.read("numerical/uscite.json"))
assert measured["fixtureSha256"]==pin(raw) and measured["checks"]==160
methods=sorted(cases[0]["expected"])
rows=measured["rows"]
assert len(rows)==len(cases)==32
stars=sorted({tuple(row["pixel"]) for row in rows})
longs=sorted({row["roots"][2] for row in rows})
assert len(stars)==len(longs)==4
assert Counter((tuple(row["pixel"]),row["roots"][2]) for row in rows)==Counter({(s,l):2 for s in stars for l in longs})
assert all(row["roots"][0]!=row["roots"][1] for row in rows)
status=Counter()
maximum=0.0
for row, frozen in zip(rows,cases):
    assert row["pixel"]==frozen["pixel"] and row["roots"]==frozen["roots"]
    assert sorted(row["methods"])==methods
    for name in methods:
        actual, expected=row["methods"][name],frozen["expected"][name]
        assert actual["status"]==expected["status"]
        status[(name,actual["status"])]+=1
        for key,value in expected.items():
            if isinstance(value,float):
                assert math.isfinite(actual[key])
                delta=abs(actual[key]-value)
                maximum=max(maximum,delta)
                assert delta<=data["metricAbsoluteSerializationTolerance"]
            else:
                assert actual[key]==value
common=[r for r in rows if all(r["methods"][m]["status"]=="OK" for m in methods)]
assert len(common)==30
def group(sample,method):
    values=[row["methods"][method] for row in sample]
    return {
       "medianAbsoluteApertureErrorPct":round(100*statistics.median(abs(x["apertureRelativeError"]) for x in values),6),
       "medianCoreRmsPctOfPeak":round(100*statistics.median(x["coreRmsRelativeToReferencePeak"] for x in values),6),
       "medianBoundaryRmsPctOfPeak":round(100*statistics.median(x["boundaryGradientRmsRelativeToReferencePeak"] for x in values),6),
       "extraPeaks":sum(max(0,x["peakCount"]-x["referencePeakCount"]) for x in values),
    }
def relative(sample):
    g=group(sample,"trail_hard")
    baseline=group(sample,"long_only")
    return {"sample":len(sample),"hardMinusLong":{
        m:round(g[m]-baseline[m],6) for m in g}}
out={
 "schema":"BKL046_CAL9560_NUMERICAL_COVERAGE_V1",
 "fixtureSha256":pin(raw),"archiveSha256":pin(archive.read_bytes()),"exposures":{"shortGuideReferenceDistinct":2,"long":len(longs)},
 "stars":len(stars),"scenarios":len(rows),"commonScenarios":len(common),"methodComparisons":160,
 "statusByMethod":{m:{s:n for (case,s),n in status.items() if case==m} for m in methods},
 "maxMetricDelta":maximum,"metricDeltaLimit":data["metricAbsoluteSerializationTolerance"],
 "commonMetrics":{m:group(common,m) for m in methods},
 "leaveOneStarOut":[{"removedPixel":star,**relative([r for r in common if tuple(r["pixel"])!=star])} for star in stars],
 "leaveOneLongExposureOut":[{"removedRoot":root,**relative([r for r in common if r["roots"][2]!=root])} for root in longs],
 "nativeRun":False,"scientificClosure":False
}
print(json.dumps(out,sort_keys=True,separators=(",",":")))

