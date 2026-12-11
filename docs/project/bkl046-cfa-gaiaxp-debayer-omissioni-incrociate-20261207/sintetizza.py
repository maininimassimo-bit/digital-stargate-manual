"""Summarize every stratum while retaining the complete report in a deterministic container."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
raw=(root/"riscontro.json").read_bytes()
full=json.loads(raw)
assert full["nativeExecutions"]==full["scientificClosures"]==0 and full["independentQuantileReproduced"]
rows=[]
for field,data in sorted(full["fields"].items()):
    assert data["newIndependentStars"]==0
    for model,calibrations in sorted(data["models"].items()):
        for calibration,item in sorted(calibrations.items()):
            assert len(item["joint"])==data["fitUsed"]*data["heldoutUsed"]
            for policy,summary in sorted(item["summary"].items()):
                assert sum(summary["counts"].values())==len(item["joint"])
                rows.append(dict(field=field,model=model,calibration=calibration,zeroPolicy=policy,
                    fitUsed=data["fitUsed"],heldoutUsed=data["heldoutUsed"],**summary))
zipped=gzip.compress(raw,compresslevel=9,mtime=0)
assert gzip.decompress(zipped)==raw
with (root/"riscontro.json.gz").open("xb") as stream:
    stream.write(zipped)
with (root/"sintesi.json").open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_GAIA_XP_CROSSED_OMISSIONS_SUMMARY_V1",strata=rows,
                   nativeExecutions=0,scientificClosures=0,fullReportSha256=sha256(raw).hexdigest(),
                   gzipSha256=sha256(zipped).hexdigest()),stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
