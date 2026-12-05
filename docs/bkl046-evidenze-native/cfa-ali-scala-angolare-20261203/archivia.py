"""Archive reproducible per-aperture tables and the common-angular CFA summary."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

r=Path(sys.argv[1])
fields={}
for identifier in ("ic1805","m8-m20"):
    source=r/(identifier+"-fattoriale.json")
    raw=source.read_bytes()
    report=json.loads(raw)
    assert report["baselineReproduced"] and report["usesIsolatedGaiaCohort"]
    assert report["nativeExecutions"]==report["scientificClosures"]==0
    packed=gzip.compress(raw,compresslevel=9,mtime=0)
    assert gzip.decompress(packed)==raw
    target=r/(identifier+".json.gz")
    if target.exists():
        assert target.read_bytes()==packed
    else:
        with target.open("xb") as file:
            file.write(packed)
    fields[identifier]={key:report[key] for key in ("rowsTested","pairedRows","pairedStars","scaleArcsecPx","byParity")}
    fields[identifier].update(reportSha256=sha256(raw).hexdigest(),
                              compressedReportSha256=sha256(packed).hexdigest())
print(json.dumps(dict(schema="BKL046_CFA_PSF_COMMON_ANGULAR_APERTURE_SUMMARY_V1",
                  pixelRadii=[6,8,9,13],angularRadiiArcsec=[12,16,24,28],
                  fields=fields,nativeExecutions=0,scientificClosures=0),indent=2,sort_keys=True))
