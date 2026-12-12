"""Archive fractional-mask reports and check the center-mask reproduction."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

r=Path(sys.argv[1])
previous=Path("O:/BKL046-CFA-ali-scala-angolare-20261203")
fields={}
for identifier in ("ic1805","m8-m20"):
    source=r/(identifier+"-frazionario.json")
    raw=source.read_bytes()
    report=json.loads(raw)
    assert report["baselineReproduced"] and report["usesIsolatedGaiaCohort"]
    assert report["nativeExecutions"]==report["scientificClosures"]==0
    historic=json.loads(gzip.decompress((previous/(identifier+".json.gz")).read_bytes()))
    by_measurement={(row["star"],row["calibration"],row["parity"]):row["profiles"]["angular"]
                    for row in historic["rows"]}
    reproduced=0
    for row in report["rows"]:
        frozen=by_measurement[row["star"],row["calibration"],row["parity"]]
        center=row["profiles"]["center"]
        assert frozen["status"]==center["status"]
        if center["status"]=="MEASURED":
            assert frozen["skyAdu"]==center["skyAdu"]
            assert abs(frozen["wingFraction"]-center["wingFraction"])<1e-14
            reproduced+=1
    packed=gzip.compress(raw,compresslevel=9,mtime=0)
    assert gzip.decompress(packed)==raw
    target=r/(identifier+".json.gz")
    if target.exists():
        assert target.read_bytes()==packed
    else:
        with target.open("xb") as file:
            file.write(packed)
    fields[identifier]={key:report[key] for key in ("rowsTested","pairedRows","pairedStars","byParity")}
    fields[identifier].update(centerMeasurementsReproduced=reproduced,reportSha256=sha256(raw).hexdigest(),
                              compressedReportSha256=sha256(packed).hexdigest())
print(json.dumps(dict(schema="BKL046_CFA_PSF_FRACTIONAL_ANGULAR_APERTURE_SUMMARY_V1",
                  samplingPerPixelAxis=[1,8,16],angularRadiiArcsec=[12,16,24,28],
                  fields=fields,nativeExecutions=0,scientificClosures=0),indent=2,sort_keys=True))
