"""Separate changes due to wavelength sampling, truncation and the covariance factor."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys

sys.path.insert(0,"O:/BKL046-GaiaXPy-API-v571/site-273")
from astropy.io.votable import parse
from gaiaxpy.core.config_dispatcher import CalibratorDispatcher
from gaiaxpy.core.generic_variables import INV_BASIS_TYPES
import gaiaxpy
import numpy as np
import pandas as pd

base=Path("O:/BKL046-CFA-GaiaXP-Coefficienti-Copertura-20261207")
root=Path(__file__).parent
PINS={
    "protocol":"1729e9b7885aa370903397331f611fcaded52c5b98561f5133a90de9ad41cbf7",
    "coefficients":"2a530211b4f2c41f62b35407c9f774f03e1a4f93fe63157847cdebfc92ba07d0",
    "archiveSamples":"bdf8a4418e4f53bfba2c54035d7619585f83875317e179fee55f85812d6a8560",
    "previousProjection":"068aff20859ada2d126b1ddf44b35246f684b622b19d1666462b58cfed504404",
    "crossmatch":"a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08",
    "gavoPublishedProgram":"e2adac86f0e241a306e851ee95fa88c9b2773ca0045dad4fcb83af5a8ff8a7f8",
    "gaiaxpyCalibrator":"5e39db378be2f40def8d6468d39ed5af478e96ab02653f3e345ca623847de8b2",
}


def pinned(path,name):
    if sha256(path.read_bytes()).hexdigest()!=PINS[name]:
        raise ValueError(f"{name} pin differs")
    return path


protocol=json.loads(pinned(root/"protocollo.json","protocol").read_bytes())
namespace=import_module("gaiaxpy.calibrator.calibrator")
pinned(Path(namespace.__file__),"gaiaxpyCalibrator")
rows=parse(pinned(base/"ari-calibration.vot","coefficients")).get_first_table().to_table()
archive={str(row["source_id"]):row for row in parse(pinned(
    Path("O:/BKL046-Bayer-XP-GAVO-v1/gavo-xp.vot"),"archiveSamples")).get_first_table().to_table()}
cohorts=json.loads(pinned(Path("O:/BKL046-CFA-fase-Gaia-XP-v1/gaia.json"),"crossmatch").read_bytes())
name_by_id={row["sourceId"]:field for field in ("IC1805","M8M20") for row in cohorts[field]["rows"]}
data=pd.DataFrame([{name:row[name] for name in rows.colnames} for row in rows])
grid=np.array(cohorts["wavelengthNm"])
old=np.load(pinned(base/"covarianze-private.npz","previousProjection"),allow_pickle=False)
prior={str(i):row for row,i in enumerate(old["sourceId"])}
assert np.array_equal(old["wavelength"],grid) and set(prior)==set(name_by_id)


def designs(sampling):
    config=CalibratorDispatcher().build(parsed_input_data=data,sampling=sampling,release="dr3",
                                         basis_type=INV_BASIS_TYPES.basic.lower())
    bases,weights,out=namespace.__generate_xp_matrices_and_merge(sampling,config,release="dr3")
    use=np.searchsorted(out,grid)
    assert np.array_equal(out[use],grid)
    return {band:(bases[band].get_design_matrix()*weights[band])[:,use].T for band in ("bp","rp")}


def coefficient_factor(row,band):
    error=np.asarray(row[band+"_coefficient_errors"],dtype=float)
    corr=np.eye(len(error))
    idx=np.tril_indices(len(error),-1)
    corr[idx]=row[band+"_coefficient_correlations"]
    corr[(idx[1],idx[0])]=corr[idx]
    cov=corr*np.outer(error,error)
    lower=np.linalg.cholesky(cov)
    assert np.allclose(lower@lower.T,cov,rtol=1e-12,atol=1e-12*np.diag(cov).max())
    return lower


def project(row,matrix,*,truncate,upper):
    contributions=[]
    flux=np.zeros(len(grid))
    for band in ("bp","rp"):
        coeff=np.asarray(row[band+"_coefficients"],dtype=float)
        factor=coefficient_factor(row,band)
        n=int(row[band+"_n_relevant_bases"]) if truncate else len(coeff)
        n=n if n>0 else len(coeff)
        d=matrix[band][:,:n]
        flux+=d@coeff[:n]
        contributions.append(d@(factor.T if upper else factor)[:n,:])
    combined=np.concatenate(contributions,axis=1)
    return flux,combined@combined.T


def rel(x,y):
    norm=np.linalg.norm(y)
    assert norm>0
    return float(np.linalg.norm(x-y)/norm)


def comparison(target,flux,cov):
    return dict(fluxRelativeL2=rel(flux,target["flux"]),
                errorRelativeL2=rel(np.sqrt(np.diag(cov)),target["flux_error"]))


def simulation(target,flux,cov,draws,repetitions,generator):
    eigen,vector=np.linalg.eigh(cov)
    assert min(eigen)>=-1e-12*max(eigen)
    factor=vector*np.sqrt(np.maximum(eigen,0))
    fake=generator.standard_normal((repetitions,draws,len(flux)))@factor.T
    sample_mean=flux+fake.mean(axis=1)
    sample_error=fake.std(axis=1,ddof=1)
    scale=np.linalg.norm(target["flux"])
    flux_delta=np.linalg.norm(sample_mean-flux,axis=1)/scale
    central=np.sqrt(np.diag(cov))
    error_delta=np.linalg.norm(sample_error-central,axis=1)/np.linalg.norm(central)
    measured_flux=rel(flux,target["flux"])
    measured_error=float(np.linalg.norm(target["flux_error"]-central)/np.linalg.norm(central))
    return dict(fluxAboveModel95=bool(measured_flux>np.quantile(flux_delta,.95)),
                errorAboveModel95=bool(measured_error>np.quantile(error_delta,.95)),
                fluxSimulated95=float(np.quantile(flux_delta,.95)),
                errorSimulated95=float(np.quantile(error_delta,.95)))


default,custom=designs(None),designs(grid)
scopes={
    "defaultFullLower":(default,False,False),
    "customFullLower":(custom,False,False),
    "customTruncatedLower":(custom,True,False),
    "customTruncatedUpper":(custom,True,True),
}
aggregates={field:{kind:[] for kind in scopes} for field in ("IC1805","M8M20")}
runs={field:{kind:{str(draws):[] for draws in (10,20)} for kind in scopes if "Truncated" in kind}
      for field in aggregates}
generator=np.random.default_rng(protocol["seed"])
prior_deltas=[]
for row in rows:
    key=str(row["source_id"])
    archived=archive[key]
    field=name_by_id[key]
    for label,(matrix,truncate,upper) in scopes.items():
        flux,cov=project(row,matrix,truncate=truncate,upper=upper)
        assert np.all(np.diag(cov)>0)
        aggregates[field][label].append(comparison(archived,flux,cov))
        if label=="defaultFullLower":
            pv=prior[key]
            old_e=old["fluxError"][pv]
            old_cov=old["correlation"][pv]*np.outer(old_e,old_e)
            dp=(rel(flux,old["flux"][pv]),rel(cov,old_cov))
            if max(dp)>2e-8:
                raise ValueError("Independent formal projection did not match archived GaiaXPy run")
            prior_deltas.append(dp)
        if truncate:
            for draws,results in runs[field][label].items():
                results.append(simulation(archived,flux,cov,int(draws),protocol["simulationReplicates"],generator))


def summarize(values):
    return {key:dict(median=float(np.median([item[key] for item in values])),
                     maximum=max(item[key] for item in values)) for key in values[0]}


def summarize_sim(values):
    return {key:sum(row[key] for row in values) if key.endswith("AboveModel95") else
            float(np.median([row[key] for row in values])) for key in values[0]}


report=dict(schema="BKL046_GAIA_XP_MC_RECONCILIATION_RESULT_V1",pins=PINS,
    observedSources=len(rows),gaiaxpy=gaiaxpy.__version__,exactArchiveDrawsRecovered=False,
    independentProjectionRelativeL2Max={"flux":max(row[0] for row in prior_deltas),
                                        "covariance":max(row[1] for row in prior_deltas)},
    direct={field:{kind:summarize(values) for kind,values in scopes.items()}
            for field,scopes in aggregates.items()},
    simulation={field:{kind:{draws:summarize_sim(values) for draws,values in replicates.items()}
                       for kind,replicates in scopes.items()} for field,scopes in runs.items()},
    nativeExecutions=0,scientificClosures=0)
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as file:
    json.dump(report,file,sort_keys=True,indent=2,allow_nan=False)
    file.write("\n")
