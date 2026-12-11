"""Propagate paired formal Gaia XP flux uncertainty through the archived B-R comparison."""
from hashlib import sha256
import json
from pathlib import Path
import sys

base,packages,dll,optical_file,output=map(Path,sys.argv[1:])
driver=base/"BKL046-CFA-GaiaXP-Debayer-Intervalli-Spettrali-20261207"/"limiti-spettrali.py"
spectra=base/"BKL046-CFA-GaiaXP-Coefficienti-Copertura-20261207"/"covarianze-private.npz"
PINS={
    "driver":"dc40ee8756da23232695a440ce8364fbe48d7ccb2a65474f35d18abcee204e5f",
    "spectra":"068aff20859ada2d126b1ddf44b35246f684b622b19d1666462b58cfed504404",
    "protocol":"f2b623610d1ab7e2fd41534c65e30dd4e227595724c1f9ba4fcef40412149d66",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"{name} pin differs")
    return raw


protocol=json.loads(pinned(Path(__file__).with_name("protocollo.json"),"protocol"))
text,delimiter,_=pinned(driver,"driver").decode("utf-8-sig").partition("\n# Independent analytic controls")
assert delimiter
scopes={"__file__":str(driver)}
saved=sys.argv
try:
    sys.argv=[str(driver),*map(str,(base,packages,dll,optical_file,output))]
    exec(compile(text,str(driver),"exec"),scopes)
finally:
    sys.argv=saved
np=scopes["np"]
catalog=scopes["env"]
optical=scopes["model"]
pinned(spectra,"spectra")
with np.load(spectra,allow_pickle=False) as arrays:
    waves=arrays["wavelength"]
    positions={str(key):i for i,key in enumerate(arrays["sourceId"])}
    formal_flux=arrays["flux"]
    errors=arrays["fluxError"]
    correlations=arrays["correlation"]
assert np.array_equal(waves,optical["wave"]) and len(positions)==61 and len(waves)==41


def band_flux(field,profile,keys):
    grid,curve=optical["responses"][field][scopes["RESPONSES"].get(profile,profile)]
    response=np.asarray(curve)
    if profile=="pixSonyQE_UVIR_LPro":
        response=response*optical["sample"]("Sony IMX411/455/461/533/571",grid)
    dx=np.diff(grid)
    dx=np.r_[dx[0]/2,(dx[:-1]+dx[1:])/2,dx[-1]/2]
    grid_idx=np.searchsorted(waves,grid)
    assert np.array_equal(waves[grid_idx],grid)
    w=response*dx
    flux=np.asarray([formal_flux[positions[key]][grid_idx] for key in keys])
    sigma=np.asarray([errors[positions[key]][grid_idx] for key in keys])
    corr=np.asarray([correlations[positions[key]][np.ix_(grid_idx,grid_idx)] for key in keys])
    weighted=w[None,:,:]*sigma[:,None,:]
    cov_full=weighted@corr@np.swapaxes(weighted,1,2)
    cov_diagonal=weighted@np.swapaxes(weighted,1,2)
    integrals=flux@w.T
    assert np.isfinite(integrals).all() and np.all(integrals>0)
    return integrals,{"fullCovariance":cov_full,"diagonalOnly":cov_diagonal}


def mag(flux):
    return -2.5*np.log10(flux[...,0]/flux[...,1])


def samples(central,cov,z):
    values,vectors=np.linalg.eigh(cov)
    assert np.all(values[:,-1]>0) and np.all(values[:,0]>=-1e-12*values[:,-1])
    factor=vectors*np.sqrt(np.maximum(values,0))[:,None,:]
    simulated=central[None,:,:]+np.einsum("dsk,spk->dsp",z,factor)
    good=(simulated>0).all(axis=(1,2))
    draws=mag(simulated[good])
    if not len(draws):
        raise ValueError("No complete draws with positive band flux")
    jac=2.5/np.log(10)*np.array([-1/central[:,0],1/central[:,1]]).T
    linear_sigma=np.sqrt(np.maximum(0,np.einsum("si,sij,sj->s",jac,cov,jac)))
    return draws,int(np.count_nonzero(~good)),linear_sigma


def delta(fit,test,colors,split,shared):
    offsets=np.median(fit[None,:,:]-colors[:,:split,None],axis=1)
    if shared:
        offsets=offsets[:,:1]
    residual=test[None,:,:]-colors[:,split:,None]-offsets[:,None,:]
    q=np.quantile(np.abs(residual),.9,axis=1)
    return q[:,1]-q[:,0]


def digest_delta(batch):
    qs=np.quantile(batch,protocol["intervalQuantiles"])
    half=len(batch)//2
    return dict(quantile025Median975=qs.tolist(),directPreferred=int(np.count_nonzero(batch>0)),
        debayerPreferred=int(np.count_nonzero(batch<0)),ties=int(np.count_nonzero(batch==0)),
        firstLastHalfTailDifference=np.abs(np.quantile(batch[:half],[.025,.975])-
                                           np.quantile(batch[half:],[.025,.975])).tolist())


def compare(field,build):
    cohort=catalog["join"][field]["rows"]
    data=build({row["rawId"] for row in cohort})
    baseline=catalog["compare"](field,cohort,data)
    assert baseline==scopes["reference"]["fields"][field]
    fit=[row for row in cohort if row["fit"] and data[row["rawId"]]["A"]["state"]=="MEASURED"]
    test=[row for row in cohort if not row["fit"] and all(item["state"]=="MEASURED" for item in data[row["rawId"]].values())]
    train=scopes["measurements"](data,fit,"A")
    keys=[row["sourceId"] for row in fit+test]
    np.testing.assert_equal(len(set(keys)),len(keys))
    z=generator.standard_normal((protocol["draws"],len(keys),2))
    predictions={row["sourceId"]:row for row in catalog["prediction"]["fields"][field]["perStar"]}
    summary={}
    for profile in catalog["RESPONSES"][field]:
        band,covs=band_flux(field,profile,keys)
        all_draws={kind:samples(band,cov,z) for kind,cov in covs.items()}
        gavo=np.asarray([predictions[key]["colors"][profile] for key in keys])
        nominal={"GAVONominal":gavo,"formalNominal":mag(band)}
        endpoint={}
        for cal in "AB":
            target=scopes["measurements"](data,test,cal)
            by_policy={}
            for policy in ("sharedCfaOffset","routeSpecificOffsets"):
                shared=policy=="sharedCfaOffset"
                central={kind:float(delta(train,target,error[None,:],len(fit),shared)[0])
                         for kind,error in nominal.items()}
                expected=np.diff(baseline["models"][profile]["heldout"][cal][policy]["p90AbsoluteResidualMagByRoute"])[0]
                assert abs(central["GAVONominal"]-expected)<2e-14
                uncertainty={}
                for kind,(colors,rejected,linear_sigmas) in all_draws.items():
                    result=delta(train,target,colors,len(fit),shared)
                    uncertainty[kind]=dict(digest_delta(result),nonpositiveDraws=rejected,draws=len(result),
                        medianHeldOutLinearSigmaMag=float(np.median(linear_sigmas[len(fit):])))
                by_policy[policy]=dict(centralDeltaMag=central,simulation=uncertainty)
            endpoint[cal]=by_policy
        summary[profile]=endpoint
    return dict(fitUsed=len(fit),heldoutUsed=len(test),models=summary)


# A rank-one common gray shift leaves the color unchanged, even after nonlinear conversion.
generator=np.random.default_rng(protocol["seed"])
test_draw=((-0.1,0.2),)
np.testing.assert_allclose(mag(np.asarray([[2.,4.]])* (1+np.asarray(test_draw).T)),mag(np.array([[2.,4.]]))[0],
                           rtol=0,atol=2e-15)
report=dict(schema="BKL046_GAIA_XP_CFA_SHARED_FORMAL_COVARIANCE_RESULT_V1",pins=PINS,
    grayControlPassed=True,comparisonKeepsReferencesSeparate=True,commonDrawsAcrossRoutes=True,
    gaussianIndependentSourcesAssumed=True,nativeExecutions=0,scientificClosures=0,
    fields={field:compare(field,build) for field,build in (("M8M20",catalog["m8_data"]),("IC1805",catalog["ic_data"]))})
with output.open("x", encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")
