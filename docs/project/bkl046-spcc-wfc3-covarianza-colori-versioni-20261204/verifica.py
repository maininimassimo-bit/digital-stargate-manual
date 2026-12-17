"""Project archived GaiaXPy covariances through the actual UVIS narrowband responses."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import json
import sys

out, archive, deps = map(Path, sys.argv[1:])
sys.path.insert(0,str(deps))
import numpy as np
from astropy.io import fits

uvis=archive/"BKL046-SPCC-WFC3-narrowband-v663"
ngsl=archive/"BKL046-GaiaXP-coorte-NGSL-v573"
api=archive/"BKL046-GaiaXPy-API-coorte-NGSL-20261204"
pins={
    "filterReport":"3291705ada5a579a42387f0e1c6502ef471052491a65583f3a97f8371d8d7c9f",
    "filterPlan":"c62ed02aab398b91c74c2b4d9de23036a94c12d0fb0544a2763435b22a729c66",
    "filterZip":"573fa11667da5501801d2d4cd92f3a7686e8069b4a37bd8c80acc759dc792e8e",
    "ngslSelection":"8a19aa293f5e39a5defec52971ac957355c2b9eeed13194c5e7bcdca02c92150",
    "ngslZip":"cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47",
    "cohort":"53de6e5864eb486e4ab6c69fe7070f3a73010ae2b823c9665614a7a807a71f12",
    "newArray":"a35c6a00220e175e9f53eb7384bf8212ab2894a2287572a9fa9796ccd36903f8",
}


def pinned(path,want):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=want:
        raise ValueError(f"Different pinned bytes: {path.name}")
    return data


plan=json.loads(pinned(uvis/"protocollo.json",pins["filterPlan"]))
reference=json.loads(pinned(uvis/"riscontro.json",pins["filterReport"]))
cohort=json.loads(pinned(api/"riscontro.json",pins["cohort"]))
members={r["gaiaEdr3SourceId"]:r for r in json.loads(pinned(ngsl/"riscontro.json",pins["ngslSelection"]))["selected"]}
ref_by_id={row["sourceId"]:row for row in reference["targets"]}
archived_pins={}
data={}
for edition in ("2.1.2","2.1.5","2.2.0"):
    p=api/edition/"arrays.npz"
    raw=pinned(p,pins["newArray"]) if edition=="2.2.0" else p.read_bytes()
    archived_pins[edition]=sha256(raw).hexdigest()
    with np.load(BytesIO(raw),allow_pickle=False) as package:
        data[edition]={name:package[name] for name in ("wave","flux","error","correlation")}
old,other,current=(data[k] for k in ("2.1.2","2.1.5","2.2.0"))
if any(not np.array_equal(old[key],other[key]) for key in old) or any(
        not np.array_equal(old[key],current[key]) for key in ("wave","flux","error")):
    raise ValueError("Spectral arrays comparison differs")

curves={}
with ZipFile(BytesIO(pinned(uvis/"UVIS-stsci.zip",pins["filterZip"]))) as uv:
    for row in reference["filterReceipts"]:
        raw=uv.read(row["member"])
        if sha256(raw).hexdigest()!=row["sha256"]:
            raise ValueError("Passband member differs")
        wave,transmission=np.loadtxt(BytesIO(raw)).T
        curves[row["chip"],row["filter"]]=wave/10,transmission

lo,hi=plan["comparisonRangeNm"]


def kernel(wave,tw,transmission):
    knots=np.unique(np.r_[lo,wave[(wave>lo)&(wave<hi)],tw[(tw>lo)&(tw<hi)],hi])
    half=np.diff(knots)/2
    mid=knots[:-1]+half
    x=(mid[:,None]+half[:,None]*np.array([-1.,1.])/np.sqrt(3)).ravel()
    sampling=x*np.interp(x,tw,transmission,left=0,right=0)*np.repeat(half,2)
    left=np.clip(np.searchsorted(wave,x,side="right")-1,0,len(wave)-2)
    fraction=(x-wave[left])/(wave[left+1]-wave[left])
    return np.bincount(left,sampling*(1-fraction),minlength=len(wave))+np.bincount(
       left+1,sampling*fraction,minlength=len(wave))


def matrix(packed):
    n=343
    i,j=np.tril_indices(n,k=-1)
    result=np.eye(n)
    result[i,j]=result[j,i]=packed
    return result


def estimate(gradient,corr):
    printout=gradient@corr@gradient.T
    sigma=np.sqrt(np.maximum(np.diag(printout),0))
    return sigma.tolist(),printout.tolist()


filters=plan["filters"]
results=[]
max_error=0.
terms=0
with ZipFile(BytesIO(pinned(ngsl/"ngsl-v2.zip",pins["ngslZip"]))) as spectra:
    for n,r in enumerate(cohort["rows"]):
        sid=r["sourceId"]
        source=members[sid]
        if source["target"]!=r["target"]:
            raise ValueError("Target label differs")
        original=spectra.read(source["member"])
        if sha256(original).hexdigest()!=source["hstSha256"]:
            raise ValueError("Different HST spectrum")
        with fits.open(BytesIO(original),memmap=False) as f:
            stis_wave=np.asarray(f[1].data["WAVELENGTH"],dtype=float)/10.
            stis_flux=np.asarray(f[1].data["FLUX"],dtype=float)
        wave=current["wave"][n]
        flux=current["flux"][n]*100.
        errors=current["error"][n]*100.
        prior={(b["chip"],b["filter"]):b for b in ref_by_id[sid]["bands"]}
        old_m=matrix(old["correlation"][n])
        new_m=matrix(current["correlation"][n])
        chips=[]
        for chip in plan["chips"]:
            kernels=np.stack([kernel(wave,*curves[chip,f]) for f in filters])
            computed=kernels@flux
            if np.any(computed<=0):
                raise ValueError("Nonpositive flux")
            gradients=kernels*errors/computed[:,None]
            ratio=np.stack((gradients[0]-gradients[1],gradients[2]-gradients[1]))
            for m,name in enumerate(filters):
                stis=kernel(stis_wave,*curves[chip,name])@stis_flux
                b=prior[chip,name]
                previous=(1+b["denseGaiaRelativeToStis"])/(1+b["denseRelativeToDefaultGaia"])
                discrepancy=abs((computed[m]/stis)/previous-1)
                max_error=max(max_error,discrepancy)
                terms+=1
            sigma_old,cov_old=estimate(ratio,old_m)
            sigma_new,cov_new=estimate(ratio,new_m)
            sigma_diag,_=estimate(ratio,np.eye(len(wave)))
            # Remove only cross-filter covariance, while retaining each full in-band covariance.
            _, filter_cov=estimate(gradients,new_m)
            no_cross=np.sqrt([filter_cov[k][k]+filter_cov[1][1] for k in (0,2)])
            if min(sigma_old+sigma_new)<=0:
                raise ValueError("A projected color is not positive")
            chips.append(dict(chip=chip,
                historicalColorLogSigma=sigma_old,currentColorLogSigma=sigma_new,
                oldOverNew=[a/b for a,b in zip(sigma_old,sigma_new)],
                diagonalOnlyOverFull=(np.array(sigma_diag)/sigma_new).tolist(),
                noCrossFilterOverFull=(no_cross/sigma_new).tolist(),
                currentProjectedColorCovariance=cov_new,historicalProjectedColorCovariance=cov_old))
        results.append(dict(sourceId=sid,target=r["target"],chips=chips))

if terms!=54 or max_error>2e-10:
    raise ValueError(f"v663 central photometry did not replay: {max_error}")
rows=[chip for rr in results for chip in rr["chips"]]
summary={}
for i,name in enumerate(("F502N/F656N","F673N/F656N")):
    summary[name]={metric:[float(np.min(v)),float(np.max(v))] for metric in
        ("oldOverNew","diagonalOnlyOverFull","noCrossFilterOverFull")
        if (v:=[chip[metric][i] for chip in rows])}
receipt=dict(schema="BKL046_WFC3_NARROW_COLOR_COVARIANCE_BY_RELEASE_V1",
    sourcePins=pins,archivedApiArraySha256=archived_pins,
    replayedCentralFluxCount=terms,maximumV663RelativeReplayDifference=max_error,
    ratios=summary,targets=results,nativePixInsightRuns=0,scientificClosures=0)
with (out/"riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(receipt,indent=2,sort_keys=True),file=f)
print(json.dumps(dict(metrics=summary,pairedCount=terms,maxReplay=max_error)))