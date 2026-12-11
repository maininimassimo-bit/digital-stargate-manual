"""Project the acquired Gaia coefficient correlations onto the archived wavelength grid."""
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0,"O:/BKL046-GaiaXPy-API-v571/site-273")
from astropy.io.votable import parse
from gaiaxpy import calibrate
import numpy as np
import pandas as pd
import gaiaxpy

root=Path(sys.argv[1])
xp=root/"ari-calibration.vot"
sampled=Path("O:/BKL046-Bayer-XP-GAVO-v1/gavo-xp.vot")
cohort=Path("O:/BKL046-CFA-fase-Gaia-XP-v1/gaia.json")
files={xp:"2a530211b4f2c41f62b35407c9f774f03e1a4f93fe63157847cdebfc92ba07d0",
       sampled:"bdf8a4418e4f53bfba2c54035d7619585f83875317e179fee55f85812d6a8560",
       cohort:"a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08"}
assert all(sha256(path.read_bytes()).hexdigest()==digest for path,digest in files.items())
cohorts=json.loads(cohort.read_bytes())
table=parse(xp).get_first_table().to_table()
archived=parse(sampled).get_first_table().to_table()
manual=pd.DataFrame([{name:row[name] for name in table.colnames} for row in table])
desired=np.asarray(cohorts["wavelengthNm"])
# Use the release's default calibrated grid before subsetting to the original 10 nm samples.
spectra,wavelengths=calibrate(manual,release="dr3",save_file=False,with_correlation=True,disable_info=True)
idx=np.searchsorted(wavelengths,desired)
assert np.array_equal(wavelengths[idx],desired)
archive={str(row["source_id"]):row for row in archived}
assert set(str(i) for i in spectra["source_id"])==set(str(i) for i in manual["source_id"])
n=len(wavelengths)
lower=np.tril_indices(n,-1)
min_eig=0.
flux_errors=[]
error_errors=[]
values=[]
for row in spectra.itertuples(index=False):
    key=str(row.source_id)
    corr=np.eye(n)
    corr[lower]=row.correlation
    corr[(lower[1],lower[0])]=row.correlation
    selected=corr[np.ix_(idx,idx)]
    median=np.linalg.eigvalsh(selected)[0]
    min_eig=min(min_eig,float(median))
    f=np.asarray(row.flux)[idx]
    e=np.asarray(row.flux_error)[idx]
    assert np.isfinite(selected).all() and np.isfinite(f).all() and np.isfinite(e).all() and np.all(e>0)
    expected=archive[key]
    flux_errors.append(float(np.linalg.norm(f-expected["flux"])/np.linalg.norm(expected["flux"])))
    error_errors.append(float(np.linalg.norm(e-expected["flux_error"])/np.linalg.norm(expected["flux_error"])))
    values.append((key,f,e,selected))
assert min_eig>=-1e-10
with (root/"covarianze-private.npz").open("xb") as file:
    np.savez_compressed(file,sourceId=[v[0] for v in values],flux=np.stack([v[1] for v in values]),
        fluxError=np.stack([v[2] for v in values]),correlation=np.stack([v[3] for v in values]),wavelength=desired)

print(json.dumps(dict(schema="BKL046_GAIA_DR3_XP_FORMAL_PROJECTION_V1",gaiaxpy=getattr(gaiaxpy,"__version__",None),
    fields={key:len(cohorts[key]["rows"]) for key in ("IC1805","M8M20")},nSources=len(values),samples=len(desired),
    minCorrelationEigenvalue=min_eig,maxFluxRelativeL2=max(flux_errors),medianFluxRelativeL2=float(np.median(flux_errors)),
    maxErrorRelativeL2=max(error_errors),medianErrorRelativeL2=float(np.median(error_errors)),nativeExecutions=0,
    scientificClosures=0)))
