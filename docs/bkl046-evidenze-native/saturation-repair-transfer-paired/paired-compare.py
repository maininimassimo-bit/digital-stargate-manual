
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
import json,sys,zipfile

go_path,interpolation_path,cal_path=map(Path,sys.argv[1:])
def load(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin,path
    return raw
go_raw=load(go_path,"fbd92be674b02d4ea15d2d65e6e0724cc5f45c461201df03cb1320dc5bdb919a")
int_raw=load(interpolation_path,"f5e4063316aab1987ec56d267f283898628e725d396502c4ccaf065312cb3503")
cal_raw=load(cal_path,"bf3e44ac365f5e49eaf537bcaf006cc3ec86587ef10424ce025cb6f71f517020")
with zipfile.ZipFile(cal_path) as z:
    cal=json.loads(z.read("numerical/uscite.json"))["rows"]
go=json.loads(go_raw)["rows"]
resampled=json.loads(int_raw)["rows"]
assert len(go)==len(resampled)==118 and len(cal)==32
assert {(x["sourceOrdinal"],x["guideVisit"],x["referenceVisit"]) for x in go}=={
    (x["sourceOrdinal"],x["guideVisit"],x["referenceVisit"]) for x in resampled}
metrics={
    "absoluteApertureError":lambda x:abs(x["apertureRelativeError"]),
    "coreRms":lambda x:x["coreRmsRelativeToReferencePeak"],
    "boundaryRms":lambda x:x["boundaryGradientRmsRelativeToReferencePeak"],
}
def tally(values):
    return {"medianDeltaPercentagePoints":round(100*median(values),6),
            "improved":sum(x < -1e-12 for x in values),
            "unchanged":sum(abs(x)<=1e-12 for x in values),
            "worsened":sum(x > 1e-12 for x in values)}
def compare(rows,name,source):
    groups=defaultdict(list)
    for row in rows:
        a,b=row["methods"]["long_only"],row["methods"][name]
        if a["status"]==b["status"]=="OK":
            groups[source(row)].append({key:f(b)-f(a) for key,f in metrics.items()})
    return {"eligiblePairs":sum(map(len,groups.values())),"stars":len(groups),
            "perStarMedianDeltas":{key:tally([median(r[key] for r in comparisons)
                                    for comparisons in groups.values()]) for key in metrics}}

go_id=lambda x:x["sourceOrdinal"]
cal_id=lambda x:tuple(x["pixel"])
directions=sorted({(x["guideVisit"],x["referenceVisit"]) for x in go})
result={
 "schema":"BKL046_CAL9560_GO9433_PAIRED_REPAIR_TRANSFER_V1",
 "inputs":{"GO9433Repair":sha256(go_raw).hexdigest(),"GO9433Interpolation":sha256(int_raw).hexdigest(),"CAL9560":sha256(cal_raw).hexdigest()},
 "CAL9560":{"hard":compare(cal,"trail_hard",cal_id),"taperThree":compare(cal,"trail_taper_three",cal_id)},
 "GO9433":{"hard":compare(go,"trail_hard",go_id),"taperThree":compare(go,"trail_taper_three",go_id),
           "hardByDirection":[{"guide":g,"reference":r,**compare([x for x in go if (x["guideVisit"],x["referenceVisit"])==(g,r)],"trail_hard",go_id)} for g,r in directions]},
 "GO9433CommonKernelSupport":{name:compare([x for x in resampled if all(m["status"]=="OK" for m in x["methods"].values())],name,go_id)
                             for name in ("bilinear","bicubic","lanczos3")},
 "criterion":"SATURATION_BLEND/4","scientificClosures":0,"nativeRun":False
}
print(json.dumps(result,sort_keys=True,separators=(",",":")))

