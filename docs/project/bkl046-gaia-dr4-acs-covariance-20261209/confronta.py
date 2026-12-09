from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from tempfile import TemporaryDirectory

local,h,output,simulation=map(Path,sys.argv[1:])
parent=local/"BKL046-GaiaXP-ACS-fotometria-standard-v1"
pins={
    "driver":"7f429019605c019c24cb8990b708866d7913497ce54505d97daac43b45f58890",
    "baseline":"d37b9f5e062e626ac33c550d82f52ce8ed1e4b7c3e65323d15c1e082d1dcd852",
}
ids={"GD71":3348071631670500736,"GD153":3944400490365194368}
sim=json.loads(simulation.read_bytes())
assert sim["release"]=="dr4" and sim["observedDr4"] is True
spectra={int(row["source_id"]):row for row in sim["spectra"]}
measurements={star:[] for star in ids}

def checked(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw

def record_broadening(np,star,row,chain,wavelengths,ref,grid,plan,synthesize):
    wave=np.array(sim["sampling_nm"])*10
    np.testing.assert_array_equal(wave,grid)
    flux=np.asarray(spectra[ids[star]]["flux"])*100
    values,_,_=synthesize(chain,grid,[flux],plan)
    if not np.isfinite(values[0]) or values[0]<=0:
        raise ValueError("Invalid synthesized count rate")
    weights,_,_=synthesize(chain,grid,np.eye(grid.size),plan)
    np.testing.assert_allclose(weights@flux,values[0],rtol=2e-14)
    measurements[star].append(dict(band=row["band"],mjd=row["startMjd"],rate=float(values[0]),weights=weights))

driver=parent/"verifica.py"
source=checked(driver,"driver").decode()
needle='        common, common_response, tail_grid = synthesize(chain, grid, [gaia, ref_grid, gaia_masked], plan)'
if source.count(needle)!=1:
    raise ValueError("Unexpected band synthesis boundary")
source=source.replace(needle,needle+'\n        record_broadening(np,star,row,chain,wavelengths,ref,grid,plan,synthesize)')
original=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    try:
        sys.argv=[str(driver),*map(str,[
            parent/"protocollo.json",local/"BKL046-GaiaXP-standard-ACS-v1"/"spettri-locali.json",
            local/"BKL046-v571-varianza-filtri-acs-v1"/"protocol.json",
            local/"BKL046-ACS-10054-standard-replica-v1"/"riscontro.json",
            local/"BKL046-GD71-ACS-CALSPEC-storico-v1"/"riscontro.json",
            h/"BKL046-GaiaXPy-controlli-CALSPEC-v572"/"gd71_stiswfcnic_004.fits",
            local/"BKL046-GD153-ACS-fotometria-tre-bande-v1"/"misura-riscontro.json",
            local/"BKL046-GD153-ACS-CALSPEC-storico-v1"/"riscontro.json",
            h/"BKL046-GaiaXPy-controlli-CALSPEC-v572"/"gd153_stiswfcnic_004.fits",replay])]
        exec(compile(source,str(driver),"exec"),{"__file__":str(driver),"__name__":"__main__","record_broadening":record_broadening})
    finally:
        sys.argv=original
    frozen=checked(parent/"riscontro.json","baseline")
    if replay.read_bytes()!=frozen:
        raise ValueError("Previous ACS photometry failed byte replay")

parent_sim=h/"BKL046-Gaia-DR4-Standard-ACS-20261209"/"riscontro.json"
raw=parent_sim.read_bytes()
assert sha256(raw).hexdigest()=="6f5d642bf3b1621cee2d5a35b043cce17795e4feb441788a0bc9d73cc5b4dd2e"
model=json.loads(raw)["summary"]
summary={}
rng=np.random.default_rng(20261209)
for star,rows in measurements.items():
    record=spectra[ids[star]]
    flux=np.asarray(record["flux"])*100
    err=np.asarray(record["flux_error"])*100
    packed=np.asarray(record["correlation"])
    ii,jj=np.tril_indices(flux.size,k=-1)
    assert packed.shape==ii.shape and np.isfinite(packed).all() and np.max(np.abs(packed))<=1+1e-12
    cov=np.diag(err**2)
    cov[ii,jj]=cov[jj,ii]=packed*err[ii]*err[jj]
    eigen=np.linalg.eigvalsh(cov)
    assert eigen[0]>=-1e-10*eigen[-1]
    bands=("F606W","F658N","F660N")
    subsets=[[row for row in rows if row["band"]==band] for band in bands]
    assert all(len(subset)==2 for subset in subsets)
    weights=np.array([np.mean([row["weights"] for row in subset],axis=0) for subset in subsets])
    rates=weights@flux
    band_cov=weights@cov@weights.T
    diagonal_cov=(weights*err**2)@weights.T
    draws=rng.multivariate_normal(rates,band_cov,size=100000)
    assert np.min(draws)>0
    ratios={}
    for name in model[star]["ratios"]:
        a,b=(bands.index(band) for band in name.split("/"))
        ratio=rates[a]/rates[b]
        grad=np.zeros(len(bands))
        grad[a],grad[b]=1/rates[b],-rates[a]/rates[b]**2
        full=float(np.sqrt(grad@band_cov@grad))
        diag=float(np.sqrt(grad@diagonal_cov@grad))
        mc=float(np.std(draws[:,a]/draws[:,b],ddof=1))
        assert abs(mc/full-1)<0.015
        prediction=model[star]["ratios"][name]["officialSimulationDR4"]
        ratios[name]=dict(observed=float(ratio),prediction=prediction,sigmaFull=full,sigmaDiagonal=diag,
                          sigmaMc=mc,pctSigmaFull=100*full/ratio,
                          modelResidualOverObservedFormalSigma=float((prediction-ratio)/full))
    summary[star]=dict(bands=bands,formalBandCovariance=band_cov.tolist(),
                       lowestSpectralEigenvalueRelative=float(eigen[0]/eigen[-1]),ratios=ratios)
report=dict(schema="BKL046_GAIA_DR4_ACS_FORMAL_COVARIANCE_V1",
            observedCovarianceSha256=sha256(simulation.read_bytes()).hexdigest(),
            modelReportSha256=sha256(raw).hexdigest(),replicateComparisonAcsByteExact=True,
            simulationModelAndCalspecUncertaintyIncluded=False,acsSystematicsIncluded=False,
            trials=100000,seed=20261209,summary=summary,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")