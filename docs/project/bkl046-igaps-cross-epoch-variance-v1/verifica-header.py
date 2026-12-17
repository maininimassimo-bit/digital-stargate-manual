from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
from astropy.io import fits
from astropy.time import Time
root=Path(sys.argv[2])
receipt=json.loads((root/"acquisizione.json").read_bytes())
compared=[]
for row in receipt["frames"]:
    file=root/"frames"/row["file"]
    assert sha256(file.read_bytes()).hexdigest()==row["sha256"]
    with fits.open(file) as stream:
        h=stream[1].header
        assert h["RUN"]==row["run"] and h["IMAGEID"]==row["ccd"]
        metadata=datetime.fromisoformat(row["utc"])
        utc=Time(h["MJD-OBS"],format="mjd",scale="utc")
        delta=abs(float((utc-Time(metadata,scale="utc")).to_value("sec")))
        assert utc.to_datetime().date()==metadata.date()
        compared.append((row["file"],delta))
record={"framesVerified":len(compared),"observingDatesAllMatch":True,
        "framesOutsideExploratoryOneSecondCheck":sum(d>=1 for _,d in compared),
        "maximumIndexHeaderTimeDeltaSeconds":max(d for _,d in compared)}
(root/"verifica-header.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n",encoding="utf-8")
print(json.dumps(record))