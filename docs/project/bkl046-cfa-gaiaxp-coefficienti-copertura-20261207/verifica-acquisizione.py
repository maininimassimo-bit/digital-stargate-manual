"""Independently compare the coefficient content of the two published archive responses."""
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io.votable import parse
root=Path(sys.argv[1])
custody=json.loads((root/"custodia.json").read_bytes())
for item in custody["members"]:
    assert sha256((root/item["file"]).read_bytes()).hexdigest()==item["sha256"]
first=parse(root/"ari-coefficients.vot").get_first_table().to_table()
second=parse(root/"ari-calibration.vot").get_first_table().to_table()
a=first[np.argsort(first["source_id"])]
b=second[np.argsort(second["source_id"])]
assert len(a)==len(b)==61 and len(set(a["source_id"]))==61
for key in a.colnames:
    for left,right in zip(a[key],b[key],strict=True):
        assert not np.ma.getmaskarray(left).any() and not np.ma.getmaskarray(right).any()
        assert np.array_equal(np.asarray(left),np.asarray(right)),"Different column: "+key
assert set(b.colnames)-set(a.colnames)=={"bp_standard_deviation","rp_standard_deviation"}
with np.load(root/"covarianze-private.npz",allow_pickle=False) as data:
    assert set(map(str,a["source_id"]))==set(data["sourceId"])
    assert data["correlation"].shape==(61,41,41)
    assert np.all(np.diagonal(data["correlation"],axis1=1,axis2=2)==1)
print(json.dumps(dict(sources=61,coefficientResponsesAgree=True,formalMatricesAligned=True,
    rawFilesPublished=False,nativeExecutions=0,scientificClosures=0)))
