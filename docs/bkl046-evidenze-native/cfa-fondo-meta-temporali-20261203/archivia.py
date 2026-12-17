"""Archive the exact two temporal-half reports with a compact reproducible summary."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

folder=Path(sys.argv[1])
rows={}
for name in ("ic1805","m8-m20"):
    source=folder/(name+".json")
    raw=source.read_bytes()
    report=json.loads(raw)
    assert report["baselineReproduced"] and report["rawExposureHalvesDisjoint"]
    assert report["sameSkyAcrossHalves"] and not report["absoluteSkyTruth"]
    assert report["nativeExecutions"]==report["scientificClosures"]==0
    packed=gzip.compress(raw,compresslevel=9,mtime=0)
    assert gzip.decompress(packed)==raw
    target=source.with_suffix(".json.gz")
    if target.exists():
        assert target.read_bytes()==packed
    else:
        with target.open("xb") as stream:
            stream.write(packed)
    rows[name]={key:report[key] for key in ("rowsTested","rowsMeasured","starsMeasured","heldWindows",
                                           "commonWingWindows","models")}
    rows[name].update(sourceReportSha256=sha256(raw).hexdigest(),
                      compressedReportSha256=sha256(packed).hexdigest())
print(json.dumps(dict(schema="BKL046_CFA_TEMPORAL_HALF_EXTERNAL_BACKGROUND_SUMMARY_V1",fields=rows,
                      nativeExecutions=0,scientificClosures=0,absoluteSkyTruth=False),indent=2,sort_keys=True))
