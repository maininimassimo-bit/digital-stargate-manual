"""Reconcile arrays from independent child processes and expose an invalid variance."""
from hashlib import sha256
from pathlib import Path
import json
import sys

root,deps=map(Path,sys.argv[1:3])
sys.path.insert(0,str(deps))
import numpy as np

versions=("2.1.2","2.1.5","2.2.0")
arrays={}
pins={}
for version in versions:
    file=root/"xml"/version/"public-arrays.npz"
    pins[version]=sha256(file.read_bytes()).hexdigest()
    with np.load(file,allow_pickle=False) as pack:
        arrays[version]={k:pack[k] for k in ("flux","error","correlation","wave")}
before,peer,after=(arrays[v] for v in versions)
same_old=all(np.array_equal(before[key],peer[key]) for key in before)
same_grid_flux_errors=all(np.array_equal(before[key],after[key]) for key in ("flux","error","wave"))
if not (same_old and same_grid_flux_errors):
    raise ValueError("The releases differ beyond expected correlations")
wave=after["wave"]
i,j=np.tril_indices(len(wave),k=-1)
difference=np.abs(before["correlation"]-after["correlation"])
peak=int(np.argmax(difference))


def correlation(arr):
    matrix=np.eye(len(wave))
    matrix[i,j]=matrix[j,i]=arr["correlation"]
    return matrix


old=correlation(before)
new=correlation(after)
vals,vectors=np.linalg.eigh(old)
direction=vectors[:,0]
variance=[float(direction@matrix@direction) for matrix in (old,new)]
if not (variance[0]<-.05 and variance[1]>=0):
    raise ValueError("Expected variance contrast was not reproduced")
out={
    "schema":"BKL046_GAIAXPY_REAL_DR3_ARRAY_RECONCILIATION_V1",
    "publicArraySha256ByRelease":pins,
    "historical2_1_2And2_1_5PublicArraysIdentical":same_old,
    "exactWavelengthFluxAndErrorMatchBetweenAllVersions":same_grid_flux_errors,
    "packedCorrelationEntriesAboveAbsoluteChange1eMinus12":int(np.count_nonzero(difference>1e-12)),
    "largestPackedCorrelationDifference":float(difference[peak]),
    "wavelengthsOfLargestCorrelationDifferenceNm":[float(wave[k]) for k in (i[peak],j[peak])],
    "oldMinEigenmodeVarianceForStandardizedSamples":dict(zip(("historical","current"),variance)),
    "nativePixInsightRuns":0,
    "scientificClosures":0,
}
with (root/(sys.argv[3] if len(sys.argv)>3 else "riscontro-array.json")).open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(out,indent=2,sort_keys=True),file=f)
print(json.dumps(out))