import csv
from collections import Counter
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
report=json.loads((root/"riscontro.json").read_bytes())
path=root/"riscontro.csv.gz"
with path.open("rb") as stream:
    assert file_digest(stream,"sha256").hexdigest()==report["samplesGzipSha256"]
counts=Counter()
observed=set()
with gzip.open(path,"rt",newline="") as stream:
    for row in csv.DictReader(stream):
        target,group=row["target"],row["group"]
        key=target,group,row["gridIndex"]
        assert key not in observed
        observed.add(key)
        counts[target,group,"samples"]+=1
        for threshold in (90,100):
            eligible={band:row[band+"Value"]!="" and int(row[band+"Min"])>=threshold for band in ("ha","r","i")}
            for band,ok in eligible.items():
                counts[target,group,threshold,band]+=ok
            counts[target,group,threshold,"triple"]+=all(eligible.values())
for target,level in report["support"].items():
    for threshold,groups in level.items():
        for group,record in groups.items():
            assert counts[target,group,"samples"]==record["samples"]
            for band,n in dict(record["perBand"],triple=record["triple"]).items():
                assert counts[target,group,int(threshold),band]==n
print("Verified archived rows",len(observed))
